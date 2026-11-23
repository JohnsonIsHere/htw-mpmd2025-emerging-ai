"""Role C test fixture: one chunk per PDF page, in the team chunk format.

NOT the team's chunking (that is Role A's data/processed/chunks.jsonl). It only
exists so the answer step can be tested on gold pages before Role A is done.
Needs `pdftotext` (poppler) on the PATH.

    python3 scripts/make_page_chunks.py   ->  data/fixtures/page_chunks.jsonl
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "document"
OUT = ROOT / "data" / "fixtures" / "page_chunks.jsonl"

VERSION = {
    "23_25": "2024/2025", "RStPO_23_25_EN": "2024/2025", "15_25": "2024",
    "17_19": "2019", "19_22": "2022", "14_25": "2024",
    "02_18_Zulassungsordnung": "2017", "module_handbook_mpmd_2024": "2024",
}
ENGLISH = {"RStPO_23_25_EN", "module_handbook_mpmd_2024"}


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with OUT.open("w", encoding="utf-8") as out:
        for pdf in sorted(DOCS.glob("*.pdf")):
            if "(1)" in pdf.name:  # byte-identical duplicates
                continue
            text = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True,
                                  text=True, check=True).stdout
            for page, page_text in enumerate(text.split("\f"), start=1):
                page_text = "\n".join(line.strip() for line in page_text.splitlines() if line.strip())
                if not page_text:
                    continue
                out.write(json.dumps({
                    "chunk_id": f"{pdf.stem}_p{page:03d}",
                    "doc": pdf.stem,
                    "version": VERSION.get(pdf.stem, ""),
                    "page": page,
                    "section": "",
                    "text": page_text,
                    "lang": "en" if pdf.stem in ENGLISH else "de",
                }, ensure_ascii=False) + "\n")
                n += 1
    print(f"wrote {n} page chunks to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
