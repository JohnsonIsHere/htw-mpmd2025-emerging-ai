"""Tokens, cost and latency per run: one row per run folder, for Role E's business case.

    uv run python scripts/summarize_runs.py runs/c_dev21p2_gold_flashlite31_* \
        --price-in <EUR per 1M input> --price-out <EUR per 1M output> --out business/run_costs.csv

Reads runs/<exp>/answers.jsonl and config.yaml (written by run_answers.py or run_longcontext.py).
Column names match eval/results.csv (eur_per_answer, median_latency_s) and
business/cost_inputs.csv (avg_input_tokens_per_answer, avg_output_tokens_per_answer).

Prices are EUR per 1M tokens. Free-tier runs store cost_eur = 0, so for the business case pass a
paid-tier price; without --price-in/--price-out the cost stored in the run is used.
tokens_out already includes hidden reasoning tokens (thinking models); older runs have no
tokens_reasoning field, which counts as 0.
Latency includes free-tier retries and waits, so it overstates the model's own speed.
"""
import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

COLUMNS = ["exp", "variant", "mode", "provider", "model", "prompt_version", "n",
           "avg_input_tokens_per_answer", "avg_output_tokens_per_answer", "avg_reasoning_tokens_per_answer",
           "total_input_tokens", "total_output_tokens",
           "price_in_eur_per_m", "price_out_eur_per_m", "price_source", "eur_per_answer", "eur_total",
           "median_latency_s"]


def read_config(path: Path) -> dict:
    """config.yaml is flat `key: <json value>` lines (see write_config in run_answers.py)."""
    if not path.exists():
        return {}
    config = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("#") or ": " not in line:
            continue
        key, value = line.split(": ", 1)
        try:
            config[key] = json.loads(value)
        except json.JSONDecodeError:  # hand-written YAML, e.g. an unquoted string
            config[key] = value.strip()
    return config


def summarize_run(run_dir: Path, price_in: float | None = None, price_out: float | None = None) -> dict:
    """One summary row for one run folder."""
    with (run_dir / "answers.jsonl").open(encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]
    if not records:
        raise ValueError(f"{run_dir}: answers.jsonl is empty")
    config = read_config(run_dir / "config.yaml")
    n = len(records)
    t_in = sum(r["tokens_in"] for r in records)
    t_out = sum(r["tokens_out"] for r in records)
    t_reason = sum(r.get("tokens_reasoning", 0) for r in records)

    if price_in is not None or price_out is not None:
        p_in, p_out, source = price_in or 0.0, price_out or 0.0, "given"
        eur_total = (t_in * p_in + t_out * p_out) / 1e6
    else:  # whatever price the run was made with (0 on free tiers)
        p_in, p_out, source = config.get("price_in", 0.0), config.get("price_out", 0.0), "run"
        eur_total = sum(r.get("cost_eur", 0.0) for r in records)

    return {
        "exp": config.get("exp", run_dir.name),
        "variant": records[0].get("variant", config.get("variant", "")),
        "mode": config.get("mode", ""),
        "provider": config.get("provider", ""),
        "model": config.get("model", ""),
        "prompt_version": config.get("prompt_version", ""),
        "n": n,
        "avg_input_tokens_per_answer": round(t_in / n, 1),
        "avg_output_tokens_per_answer": round(t_out / n, 1),
        "avg_reasoning_tokens_per_answer": round(t_reason / n, 1),
        "total_input_tokens": t_in,
        "total_output_tokens": t_out,
        "price_in_eur_per_m": p_in,
        "price_out_eur_per_m": p_out,
        "price_source": source,
        "eur_per_answer": round(eur_total / n, 6),
        "eur_total": round(eur_total, 6),
        "median_latency_s": round(statistics.median(r.get("latency_s", 0.0) for r in records), 2),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", type=Path, help="one or more run folders")
    ap.add_argument("--price-in", type=float, help="EUR per 1M input tokens (paid tier)")
    ap.add_argument("--price-out", type=float, help="EUR per 1M output tokens (paid tier)")
    ap.add_argument("--out", type=Path, help="write a CSV here (default: print to the screen)")
    args = ap.parse_args()

    run_dirs = [d for d in args.runs if (d / "answers.jsonl").exists()]
    skipped = [d for d in args.runs if d not in run_dirs]
    if skipped:
        print(f"skipped (no answers.jsonl): {', '.join(map(str, skipped))}", file=sys.stderr)
    rows = [summarize_run(d, args.price_in, args.price_out) for d in run_dirs]

    out = args.out.open("w", newline="", encoding="utf-8") if args.out else sys.stdout
    writer = csv.DictWriter(out, fieldnames=COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    if args.out:
        out.close()
        print(f"saved {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
