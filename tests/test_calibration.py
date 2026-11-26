"""Tests for the calibration maths. Run: python3 -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from answer.calibration import (  # noqa: E402
    brier, ece, outcome, reference_brier, reliability_bins, target_consistency)


class TestCalibration(unittest.TestCase):
    def test_outcome(self):
        self.assertEqual(outcome("correct"), 1.0)
        self.assertEqual(outcome(" Wrong "), 0.0)
        self.assertEqual(outcome("partial", partial=0.5), 0.5)
        self.assertIsNone(outcome("refused_ok"))
        with self.assertRaises(ValueError):
            outcome("maybe")

    def test_brier(self):
        self.assertEqual(brier([(1.0, 1.0), (0.0, 0.0)]), 0.0)      # perfect
        self.assertEqual(brier([(1.0, 0.0)]), 1.0)                  # sure and wrong
        self.assertAlmostEqual(brier([(0.8, 1.0), (0.8, 0.0)]), (0.04 + 0.64) / 2)
        self.assertAlmostEqual(reference_brier([(0.9, 1.0), (0.9, 0.0)]), 0.25)

    def test_bins_include_one_in_last_bin(self):
        bins = reliability_bins([(1.0, 1.0), (1.0, 0.0), (0.6, 1.0)], edges=(0.0, 0.5, 1.0))
        self.assertEqual([b["n"] for b in bins], [0, 3])
        self.assertAlmostEqual(bins[1]["accuracy"], 2 / 3)

    def test_ece_overconfident(self):
        bins = reliability_bins([(1.0, 1.0), (1.0, 0.0)], edges=(0.0, 0.5, 1.0))
        self.assertAlmostEqual(ece(bins), 0.5)  # says 100 %, right 50 %

    def test_target_consistency(self):
        recs = [{"qid": "a", "abstained": False, "confidence": 0.6},
                {"qid": "b", "abstained": True, "confidence": 0.9},
                {"qid": "c", "abstained": False, "confidence": 0.9},
                {"qid": "d", "abstained": True, "confidence": None}]
        self.assertEqual(target_consistency(recs, 0.75),
                         {"answered_below_t": ["a"], "refused_at_or_above_t": ["b"]})


if __name__ == "__main__":
    unittest.main()
