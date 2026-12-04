"""Final-50 results table for Role D: eval/results.csv, one row per graded run.

    uv run python scripts/build_results.py

Inputs (read only, nothing is changed)
    eval/final50_grading/summary_final50.csv   counts, accuracy and hallucination with 95% Wilson ranges (scripts/final50_report.py)
    runs/<exp>/answers.jsonl                   tokens and latency per answer
    runs/<exp>/calibration.json                Brier score (Role C, V1T runs only)
    business/run_costs_role_c_final50.csv      paid-tier prices in EUR per million tokens (Role C)
Recall@5 on the 40 answerable frozen questions comes from Role B / Chang's retrieval log
(logs/chang-hsuan-yang.md, 3 Dec) and is typed in below with its source, strict and with translation pages.

Definitions as in eval/LABELLING_GUIDE.md. Penalty per question = (+1 correct, 0 partial or refusal, -3 wrong) / 50.
Standard library only.
"""
import csv
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUMMARY = ROOT / "eval/final50_grading/summary_final50.csv"
COSTS = ROOT / "business/run_costs_role_c_final50.csv"
OUT = ROOT / "eval/results.csv"

MODE = {"CB": "closed_book", "gold": "gold", "dense": "retrieval_dense",
        "dense_rerank": "retrieval_dense_rerank", "LC": "long_context"}

# Recall@5 on 40 answerable frozen questions, section chunks, 8 documents (logs/chang-hsuan-yang.md)
RECALL = {
    "c_final50_dense_section_flashlite31_V1": ("27/40 (67.5%)", ""),
    "c_final50_dense_section_flashlite31_V1T": ("27/40 (67.5%)", ""),
    "c_final50_dense_section_flashlite31_V2": ("27/40 (67.5%)", ""),
    "c_final50_dense_rerank_section_flashlite31_V2": ("31/40 (77.5%)", "35/40 (87.5%)"),
}


def prices():
    with open(COSTS, encoding="utf-8") as f:
        row = next(csv.DictReader(f))
    return float(row["price_in_eur_per_m"]), float(row["price_out_eur_per_m"]), row["model"]


def run_stats(exp, p_in, p_out):
    answers = [json.loads(l) for l in open(ROOT / "runs" / exp / "answers.jsonl", encoding="utf-8") if l.strip()]
    tin = sum(a.get("tokens_in") or 0 for a in answers)
    tout = sum((a.get("tokens_out") or 0) for a in answers)
    eur = (tin * p_in + tout * p_out) / 1e6 / len(answers)
    lat = statistics.median(a.get("latency_s") or 0 for a in answers)
    return eur, lat


def brier(exp):
    p = ROOT / "runs" / exp / "calibration.json"
    return json.load(open(p, encoding="utf-8"))["brier"] if p.exists() else ""


def main():
    p_in, p_out, model = prices()
    rows = []
    with open(SUMMARY, encoding="utf-8") as f:
        for s in csv.DictReader(f):
            exp = s["run"]
            variant, how = s["name"].split(" ", 1)
            how = how.strip("()")
            mode = MODE["CB"] if variant == "CB" else MODE["LC"] if variant == "LC" else MODE[how]
            eur, lat = run_stats(exp, p_in, p_out)
            rec, rec_tr = RECALL.get(exp, ("", ""))
            rows.append({
                "exp": exp, "variant": variant, "mode": mode, "model": model, "n": s["n"],
                "correct": s["correct"], "partial": s["partial"], "wrong": s["wrong"],
                "refused_ok": s["refused_ok"], "refused_wrong": s["refused_wrong"],
                "accuracy": s["accuracy"],
                "accuracy_ci95": f'{float(s["accuracy_lo"]):.2f}-{float(s["accuracy_hi"]):.2f}',
                "hallucination_rate": s["hallucination_rate"],
                "hallucination_ci95": f'{float(s["hallucination_lo"]):.2f}-{float(s["hallucination_hi"]):.2f}',
                "penalty_score": s["penalty_per_question"],
                "brier": brier(exp),
                "eur_per_answer": f"{eur:.6f}",
                "eur_per_1000": f"{eur * 1000:.2f}",
                "median_latency_s": f"{lat:.2f}",
                "recall_at_5": rec, "recall_at_5_with_translations": rec_tr,
            })
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} runs")


if __name__ == "__main__":
    main()
