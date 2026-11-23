"""Read the model's answer: which passages it cited, and whether it refused."""
import re

from .prompts import ABSTAIN, DOC_INFO

_BRACKET = re.compile(r"\[([^\[\]]{1,200})\]")
# chunk ids: <doc>_p<page> (one chunk per page) or <doc>_p<page>_<nn> (several per page)
_ID_LIKE = re.compile(r"^[\w.\-/]+_p\d{3}(_\d{2})?$")  # e.g. 23_25_p020, 23_25_p022_03

# Refusal wording the model may use *without* the fixed phrase (mainly V0,
# which has no refusal rule). Only counted when the answer cites nothing.
_SOFT_REFUSAL = re.compile(
    r"(not (mentioned|stated|specified|covered|included|contained|available)|does not (say|specify|mention)|"
    r"no information|cannot answer|can't answer|"
    r"nicht (erwähnt|geregelt|angegeben|enthalten)|keine (angabe|information)|"
    r"nicht in den (vorliegenden )?(dokumenten|ordnungen|passagen))",
    re.IGNORECASE,
)


# Matches "Confidence: 85%", "**Confidence:** 85 %", "Konfidenz: 60%", on its own line
# or (as small models often do) at the end of the last sentence.
_CONFIDENCE = re.compile(r"\**\s*(?:confidence|konfidenz)\s*\**\s*:\s*\**\s*(\d{1,3}(?:[.,]\d+)?)\s*%\**",
                         re.IGNORECASE)


def split_confidence(text: str) -> tuple[str, float | None]:
    """Remove the 'Confidence: NN%' line (V1T) and return (text, confidence 0-1).

    The number is kept for calibration analysis but never shown to students:
    an uncalibrated percentage misleads (lecture 06, "UX for uncertainty").
    """
    matches = list(_CONFIDENCE.finditer(text))
    if not matches:
        return text, None
    m = matches[-1]
    value = min(float(m.group(1).replace(",", ".")) / 100, 1.0)
    return (text[:m.start()] + text[m.end():]).strip(), value


_CONDITIONAL = re.compile(r"\bdepends?\b|\bdepending\b|abhängig|hängt\b.{0,60}\bab\b", re.IGNORECASE)
_QUOTE = re.compile(r"[\"“„«][^\"“”„«»]{8,}[\"”“»]")


def detect_conditional(text: str) -> tuple[bool, bool]:
    """Return (answer says 'it depends', it quotes at least a few words).

    Used to check V1D: a conditional answer without a quote breaks its rule,
    and many conditional answers on clear-cut questions would mean overuse.
    """
    return bool(_CONDITIONAL.search(text)), bool(_QUOTE.search(text))


def extract_citations(text: str, allowed_ids: set[str]) -> tuple[list[str], list[str]]:
    """Return (valid IDs in order of first use, ID-like tokens not among the passages).

    Handles "[a]", "[a, b]" and "[a; b]". Invalid IDs are a hallucination signal:
    the model cited a passage it was never shown.
    """
    valid, invalid = [], []
    for group in _BRACKET.findall(text):
        for token in re.split(r"[,;]\s*", group):
            token = token.strip()
            if token in allowed_ids:
                if token not in valid:
                    valid.append(token)
            elif _ID_LIKE.match(token) and token not in invalid:
                invalid.append(token)
    return valid, invalid


def detect_abstention(text: str, cited: list[str]) -> tuple[bool, str]:
    """Return (abstained?, how we know): 'phrase', 'soft' or 'none'."""
    norm = " ".join(text.split()).lower()
    if any(p.lower() in norm for p in ABSTAIN.values()):
        return True, "phrase"
    if not cited and _SOFT_REFUSAL.search(norm):
        return True, "soft"
    return False, "none"


def render_for_student(text: str, passages: list[dict]) -> str:
    """Replace [chunk_id] with a readable source, e.g. [RStPO Ba/Ma ..., PDF p. 20]."""
    by_id = {p["chunk_id"]: p for p in passages}

    def label(match):
        parts = []
        for token in re.split(r"[,;]\s*", match.group(1)):
            p = by_id.get(token.strip())
            if p is None:
                parts.append(token.strip())
                continue
            title = DOC_INFO.get(p["doc"], (p["doc"], ""))[0].split(",")[0]
            section = f", {p['section']}" if p.get("section") else ""
            parts.append(f"{title}{section}, PDF p. {p['page']}")
        return "[" + "; ".join(parts) + "]"

    return _BRACKET.sub(label, text)
