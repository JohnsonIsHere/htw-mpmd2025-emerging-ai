"""Role C: calibration report for one V1T run (Brier score + reliability diagram).

    uv run python scripts/calibrate.py --run runs/c_dev_gold_qwen3b_V1T \
        --labels eval/dev/review_c_dev_gold_qwen3b.csv

--labels takes Role D's labels.csv (column `label`) or a review sheet (`your_label`, falling
back to `claude_label` where empty). Writes into the run folder:
    calibration.json        summary numbers + which labels were used
    calibration_bins.csv    the reliability table
    reliability.svg         the diagram (for slides)
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from answer.calibration import (  # noqa: E402
    DEFAULT_EDGES, REFUSED_LABELS, brier, ece, outcome, reference_brier, reliability_bins, target_consistency)


def load_labels(path, variant):
    """{qid: label} for one variant, plus where each label came from."""
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    labels, source = {}, {"label": 0, "your_label": 0, "claude_label": 0}
    for row in rows:
        if row.get("variant", variant) != variant:
            continue
        for col in ("label", "your_label", "claude_label"):  # first non-empty wins
            if (row.get(col) or "").strip():
                labels[row["qid"]] = row[col]
                source[col] += 1
                break
    return labels, {k: v for k, v in source.items() if v}


def write_svg(bins, path, size=420, pad=50):
    """Reliability diagram: x = stated confidence, y = share correct. On the diagonal = calibrated.
    Dot area grows with the number of answers in the bin."""
    w = size - 2 * pad
    X = lambda v: pad + v * w          # noqa: E731
    Y = lambda v: size - pad - v * w   # noqa: E731
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
             f'font-family="sans-serif" font-size="12">',
             f'<rect x="{pad}" y="{pad}" width="{w}" height="{w}" fill="none" stroke="#999"/>',
             f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(1)}" y2="{Y(1)}" stroke="#999" stroke-dasharray="4"/>']
    for v in (0, 0.25, 0.5, 0.75, 1):
        parts += [f'<text x="{X(v)}" y="{size - pad + 18}" text-anchor="middle">{v:.0%}</text>',
                  f'<text x="{pad - 8}" y="{Y(v) + 4}" text-anchor="end">{v:.0%}</text>']
    for b in bins:
        if b["n"]:
            cx, cy = X(b["mean_confidence"]), Y(b["accuracy"])
            parts += [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{4 + 3 * b["n"] ** 0.5:.1f}" '
                      f'fill="#2F5FD0" fill-opacity="0.7"/>',
                      f'<text x="{cx + 12:.1f}" y="{cy - 10:.1f}">n={b["n"]}</text>']
    parts += [f'<text x="{size / 2}" y="{size - 8}" text-anchor="middle">stated confidence</text>',
              f'<text x="14" y="{size / 2}" text-anchor="middle" '
              f'transform="rotate(-90 14 {size / 2})">share correct</text>', "</svg>"]
    path.write_text("\n".join(parts), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True, help="run folder with answers.jsonl (variant V1T)")
    ap.add_argument("--labels", type=Path, required=True, help="labels.csv or review sheet")
    ap.add_argument("--partial", type=float, default=0.0, help="outcome for a 'partial' label")
    ap.add_argument("--bins", default=",".join(map(str, DEFAULT_EDGES)), help="bin edges, 0 to 1")
    args = ap.parse_args()

    records = [json.loads(line) for line in (args.run / "answers.jsonl").open(encoding="utf-8")]
    variant, t = records[0]["variant"], records[0].get("t", 0.75)
    labels, label_source = load_labels(args.labels, variant)
    edges = tuple(float(e) for e in args.bins.split(","))

    missing_label = [r["qid"] for r in records if r["qid"] not in labels]
    answered = [r for r in records if not r["abstained"] and r["qid"] in labels]
    no_confidence = [r["qid"] for r in answered if r.get("confidence") is None]
    # answered without the fixed refusal sentence, but labelled as a refusal (e.g. "the rules give no date"):
    # left out of the Brier score, so list them instead of dropping them silently
    labelled_refused = [r["qid"] for r in answered if labels[r["qid"]].strip().lower() in REFUSED_LABELS]
    pairs = []
    for r in answered:
        y = outcome(labels[r["qid"]], args.partial)
        if r.get("confidence") is not None and y is not None:
            pairs.append((r["confidence"], y))

    summary = {
        "run": args.run.as_posix(), "variant": variant, "t": t,
        "labels": args.labels.as_posix(), "label_source": label_source, "partial_counts_as": args.partial,
        "n_questions": len(records), "n_answered": len(answered),
        "n_with_confidence": len(pairs), "answered_without_confidence": no_confidence,
        "answered_but_labelled_refused": labelled_refused,
        "missing_label": missing_label, **target_consistency(records, t),
    }
    bins = reliability_bins(pairs, edges) if pairs else []
    if pairs:
        summary.update(brier=round(brier(pairs), 4), reference_brier=round(reference_brier(pairs), 4),
                       ece=round(ece(bins), 4),
                       accuracy=round(sum(y for _, y in pairs) / len(pairs), 4),
                       mean_confidence=round(sum(c for c, _ in pairs) / len(pairs), 4))

    (args.run / "calibration.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf-8")
    with (args.run / "calibration_bins.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["lo", "hi", "n", "mean_confidence", "accuracy"])
        w.writeheader()
        w.writerows(bins)
    if pairs:
        write_svg(bins, args.run / "reliability.svg")

    print(f"{variant} · t = {t} · labels: {label_source}")
    print(f"answered {len(answered)}/{len(records)}, with a parsed confidence: {len(pairs)}")
    if not pairs:
        print("no answered question with a stated confidence: nothing to calibrate")
        return
    print(f"Brier {summary['brier']}  (reference, always saying the accuracy: {summary['reference_brier']})"
          f"  ECE {summary['ece']}")
    print("bin          n  confidence  correct")
    for b in bins:
        if b["n"]:
            print(f"{b['lo']:.2f}-{b['hi']:.2f}  {b['n']:3}  {b['mean_confidence']:9.0%}  {b['accuracy']:7.0%}")
    for key in ("answered_without_confidence", "answered_but_labelled_refused", "answered_below_t",
                "refused_at_or_above_t", "missing_label"):
        if summary[key]:
            print(f"{key}: {', '.join(summary[key])}")
    if len(pairs) < 30:
        print(f"note: only {len(pairs)} answers with a confidence; treat this as a smoke test")


if __name__ == "__main__":
    main()
