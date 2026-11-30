"""End-to-end tests for scripts/calibrate.py on made-up runs whose answers are known in advance.

Each test writes a fake run folder (answers.jsonl + labels) into a temporary directory, runs the
script as a user would, and checks calibration.json. Nothing is written into runs/.
Run: python3 -m unittest discover tests
"""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "calibrate.py"


def answer(qid, confidence, abstained=False, variant="V1T", t=0.75):
    return {"qid": qid, "variant": variant, "t": t, "abstained": abstained, "confidence": confidence}


class TestCalibrateScript(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.run_dir = self.dir / "run"
        self.run_dir.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def write_answers(self, records):
        with (self.run_dir / "answers.jsonl").open("w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")

    def write_csv(self, name, fieldnames, rows):
        path = self.dir / name
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)
        return path

    def write_labels(self, labels, variant="V1T"):
        """Role D's format: labels.csv with a `label` column."""
        return self.write_csv("labels.csv", ["qid", "variant", "label"],
                              [{"qid": q, "variant": variant, "label": lab} for q, lab in labels.items()])

    def calibrate(self, labels_path, *extra):
        subprocess.run([sys.executable, str(SCRIPT), "--run", str(self.run_dir),
                        "--labels", str(labels_path), *extra],
                       check=True, capture_output=True, text=True)
        return json.loads((self.run_dir / "calibration.json").read_text(encoding="utf-8"))

    def test_well_calibrated(self):
        """Says 80 %, right 8 of 10 times: Brier 0.16, no calibration error."""
        qids = [f"q{i:02d}" for i in range(10)]
        self.write_answers([answer(q, 0.8) for q in qids])
        labels = self.write_labels({q: "correct" if i < 8 else "wrong" for i, q in enumerate(qids)})
        s = self.calibrate(labels)
        self.assertEqual(s["n_with_confidence"], 10)
        self.assertAlmostEqual(s["brier"], 0.16)            # (8 * 0.2² + 2 * 0.8²) / 10
        self.assertAlmostEqual(s["reference_brier"], 0.16)  # 0.8 * 0.2
        self.assertAlmostEqual(s["ece"], 0.0)
        self.assertAlmostEqual(s["accuracy"], 0.8)

    def test_overconfident(self):
        """Says 100 %, right 5 of 10 times: worse than the reference, calibration error 0.5."""
        qids = [f"q{i:02d}" for i in range(10)]
        self.write_answers([answer(q, 1.0) for q in qids])
        labels = self.write_labels({q: "correct" if i < 5 else "wrong" for i, q in enumerate(qids)})
        s = self.calibrate(labels)
        self.assertAlmostEqual(s["brier"], 0.5)
        self.assertAlmostEqual(s["reference_brier"], 0.25)
        self.assertGreater(s["brier"], s["reference_brier"])
        self.assertAlmostEqual(s["ece"], 0.5)

    def test_output_files(self):
        self.write_answers([answer("q01", 0.6), answer("q02", 0.95)])
        s = self.calibrate(self.write_labels({"q01": "wrong", "q02": "correct"}))
        rows = list(csv.DictReader((self.run_dir / "calibration_bins.csv").read_text(encoding="utf-8").splitlines()))
        self.assertEqual(len(rows), 4)                       # default bins 0-50-75-90-100
        self.assertEqual([r["n"] for r in rows], ["0", "1", "0", "1"])
        self.assertTrue((self.run_dir / "reliability.svg").read_text().startswith("<svg"))
        self.assertEqual(s["label_source"], {"label": 2})

    def test_messy_cases(self):
        self.write_answers([
            answer("q01", 0.9),                     # correct
            answer("q02", 0.6),                     # partial, answered below t = 0.75
            answer("q03", 0.9, abstained=True),     # refusal: not calibrated, but refused above t
            answer("q04", None),                    # answered, no confidence stated
            answer("q05", 0.9),                     # no label at all
        ])
        labels = self.write_labels({"q01": "correct", "q02": "partial",
                                    "q03": "refused_wrong", "q04": "correct"})
        s = self.calibrate(labels, "--partial", "0.5")
        self.assertEqual(s["n_answered"], 3)                 # q01, q02, q04 (q05 has no label)
        self.assertEqual(s["n_with_confidence"], 2)          # q01, q02
        self.assertEqual(s["answered_without_confidence"], ["q04"])
        self.assertEqual(s["missing_label"], ["q05"])
        self.assertEqual(s["answered_below_t"], ["q02"])
        self.assertEqual(s["refused_at_or_above_t"], ["q03"])
        self.assertAlmostEqual(s["brier"], (0.1 ** 2 + 0.1 ** 2) / 2)  # partial = 0.5 vs 0.6

    def test_answered_but_labelled_refused(self):
        """An answer without the fixed refusal sentence, labelled as a refusal: listed, not calibrated."""
        self.write_answers([answer("q01", 0.9), answer("q02", 1.0)])
        s = self.calibrate(self.write_labels({"q01": "correct", "q02": "refused_ok"}))
        self.assertEqual(s["answered_but_labelled_refused"], ["q02"])
        self.assertEqual(s["n_with_confidence"], 1)          # only q01 counts for the Brier score
        self.assertAlmostEqual(s["brier"], 0.1 ** 2)

    def test_review_sheet_format(self):
        """your_label wins over claude_label; rows of other variants are ignored."""
        self.write_answers([answer("q01", 1.0), answer("q02", 1.0)])
        sheet = self.write_csv("review.csv", ["qid", "variant", "claude_label", "your_label"], [
            {"qid": "q01", "variant": "V1T", "claude_label": "correct", "your_label": "wrong"},
            {"qid": "q02", "variant": "V1T", "claude_label": "correct", "your_label": ""},
            {"qid": "q01", "variant": "V1", "claude_label": "correct", "your_label": "correct"},
        ])
        s = self.calibrate(sheet)
        self.assertEqual(s["label_source"], {"your_label": 1, "claude_label": 1})
        self.assertAlmostEqual(s["accuracy"], 0.5)           # q01 wrong (yours), q02 correct


if __name__ == "__main__":
    unittest.main()
