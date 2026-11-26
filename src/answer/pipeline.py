"""Answer one question from its passages and return one answers.jsonl record."""
from .llm import LLMConfig, generate
from .parse import (detect_abstention, detect_conditional, extract_citations,
                    render_for_student, split_confidence)
from .prompts import ABSTAIN, VARIANTS, build_messages

OFFICE_HINT = {
    "en": "Please check with the MPMD programme office.",
    "de": "Bitte wende dich an die Studiengangsadministration des MPMD.",
}


def answer_question(
    q: dict,
    passages: list[dict],
    variant: str,
    cfg: LLMConfig,
    t: float = 0.75,
    top_score: float | None = None,
) -> dict:
    """q needs qid, question, lang. passages need chunk_id, doc, page, text.

    t is the confidence target, only used by V1T. top_score (best retrieval
    score, retrieval mode only) is stored so Role B's score can later be
    compared with the model's own confidence as a refusal signal.
    """
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant}, expected one of {VARIANTS}")
    lang = q.get("lang", "en") if q.get("lang") in ABSTAIN else "en"
    if variant == "CB":
        passages = []  # closed-book: the model sees no documents
    allowed = {p["chunk_id"] for p in passages}

    res = generate(build_messages(q["question"], passages, variant, lang, t), cfg)
    text, confidence = split_confidence(res.text)
    cited, invalid = extract_citations(text, allowed)
    abstained, how = detect_abstention(text, cited)
    conditional, quoted = detect_conditional(text)
    shown = render_for_student(text, passages)
    if abstained:
        shown = f"{shown} {OFFICE_HINT[lang]}"

    return {
        # team schema (runs/<exp>/answers.jsonl)
        "qid": q["qid"],
        "answer": text,
        "cited_chunk_ids": cited,
        "abstained": abstained,
        "tokens_in": res.tokens_in,
        "tokens_out": res.tokens_out,
        "tokens_reasoning": res.tokens_reasoning,
        "cost_eur": round(res.cost_eur, 6),
        # extra fields for Role C analysis
        "variant": variant,
        "confidence": confidence,  # V1T only; never shown to students
        "t": t if variant == "V1T" else None,
        "answer_for_student": shown,
        "invalid_citations": invalid,
        "abstain_method": how,
        "conditional": conditional and not abstained,  # says "it depends"
        "quoted": quoted,
        "passage_ids": [p["chunk_id"] for p in passages],
        "retrieval_top_score": top_score,
        "raw_output": res.text,
        "latency_s": res.latency_s,
    }
