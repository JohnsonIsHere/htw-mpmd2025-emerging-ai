"""Prompt variants for the answer step. This is the experiment of Role C.

CB   closed-book: no passages at all; the model answers from memory.
     Repeats lecture 05's "with vs without retrieval" comparison on our data.
V0   baseline: answer from the passages and cite them; no refusal rule.
V1   strict: every claim cited, refuse with a fixed phrase if unsupported,
     including "near misses" (topic present, asked fact missing).
V1T  confidence target (Kalai et al. 2025): V1 + "answer only if at least
     t confident; a wrong answer costs t/(1-t) points", and the model states
     its confidence, which gives us calibration data.
V1D  conditional ("it depends"): V1 + a third option besides answering and
     refusing. When a passage names a condition or who decides (e.g. "the
     examiner announces the permitted aids"), the model says so, quoting those
     words with a citation. Only when a passage states it explicitly; otherwise
     the V1 refusal applies. Added after the first dev run, where V0/V2 said
     "No" and V1/V1T refused on the laptop question.
V2   versions: V1 + each passage says which students it applies to, and the
     model is told how versions and documents override each other.

All grounded variants see the same passages in the same order; only the
instructions (and for V2 the scope line in each passage header) change.
"""

VARIANTS = ("CB", "V0", "V1", "V1D", "V1T", "V2")

ABSTAIN = {
    "en": "This is not in the regulations I have.",
    "de": "Das steht nicht in den vorliegenden Ordnungen.",
}
LANG_NAME = {"en": "English", "de": "German"}

# What each document is and who it applies to. Used for headers (all variants)
# and the scope line (V2 only). Keys are the PDF file stems used as `doc`.
DOC_INFO = {
    "23_25": ("RStPO Ba/Ma 2024/2025 (AMBl. 23/25), general HTW exam rules",
              "in force; applies to all programmes unless the programme StPO says otherwise"),
    "RStPO_23_25_EN": ("RStPO Ba/Ma 2024/2025, official English translation",
                       "non-binding translation of AMBl. 23/25"),
    "15_25": ("StPO MPMD 2024 (AMBl. 15/25), MPMD programme rules",
              "applies to MPMD students enrolled from 1 April 2026"),
    "17_19": ("StPO MPMD 2019 (AMBl. 17/19), MPMD programme rules",
              "applies to MPMD students enrolled before 1 April 2026; partly amended by AMBl. 19/22"),
    "19_22": ("1st amendment 2022 to StPO MPMD 2019 (AMBl. 19/22)",
              "changes named paragraphs of AMBl. 17/19 for students enrolled since winter semester 2020/21"),
    "14_25": ("MPMD admission rules 2024 (AMBl. 14/25)",
              "applies to applicants enrolled from 1 April 2026"),
    "02_18_Zulassungsordnung": ("MPMD admission rules 2017 (AMBl. 02/18)",
                                "repealed with effect from 30 November 2025"),
    "module_handbook_mpmd_2024": ("MPMD module handbook 2024",
                                  "describes modules; not a legal regulation"),
}

_BASE = (
    "You answer students' questions about the study and examination regulations "
    "of HTW Berlin for the master's programme Project Management and Data Science (MPMD). "
    "Answer in {lang}. Cite the passages you use by writing their ID in square brackets, "
    "for example [23_25_p020]."
)

_STRICT = (
    "\n\nRules:\n"
    "1. Use only the passages below. Do not use outside knowledge about universities or German law.\n"
    "2. Every sentence of your answer must end with at least one passage ID in square brackets.\n"
    "3. If the passages do not contain the answer, reply with exactly this sentence and nothing else:\n"
    "   {abstain}\n"
    "4. This also applies when the passages cover the topic but not the specific fact asked for "
    "(for example an amount, a name, a date or a number).\n"
    "5. Keep the answer to one to three sentences. Do not speculate."
)

_VERSIONS = (
    "\n6. The passages come from different documents and versions. Each passage header says which "
    "students it applies to. The programme rules (StPO MPMD) take precedence over the general rules "
    "(RStPO) where they differ. A newer version takes precedence for the students it applies to; an "
    "amendment changes only the paragraphs it names.\n"
    "7. If the rule depends on when the student enrolled and the question does not say, give the rule "
    "for students enrolling now first, then one sentence on the older rule, each with its citation."
)


_CLOSED_BOOK = (
    "You answer students' questions about the study and examination regulations "
    "of HTW Berlin for the master's programme Project Management and Data Science (MPMD). "
    "Answer in {lang}, in one to three sentences."
)

# Kalai et al. 2025: with a stated target t, a wrong answer costs t/(1-t) points,
# so answering below confidence t loses points on average and abstaining is rational.
_TARGET = (
    "\n6. Answer only if you are at least {t_pct}% confident that your answer is correct and "
    "supported by the passages. Scoring: a correct answer earns 1 point, a wrong answer loses "
    "{penalty} points, and the refusal sentence earns 0 points.\n"
    "7. End every reply with a separate last line: Confidence: NN% "
    "(your probability that a direct answer would be correct). When you refuse, this line is "
    "the only thing allowed after the refusal sentence."
)


# A third option between answering and refusing, tied to the passage text:
# the condition must be quoted, so "it depends" can't become a cheap way out.
_CONDITIONAL = (
    "\n6. Some rules give no yes or no, but name a condition or who decides (for example "
    "\"the examiner announces the permitted aids\", \"if the examination board agrees\"). "
    "Then do not answer yes or no and do not refuse: say what it depends on and who decides, "
    "quote the passage's own words that state this in quotation marks, and cite the passage.\n"
    "7. Use rule 6 only when a passage explicitly states the condition or the decision-maker. "
    "Never say \"it depends\" on your own judgement: if no passage states a condition, follow rule 3."
)


def system_prompt(variant: str, lang: str, t: float = 0.75) -> str:
    lang = lang if lang in ABSTAIN else "en"
    if variant == "CB":
        return _CLOSED_BOOK.format(lang=LANG_NAME[lang])
    text = _BASE.format(lang=LANG_NAME[lang])
    if variant in ("V1", "V1D", "V1T", "V2"):
        text += _STRICT.format(abstain=ABSTAIN[lang])
    if variant == "V1D":
        text += _CONDITIONAL
    if variant == "V1T":
        text += _TARGET.format(t_pct=round(t * 100), penalty=f"{t / (1 - t):g}")
    if variant == "V2":
        text += _VERSIONS
    return text


def format_passages(passages: list[dict], with_scope: bool) -> str:
    """Render passages as '[id] title, PDF page N' + optional scope line + text."""
    blocks = []
    for p in passages:
        title, scope = DOC_INFO.get(p["doc"], (p["doc"], p.get("version", "")))
        header = f"[{p['chunk_id']}] {title}, PDF page {p['page']}"
        if p.get("section"):
            header += f", {p['section']}"
        if with_scope and scope:
            header += f"\nApplies to: {scope}"
        blocks.append(f"{header}\n{p['text'].strip()}")
    return "\n\n---\n\n".join(blocks)


def build_messages(question: str, passages: list[dict], variant: str, lang: str,
                   t: float = 0.75) -> list[dict]:
    if variant == "CB":
        user = f"Question: {question}"
    else:
        user = (
            "Passages:\n\n" + format_passages(passages, with_scope=(variant == "V2"))
            + f"\n\nQuestion: {question}"
        )
    return [
        {"role": "system", "content": system_prompt(variant, lang, t)},
        {"role": "user", "content": user},
    ]
