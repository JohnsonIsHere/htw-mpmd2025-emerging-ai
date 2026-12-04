"""Final-50 human labels -> per-run labels, one combined file, a summary table and McNemar tests.

    uv run python scripts/final50_report.py

Reads eval/final50_grading/<grader>/labels_human.csv (written by scripts/labels.py collect) and writes
    runs/<exp>/labels_human.csv                       one per run, columns as in docs/HANDOVERS.md section 5
    eval/final50_grading/labels_human_all450.csv      all graders, with the run column
    eval/final50_grading/summary_final50.csv          one row per run (rates with 95% Wilson ranges)
    eval/final50_grading/mcnemar_final50.csv          the paired comparisons below

Definitions follow eval/LABELLING_GUIDE.md: accuracy counts only `correct` (out of all 50);
hallucination = label `wrong` or cited_page_supports_claim `no`; penalty +1 correct, -3 wrong, 0 otherwise.
Standard library only. Labels are read, never changed.
"""
import csv
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRADING = ROOT / "eval/final50_grading"
GRADERS = ["chang", "tales", "angela", "sujay", "lakshya"]
LABEL_COLS = ["qid", "variant", "label", "cited_page_supports_claim", "note", "labelled_by"]

# short names for the 9 graded runs, in table order
RUNS = {
    "c_final50_closedbook_flashlite31_CB": "CB (no passages)",
    "c_final50_gold_flashlite31_V1": "V1 gold",
    "c_final50_gold_flashlite31_V1T": "V1T gold",
    "c_final50_gold_flashlite31_V2": "V2 gold",
    "c_final50_dense_section_flashlite31_V1": "V1 dense",
    "c_final50_dense_section_flashlite31_V1T": "V1T dense",
    "c_final50_dense_section_flashlite31_V2": "V2 dense",
    "c_final50_dense_rerank_section_flashlite31_V2": "V2 dense_rerank",
    "e_final50_longcontext_flashlite31": "LC (all pages)",
}
# (A, B): is A different from B on the same 50 questions?
PAIRS = [
    ("c_final50_dense_rerank_section_flashlite31_V2", "c_final50_closedbook_flashlite31_CB"),
    ("c_final50_dense_rerank_section_flashlite31_V2", "c_final50_dense_section_flashlite31_V2"),
    ("c_final50_dense_rerank_section_flashlite31_V2", "e_final50_longcontext_flashlite31"),
    ("c_final50_gold_flashlite31_V2", "c_final50_dense_rerank_section_flashlite31_V2"),
]


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes out of n (better than +-1.96 SE when n is small)."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p: under 'no difference' the b + c discordant questions split 50/50."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def hallucinated(r):
    return r["label"] == "wrong" or r["cited_page_supports_claim"] == "no"


def main():
    rows = [r for g in GRADERS for r in csv.DictReader((GRADING / g / "labels_human.csv").open(encoding="utf-8"))]
    keys = Counter((r["run"], r["qid"]) for r in rows)
    assert len(rows) == 450 and len(keys) == 450, "expected 450 distinct (run, qid) labels"
    assert set(r["run"] for r in rows) == set(RUNS), "unexpected run names"

    by_run = {run: {r["qid"]: r for r in rows if r["run"] == run} for run in RUNS}
    for run, labels in by_run.items():
        with (ROOT / "runs" / run / "labels_human.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LABEL_COLS, extrasaction="ignore")
            w.writeheader()
            w.writerows(labels[q] for q in sorted(labels))
    with (GRADING / "labels_human_all450.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["run"] + LABEL_COLS)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["run"], r["qid"])))

    summary = []
    for run, name in RUNS.items():
        labels = list(by_run[run].values())
        n = len(labels)
        c = Counter(r["label"] for r in labels)
        hall = sum(hallucinated(r) for r in labels)
        acc_lo, acc_hi = wilson(c["correct"], n)
        hal_lo, hal_hi = wilson(hall, n)
        summary.append({
            "run": run, "name": name, "n": n, **{k: c[k] for k in
                                                ("correct", "partial", "wrong", "refused_ok", "refused_wrong")},
            "accuracy": round(c["correct"] / n, 4), "accuracy_lo": round(acc_lo, 4), "accuracy_hi": round(acc_hi, 4),
            "hallucinations": hall, "hallucination_rate": round(hall / n, 4),
            "hallucination_lo": round(hal_lo, 4), "hallucination_hi": round(hal_hi, 4),
            "support_no": sum(r["cited_page_supports_claim"] == "no" for r in labels),
            "penalty_total": c["correct"] - 3 * c["wrong"],
            "penalty_per_question": round((c["correct"] - 3 * c["wrong"]) / n, 3),
        })
    with (GRADING / "summary_final50.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)

    tests = []
    for a, b in PAIRS:
        qids = sorted(by_run[a])
        for metric, f in (("correct", lambda r: r["label"] == "correct"), ("hallucination", hallucinated)):
            only_a = sum(f(by_run[a][q]) and not f(by_run[b][q]) for q in qids)
            only_b = sum(f(by_run[b][q]) and not f(by_run[a][q]) for q in qids)
            tests.append({"A": RUNS[a], "B": RUNS[b], "metric": metric, "A_total": sum(f(by_run[a][q]) for q in qids),
                          "B_total": sum(f(by_run[b][q]) for q in qids), "only_A": only_a, "only_B": only_b,
                          "p_exact": round(mcnemar_exact(only_a, only_b), 4)})
    with (GRADING / "mcnemar_final50.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tests[0]))
        w.writeheader()
        w.writerows(tests)

    print(f"{'run':18} {'cor':>3} {'par':>3} {'wro':>3} {'r_ok':>4} {'r_wr':>4}  {'accuracy (95%)':>20}  "
          f"{'hallucination (95%)':>21}  {'pen/q':>6}")
    for s in summary:
        print(f"{s['name']:18} {s['correct']:3} {s['partial']:3} {s['wrong']:3} {s['refused_ok']:4} "
              f"{s['refused_wrong']:4}  {s['accuracy']:6.0%} [{s['accuracy_lo']:4.0%}-{s['accuracy_hi']:4.0%}]  "
              f"{s['hallucination_rate']:6.0%} [{s['hallucination_lo']:4.0%}-{s['hallucination_hi']:4.0%}]  "
              f"{s['penalty_per_question']:+6.2f}")
    print("\nMcNemar (exact, two-sided), same 50 questions")
    for t in tests:
        print(f"{t['A']:16} vs {t['B']:16} {t['metric']:13} {t['A_total']:2} vs {t['B_total']:2}  "
              f"only A {t['only_A']:2}, only B {t['only_B']:2}  p = {t['p_exact']:.4f}")


if __name__ == "__main__":
    main()
