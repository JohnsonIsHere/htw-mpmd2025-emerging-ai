"""Tests for scripts/labels.py (Role D): several chunk files, and cited text that does not reveal the variant."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from labels import blind_answer, cited_text, read_chunks  # noqa: E402

SECTION = {"chunk_id": "23_25_p022_01", "doc": "23_25", "page": 22, "section": "§ 18 Wiederholung",
           "text": "Nicht bestandene Modulprüfungen können zweimal wiederholt werden."}
PAGE = {"chunk_id": "23_25_p022", "doc": "23_25", "page": 22, "section": "",
        "text": "Seite 248 ... Nicht bestandene Modulprüfungen können zweimal wiederholt werden."}


def write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return path


class TestLabels(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.section = write_jsonl(self.dir / "chunks_section.jsonl", [SECTION])
        self.pages = write_jsonl(self.dir / "page_chunks.jsonl", [PAGE])

    def tearDown(self):
        self._tmp.cleanup()

    def test_read_chunks_merges_files(self):
        chunks = read_chunks([self.section, self.pages])
        self.assertEqual(set(chunks), {"23_25_p022_01", "23_25_p022"})

    def test_read_chunks_single_path_still_works(self):
        self.assertEqual(set(read_chunks(self.section)), {"23_25_p022_01"})

    def test_cited_text_looks_the_same_for_page_and_section_chunks(self):
        chunks = read_chunks([self.section, self.pages])
        rag, lc = cited_text(["23_25_p022_01"], chunks), cited_text(["23_25_p022"], chunks)
        for shown in (rag, lc):
            self.assertTrue(shown.startswith("23_25 p22\n"))
            self.assertNotIn("23_25_p022", shown)       # no chunk id of either format
            self.assertNotIn("§ 18 Wiederholung", shown.split("\n")[0])   # no section heading

    def test_blind_answer_same_format_for_both_id_styles(self):
        chunks = read_chunks([self.section, self.pages])
        self.assertEqual(blind_answer("Twice [23_25_p022_01].", chunks), "Twice [23_25 p22].")
        self.assertEqual(blind_answer("Twice [23_25_p022].", chunks), "Twice [23_25 p22].")
        self.assertEqual(blind_answer("A [23_25_p022_01, 23_25_p022] B [10_01].", chunks),
                         "A [23_25 p22; 23_25 p22] B [10_01].")   # unknown tokens stay as written

    def test_cited_text_missing_and_empty(self):
        self.assertEqual(cited_text(["x_p001_01"], {}), "(cited passage not in the chunk files)")
        self.assertEqual(cited_text([], {}), "(no citation)")

    def test_sheet_with_two_chunk_files(self):
        """End to end: a RAG run and an LC run in one blind sheet; both show their cited text."""
        q = {"qid": "q01", "question": "How often can I repeat?", "lang": "en", "type": "simple",
             "gold_answer": "Twice.", "gold_pages": [["23_25", 22]], "gold_section": "§ 18"}
        questions = write_jsonl(self.dir / "questions.jsonl", [q])
        for name, cid in (("rag", "23_25_p022_01"), ("lc", "23_25_p022")):
            run = self.dir / name
            run.mkdir()
            write_jsonl(run / "answers.jsonl", [{"qid": "q01", "answer": f"Twice [{cid}].", "variant": "V1",
                                                 "cited_chunk_ids": [cid], "abstained": False}])
        out = self.dir / "sheet"
        subprocess.run([sys.executable, str(ROOT / "scripts" / "labels.py"), "sheet",
                        "--runs", str(self.dir / "rag"), str(self.dir / "lc"), "--questions", str(questions),
                        "--chunks", str(self.section), str(self.pages), "--out", str(out)],
                       check=True, capture_output=True, text=True)
        rows = list(csv.DictReader((out / "label_sheet.csv").open(encoding="utf-8-sig")))
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r["cited_text"].startswith("23_25 p22\n") for r in rows))
        self.assertEqual({r["answer"] for r in rows}, {"Twice [23_25 p22]."})   # indistinguishable
        self.assertTrue((out / "label_tool.html").exists())


if __name__ == "__main__":
    unittest.main()
