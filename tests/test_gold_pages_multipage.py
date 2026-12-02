"""Gold mode with chunks that span pages (Role A's chunks list every page in `pages`).
Run: python3 -m unittest discover tests"""
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from run_answers import chunk_pages, gold_passages  # noqa: E402

CHUNKS = {
    # starts on page 4 and runs on to page 5: the only chunk with text from page 5
    "a_p004_01": {"chunk_id": "a_p004_01", "doc": "a", "page": 4, "pages": [4, 5], "text": "x"},
    "a_p006_01": {"chunk_id": "a_p006_01", "doc": "a", "page": 6, "pages": [6], "text": "y"},
    "b_p005_01": {"chunk_id": "b_p005_01", "doc": "b", "page": 5, "text": "z"},  # old format, no `pages`
}


class TestMultiPageGold(unittest.TestCase):
    def test_chunk_pages(self):
        self.assertEqual(chunk_pages(CHUNKS["a_p004_01"]), {("a", 4), ("a", 5)})
        self.assertEqual(chunk_pages(CHUNKS["b_p005_01"]), {("b", 5)})

    def test_gold_page_inside_a_multi_page_chunk_is_found(self):
        """Gold page a/5 is only the second page of a_p004_01; checking `page` alone would miss it."""
        passages, _ = gold_passages("q", {"q": [["a", 5]]}, CHUNKS, 0, random.Random(0))
        self.assertEqual([p["chunk_id"] for p in passages], ["a_p004_01"])

    def test_old_chunks_without_pages_still_work(self):
        passages, _ = gold_passages("q", {"q": [["b", 5]]}, CHUNKS, 0, random.Random(0))
        self.assertEqual([p["chunk_id"] for p in passages], ["b_p005_01"])

    def test_missing_gold_page_still_raises(self):
        with self.assertRaises(KeyError):
            gold_passages("q", {"q": [["a", 5], ["a", 7]]}, CHUNKS, 0, random.Random(0))

    def test_check_gold_chunks_counts_every_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            chunks = Path(tmp) / "chunks.jsonl"
            chunks.write_text("".join(json.dumps(c) + "\n" for c in CHUNKS.values()), encoding="utf-8")
            questions = Path(tmp) / "q.jsonl"
            questions.write_text(json.dumps({"qid": "q", "gold_pages": [["a", 5]]}) + "\n", encoding="utf-8")
            out = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_gold_chunks.py"),
                                  "--chunks", str(chunks), "--questions", str(questions)],
                                 check=True, capture_output=True, text=True).stdout
        self.assertIn("4 pages with chunks, 0 gold pages missing", out)


if __name__ == "__main__":
    unittest.main()
