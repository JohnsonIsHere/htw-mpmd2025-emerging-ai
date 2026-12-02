"""Role D: how well do two sets of labels agree? (human vs human, judge vs human)

    uv run python scripts/agreement.py \
        --a eval/judge/t1_human_vs_human/labels_human.csv \
        --b eval/dev/review_c_dev21_gold_flashlite31.csv --b-col your_label \
        --name-a Tales --name-b Chang --out eval/judge/t1_human_vs_human

--a / --b take a labels file (column `label`) or a review sheet (pick the column with --a-col/--b-col).
Rows are matched on (qid, variant); only answers labelled in both files are compared.

Writes into --out:
    agreement.json      n, percent agreement, Cohen's kappa, and the same for "correct or not"
    confusion.csv/.svg  rows = labels of A, columns = labels of B
    disagreements.csv   every answer where A and B differ, with both notes
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

LABELS = ["correct", "partial", "wrong", "refused_ok", "refused_wrong"]


def load(path, col):
    rows = {}
    for r in csv.DictReader(Path(path).open(encoding="utf-8-sig")):
        label = (r.get(col) or "").strip()
        if label:
            note = r.get(col.replace("label", "note")) or r.get("note") or ""
            rows[(r["qid"], r.get("variant", ""))] = (label, note.strip())
    return rows


def kappa(pairs):
    """Cohen's kappa: agreement beyond what two raters would reach by chance with their own label mix."""
    n = len(pairs)
    p_obs = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    p_exp = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return (p_obs - p_exp) / (1 - p_exp) if p_exp < 1 else 1.0


def write_svg(matrix, labels, name_a, name_b, path, cell=64, left=120, top=110):
    size_w, size_h = left + cell * len(labels) + 20, top + cell * len(labels) + 20
    peak = max(max(row) for row in matrix) or 1
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size_w}" height="{size_h}" '
           f'font-family="sans-serif" font-size="12">',
           f'<text x="{left + cell * len(labels) / 2}" y="16" text-anchor="middle">{name_b}</text>',
           f'<text x="12" y="{top + cell * len(labels) / 2}" text-anchor="start">{name_a}</text>']
    for j, lab in enumerate(labels):
        x = left + j * cell + cell / 2
        out.append(f'<text x="{x}" y="{top - 8}" text-anchor="start" '
                   f'transform="rotate(-40 {x} {top - 8})">{lab}</text>')
    for i, lab in enumerate(labels):
        out.append(f'<text x="{left - 8}" y="{top + i * cell + cell / 2 + 4}" text-anchor="end">{lab}</text>')
        for j in range(len(labels)):
            v = matrix[i][j]
            colour = "#1D9E75" if i == j else "#D85A30"
            opacity = 0.12 + 0.75 * v / peak if v else 0.04
            out.append(f'<rect x="{left + j * cell}" y="{top + i * cell}" width="{cell - 2}" height="{cell - 2}" '
                       f'fill="{colour}" fill-opacity="{opacity:.2f}"/>')
            if v:
                out.append(f'<text x="{left + j * cell + cell / 2}" y="{top + i * cell + cell / 2 + 4}" '
                           f'text-anchor="middle">{v}</text>')
    out.append("</svg>")
    path.write_text("\n".join(out), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--a-col", default="label")
    ap.add_argument("--b-col", default="label")
    ap.add_argument("--name-a", default="A")
    ap.add_argument("--name-b", default="B")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    a, b = load(args.a, args.a_col), load(args.b, args.b_col)
    keys = sorted(set(a) & set(b))
    if not keys:
        raise SystemExit("no answer is labelled in both files (check qid and variant columns)")
    pairs = [(a[k][0], b[k][0]) for k in keys]
    binary = [(x == "correct", y == "correct") for x, y in pairs]
    labels = [l for l in LABELS if any(l in p for p in pairs)] + sorted({l for p in pairs for l in p} - set(LABELS))
    matrix = [[sum(1 for x, y in pairs if x == la and y == lb) for lb in labels] for la in labels]

    summary = {
        "a": f"{args.name_a} ({args.a}, column {args.a_col})",
        "b": f"{args.name_b} ({args.b}, column {args.b_col})",
        "n_compared": len(keys), "only_in_a": len(set(a) - set(b)), "only_in_b": len(set(b) - set(a)),
        "percent_agreement": round(100 * sum(x == y for x, y in pairs) / len(pairs), 1),
        "cohen_kappa": round(kappa(pairs), 3),
        "percent_agreement_correct_vs_not": round(100 * sum(x == y for x, y in binary) / len(binary), 1),
        "cohen_kappa_correct_vs_not": round(kappa(binary), 3),
        "labels_a": dict(Counter(x for x, _ in pairs)), "labels_b": dict(Counter(y for _, y in pairs)),
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "agreement.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (out / "confusion.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([f"{args.name_a} \\ {args.name_b}"] + labels)
        for lab, row in zip(labels, matrix):
            w.writerow([lab] + row)
    write_svg(matrix, labels, args.name_a, args.name_b, out / "confusion.svg")
    with (out / "disagreements.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["qid", "variant", f"label_{args.name_a}", f"label_{args.name_b}",
                    f"note_{args.name_a}", f"note_{args.name_b}"])
        for k in keys:
            if a[k][0] != b[k][0]:
                w.writerow([k[0], k[1], a[k][0], b[k][0], a[k][1], b[k][1]])

    print(f"{args.name_a} vs {args.name_b}: {len(keys)} answers")
    print(f"  agreement {summary['percent_agreement']}%   kappa {summary['cohen_kappa']}")
    print(f"  correct vs not: {summary['percent_agreement_correct_vs_not']}%   "
          f"kappa {summary['cohen_kappa_correct_vs_not']}")
    print(f"  {sum(x != y for x, y in pairs)} disagreements -> {out / 'disagreements.csv'}")


if __name__ == "__main__":
    main()
