"""Tests for scripts/summarize_runs.py on made-up run folders. Run: python3 -m unittest discover tests"""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from summarize_runs import summarize_run  # noqa: E402


def make_run(folder: Path, records: list[dict], config: dict) -> Path:
    folder.mkdir(parents=True)
    with (folder / "answers.jsonl").open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")
    (folder / "config.yaml").write_text("".join(f"{k}: {json.dumps(v)}\n" for k, v in config.items()),
                                        encoding="utf-8")
    return folder


def answer(t_in, t_out, latency, cost=0.0, **extra):
    return {"qid": "q", "variant": "V1", "tokens_in": t_in, "tokens_out": t_out,
            "cost_eur": cost, "latency_s": latency, **extra}


class TestSummarizeRuns(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.config = {"exp": "c_test", "mode": "gold", "provider": "gemini", "model": "m",
                       "prompt_version": "p2", "price_in": 0.0, "price_out": 0.0}

    def tearDown(self):
        self._tmp.cleanup()

    def test_given_price(self):
        """1,000 + 3,000 input and 100 + 300 output tokens at 0.10 / 0.40 EUR per 1M."""
        run = make_run(self.dir / "r", [answer(1000, 100, 2.0), answer(3000, 300, 4.0)], self.config)
        s = summarize_run(run, price_in=0.10, price_out=0.40)
        self.assertEqual(s["n"], 2)
        self.assertEqual(s["avg_input_tokens_per_answer"], 2000)
        self.assertEqual(s["avg_output_tokens_per_answer"], 200)
        self.assertAlmostEqual(s["eur_total"], (4000 * 0.10 + 400 * 0.40) / 1e6)
        self.assertAlmostEqual(s["eur_per_answer"], s["eur_total"] / 2)
        self.assertEqual(s["price_source"], "given")
        self.assertEqual(s["median_latency_s"], 3.0)

    def test_without_price_uses_run_cost(self):
        """Free-tier run: cost stays 0 unless a price is given."""
        run = make_run(self.dir / "r", [answer(1000, 100, 1.0)], self.config)
        s = summarize_run(run)
        self.assertEqual((s["eur_total"], s["price_source"]), (0.0, "run"))

    def test_reasoning_tokens_and_old_runs(self):
        """tokens_reasoning is averaged; a record without it (older run) counts as 0."""
        run = make_run(self.dir / "r", [answer(1000, 288, 55.0, tokens_reasoning=239), answer(1000, 50, 1.0)],
                       self.config)
        s = summarize_run(run)
        self.assertEqual(s["avg_reasoning_tokens_per_answer"], 119.5)
        self.assertEqual(s["avg_output_tokens_per_answer"], 169)   # reasoning is already inside tokens_out

    def test_hand_written_config(self):
        """Comment lines are skipped; unquoted YAML values are kept as plain strings."""
        run = make_run(self.dir / "r", [answer(1000, 100, 1.0)], {})
        (run / "config.yaml").write_text("# Role E run\nexp: e_longcontext\nmodel: \"m\"\nprice_in: 0.5\n",
                                         encoding="utf-8")
        s = summarize_run(run)
        self.assertEqual((s["exp"], s["model"], s["price_in_eur_per_m"]), ("e_longcontext", "m", 0.5))

    def test_script_writes_one_row_per_run_and_skips_empty_folders(self):
        a = make_run(self.dir / "a", [answer(1000, 100, 1.0)], {**self.config, "exp": "a"})
        b = make_run(self.dir / "b", [answer(2000, 200, 2.0)], {**self.config, "exp": "b"})
        (self.dir / "empty").mkdir()
        out = self.dir / "costs.csv"
        subprocess.run([sys.executable, str(ROOT / "scripts" / "summarize_runs.py"), str(a), str(b),
                        str(self.dir / "empty"), "--price-in", "1", "--out", str(out)],
                       check=True, capture_output=True, text=True)
        rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
        self.assertEqual([r["exp"] for r in rows], ["a", "b"])
        self.assertEqual(rows[1]["eur_per_answer"], "0.002")       # 2,000 tokens at 1 EUR per 1M


if __name__ == "__main__":
    unittest.main()
