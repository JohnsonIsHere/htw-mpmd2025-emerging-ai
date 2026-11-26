"""Calibration of stated confidence (variant V1T): does "Confidence: 80%" mean right 80% of the time?

Only answered questions count. The V1T prompt defines confidence as "your probability that a
direct answer would be correct", and a refusal has no answer we could check. Refusals are used
for one thing: checking whether the model followed its own target t (answer only if >= t).

Outcome per answered question: correct = 1, wrong = 0, partial = a chosen value (default 0,
"not fully right"). An answered no-answer question is labelled wrong, so it counts as 0.
"""

ANSWERED_LABELS = {"correct": 1.0, "wrong": 0.0}
REFUSED_LABELS = {"refused_ok", "refused_wrong"}
DEFAULT_EDGES = (0.0, 0.5, 0.75, 0.9, 1.0)  # few bins: n = 50 is small


def outcome(label, partial=0.0):
    """1 / 0 for an answered question, None for a refusal (nothing to check)."""
    label = label.strip().lower()
    if label == "partial":
        return partial
    if label in ANSWERED_LABELS:
        return ANSWERED_LABELS[label]
    if label in REFUSED_LABELS:
        return None
    raise ValueError(f"unknown label: {label!r}")


def brier(pairs):
    """Mean squared gap between confidence and outcome. 0 = perfect, lower is better."""
    return sum((c - y) ** 2 for c, y in pairs) / len(pairs)


def reference_brier(pairs):
    """Brier of a model that always states its overall accuracy p: p * (1 - p).
    Beating this means the confidence tells right from wrong answers apart."""
    p = sum(y for _, y in pairs) / len(pairs)
    return p * (1 - p)


def reliability_bins(pairs, edges=DEFAULT_EDGES):
    """Group answers by stated confidence; per bin compare mean confidence with accuracy.
    Bins are [lo, hi), the last one includes 1.0."""
    bins = []
    for i, (lo, hi) in enumerate(zip(edges, edges[1:])):
        last = i == len(edges) - 2
        inside = [(c, y) for c, y in pairs if lo <= c < hi or (last and c == hi)]
        bins.append({
            "lo": lo, "hi": hi, "n": len(inside),
            "mean_confidence": sum(c for c, _ in inside) / len(inside) if inside else None,
            "accuracy": sum(y for _, y in inside) / len(inside) if inside else None,
        })
    return bins


def ece(bins):
    """Expected calibration error: average |accuracy - confidence| over bins, weighted by size."""
    n = sum(b["n"] for b in bins)
    return sum(b["n"] * abs(b["accuracy"] - b["mean_confidence"]) for b in bins if b["n"]) / n


def target_consistency(records, t):
    """Did the model follow its own rule 'answer only if >= t confident'?"""
    stated = [r for r in records if r.get("confidence") is not None]
    return {
        "answered_below_t": sorted(r["qid"] for r in stated if not r["abstained"] and r["confidence"] < t),
        "refused_at_or_above_t": sorted(r["qid"] for r in stated if r["abstained"] and r["confidence"] >= t),
    }
