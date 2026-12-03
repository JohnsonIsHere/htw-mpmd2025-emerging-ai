"""Build eval/practice.jsonl: 15 tuning questions, none overlapping the frozen 50.
Same format and same anchor check as build_questions.py.

uv run python scripts/build_practice.py eval
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "document"
_cache = {}
AUTHOR = "Tales Thury Vieira Hauache"


def pages(doc):
    if doc not in _cache:
        t = subprocess.run(["pdftotext", "-layout", str(DOCS / f"{doc}.pdf"), "-"],
                           capture_output=True, text=True, check=True).stdout
        _cache[doc] = [re.sub(r"\s+", " ", re.sub(r"-\n\s*", "", p)) for p in t.split("\f")]
    return _cache[doc]


# (qid, lang, type, question, gold_answer, gold_section, [(doc, anchor), ...])
P = [
    ("p01", "en", "simple", "How long can a written exam (Klausur) last?",
     "As a rule at least 90 and at most 180 minutes.",
     "RStPO § 13 (3)", [("23_25", r"90 Minuten nicht unterschreiten und 180 Minuten"), ("RStPO_23_25_EN", r"not be less than 90 minutes and not exceed 180 minutes")]),
    ("p02", "en", "simple", "What percentage of the points do I need to pass a written exam?",
     "50 percent. 50 to under 55 percent is a 4.0; under 50 percent is a 5.0.",
     "RStPO § 17 (1)", [("23_25", r"50 bis unter 55 4.0"), ("RStPO_23_25_EN", r"50 - under 55 4.0")]),
    ("p03", "de", "simple", "Wie lange haben die Gutachter*innen Zeit, meine Masterarbeit zu bewerten?",
     "Höchstens acht Wochen im Masterstudiengang.",
     "RStPO § 27 (1)", [("23_25", r"maximal acht Wochen im Masterstudiengang"), ("RStPO_23_25_EN", r"eight weeks in Master’s programmes")]),
    ("p04", "en", "simple", "I failed my final oral exam (colloquium). When do I have to repeat it?",
     "At the latest after three months, in consultation with the student. It can be repeated at most twice.",
     "RStPO § 28 (8)", [("23_25", r"spätestens nach drei Monaten zu wiederholen"), ("RStPO_23_25_EN", r"repeated on consultation with the student within three months")]),
    ("p05", "de", "simple", "Ab wie vielen Teilnehmenden findet ein Wahlpflichtmodul statt?",
     "In der Regel ab sieben Teilnehmenden.",
     "StPO MPMD 2019 § 7 (5)", [("17_19", r"Wahlpflichtmodule werden in der Regel ab einer Teilnehmerzahl von sieben"), ("17_19", r"at least seven participants are registered")]),
    ("p06", "en", "simple", "Who decides on my admission to MPMD?",
     "A selection committee with at least two professors teaching in MPMD and the programme manager, appointed by the Faculty Council of Faculty 3.",
     "Zulassungsordnung 2024 § 5 (1), (2)", [("14_25", r"Der Auswahlkommission gehören mindestens zwei"), ("14_25", r"shall comprise at least two professors")]),
    ("p07", "en", "simple", "How is the module Change Management and Leadership assessed?",
     "With a reflection paper. 80 percent attendance is required to be allowed to write it.",
     "Module handbook, Change Management and Leadership",
     [("module_handbook_mpmd_2024", r"Reflection paper HINWEISE DER PRÜFUNG Attendance of 80%")]),
    ("p08", "de", "simple", "Welche Prüfungsform hat das Modul Emerging Technologies and Artificial Intelligence?",
     "Eine Einzelarbeit (individual assignment).",
     "Module handbook, Emerging Technologies and AI",
     [("module_handbook_mpmd_2024", r"PRÜFUNGSFORM / ART individual assignment")]),
    ("p09", "en", "simple", "Can exams I passed at another university be recognised?",
     "Yes. Study periods and module exams from another state-recognised university are recognised if the competences are not substantially different. Failed attempts at other German universities also count if equivalent.",
     "RStPO § 32 (1)", [("23_25", r"an einer anderen staatlich anerkannten Hochschule erbracht wurden, werden anerkannt"), ("RStPO_23_25_EN", r"completed at another nationally recognised university shall be accredited")]),
    ("p10", "en", "tricky", "I started in October 2025. How many elective modules are offered, and when?",
     "At least three elective modules every winter semester (2019 rules as amended in 2022). The 2025 rules say at least four every semester, but they only apply from 1 April 2026.",
     "19/22 Art. 1 Nr. 2 (§ 7 (3)) vs StPO 2025 § 7 (3)",
     [("19_22", r"in jedem Wintersemester mindestens 3 Module"), ("19_22", r"at least 3 modules are offered in each winter semester"), ("15_25", r"in jedem Semester mindestens 4 Module"), ("15_25", r"at least 4 modules are offered in each semester")]),
    ("p11", "de", "tricky", "Wer bestellt die Auswahlkommission für den MPMD?",
     "Der Fachbereichsrat des Fachbereichs Wirtschafts- und Rechtswissenschaften. Nach der aufgehobenen Ordnung von 2018 war es der Institutsrat des BIfAW.",
     "Zulassungsordnung 2024 § 5 (1) vs 02/18",
     [("14_25", r"Diese wird vom Fachbereichsrat des Fachbereichs Wirtschafts- und Rechtswissenschaften der HTW Berlin bestellt"), ("14_25", r"This is appointed by the Faculty Council of Faculty 3")]),
    ("p12", "en", "tricky", "I am applying for the winter semester 2026/27. Do the 2018 or the 2024 admission rules apply to me?",
     "The 2024 rules. They apply to applicants enrolled in the first semester from 1 April 2026; the 2018 rules were repealed with effect from 30 November 2025.",
     "Zulassungsordnung 2024 § 1, § 9",
     [("14_25", r"die ab dem 1. April 2026 an der HTW Berlin im 1. Fachsemester"),
      ("14_25", r"tritt mit Wirkung vom 30. November 2025 außer Kraft"), ("14_25", r"from the 1st of April 2026 onwards"), ("14_25", r"expires with effect from the 30st of November 2025")]),
    ("p13", "en", "no-answer", "What is the exact deadline to register for exams this semester?",
     "Not in the documents. The RStPO says an exam registration within the registration period is required, but gives no date or length for that period.",
     "RStPO § 16 (7) (near miss)", [("23_25", r"innerhalb der Prüfungsanmeldefrist erforderlich"), ("RStPO_23_25_EN", r"requires examination registration before the registration deadline")]),
    ("p14", "de", "no-answer", "Darf ich in einer Klausur ein Wörterbuch benutzen?",
     "Nicht in den Dokumenten. Die RStPO regelt nur die Folgen nicht zugelassener Hilfsmittel, nicht welche Hilfsmittel erlaubt sind.",
     "RStPO § 20 (1) (near miss)",
     [("23_25", r"Bedient sich ein\*e Studierende\*r in einer Modulprüfung nicht zugelassener Hilfsmittel"), ("RStPO_23_25_EN", r"makes use of unauthorised aids during a module examination")]),
    ("p15", "en", "no-answer", "How many students graduated from MPMD last year?",
     "Not in the documents. They give the intake capacity per semester, but no graduate numbers.",
     "StPO MPMD 2019 § 4 (2) (near miss)", [("17_19", r"beträgt i.d.R. 20, maximal 25"), ("17_19", r"is 20 and maximum 25 places per intake semester")]),
]


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "eval"
    problems, recs = [], []
    for qid, lang, typ, q, gold, sec, anchors in P:
        gp = []
        for doc, rx in anchors:
            hits = [i for i, p in enumerate(pages(doc), 1) if re.search(rx, p)]
            if len(hits) != 1:
                problems.append(f"{qid}: {rx!r} in {doc} -> {hits}")
            elif [doc, hits[0]] not in gp:
                gp.append([doc, hits[0]])
        recs.append({"qid": qid, "question": q, "lang": lang, "type": typ, "gold_answer": gold,
                     "gold_pages": gp, "gold_section": sec, "author": AUTHOR, "frozen": False})
    out.mkdir(parents=True, exist_ok=True)
    with (out / "practice.jsonl").open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("types", dict(Counter(r["type"] for r in recs)), "lang", dict(Counter(r["lang"] for r in recs)))
    print("problems:", problems or "none")


if __name__ == "__main__":
    main()
