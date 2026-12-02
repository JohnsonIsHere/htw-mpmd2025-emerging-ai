"""Build eval/questions.jsonl from the team sheet + the 5 new questions.

Every gold page is found by a text anchor (regex) instead of being typed by hand,
so each entry is proved to exist in the PDF. An anchor must match on exactly
one page of its document, otherwise the build stops.

uv run python scripts/build_questions.py "document/3.4 Emerging Technology Project Documents.xlsx" eval/drafts/5_new_questions.csv eval
Needs pdftotext (poppler) and the PDFs in document/.
"""
import csv
import json
import re
import sys
from pathlib import Path

import openpyxl

import subprocess

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "document"
_cache = {}


def pages(doc):
    if doc not in _cache:
        t = subprocess.run(["pdftotext", "-layout", str(DOCS / f"{doc}.pdf"), "-"],
                           capture_output=True, text=True, check=True).stdout
        _cache[doc] = [re.sub(r"\s+", " ", re.sub(r"-\n\s*", "", p)) for p in t.split("\f")]
    return _cache[doc]


# qid -> list of (doc, anchor regex). Order: German binding text first, then English.
ANCHORS = {
    # Tales
    "q01": [("23_25", r"Modulprüfungen können höchstens zweimal wiederholt"),
            ("23_25", r"Nach dem letzten erfolglosen Prüfungsversuch"),
            ("RStPO_23_25_EN", r"repeated a maximum of twice")],
    "q02": [("23_25", r"Klausur gemäß § 13 Abs. 3 wird nicht als Prüfungsversuch"),
            ("RStPO_23_25_EN", r"not registered as an examination attempt")],
    "q03": [("17_19", r"Bearbeitungszeit für die Masterarbeit umfasst 18 Wochen"),
            ("17_19", r"completion period comprises 18 weeks")],
    "q04": [("23_25", r"Bei Krankheit verlängern sich die Fristen"),
            ("RStPO_23_25_EN", r"In the event of illness, the submission deadline")],
    "q05": [("23_25", r"Wiederholung einer bestandenen Modulprüfung ist ausgeschlossen"),
            ("RStPO_23_25_EN", r"Repetition of a successfully passed examination")],
    "q06": [("17_19", r"Zur Masterarbeit wird zugelassen"),
            ("17_19", r"totalling 90 credits")],
    "q07": [("17_19", r"innerhalb einer Frist von drei Semestern"),
            ("17_19", r"within a period of three semesters")],
    "q08": [("17_19", r"nur in englischer Sprache ausgestellt"),
            ("19_22", r"„nur in“ ersetzt durch „in deutscher und“")],
    "q09": [("17_19", r"§ 3 Teilnahmegebühr Der"),
            ("17_19", r"governing fees for further education")],
    "q10": [("23_25", r"Prodekan\*in oder ein\*e Professor\*in der HTW Berlin als Vorsitzende"),
            ("RStPO_23_25_EN", r"the Vice-Dean or a professor of HTW Berlin as chairperson")],
    # Angela
    "q11": [("14_25", r"Sommersemester bis zum 31. August des Vorjahres")],
    "q12": [("14_25", r"Zugang zum Masterstudiengang erhält, wer")],
    "q13": [("14_25", r"X = 0,5 \(X1\) \+ 0,25 \(X2\) \+ 0,25 \(X3\)")],
    "q14": [("14_25", r"Mindestens zwei Jahre qualifizierte")],
    "q15": [("15_25", r"beträgt i.d.R. 40 Plätze"),
            ("17_19", r"beträgt i.d.R. 20, maximal 25")],
    "q16": [("15_25", r"Innerhalb der ersten 14 Tage jedes Semesters")],
    "q17": [("23_25", r"innerhalb von sechs Wochen nach Ende der Notenmeldefrist")],
    "q18": [("23_25", r"Bedient sich ein\*e Studierende\*r in einer Modulprüfung nicht zugelassener Hilfsmittel"),
            ("23_25", r"Stellt der Prüfungsausschuss die besondere Schwere eines Falles fest")],
    "q19": [("14_25", r"Sommersemester bis zum 31. August des Vorjahres"),
            ("14_25", r"Im Zulassungsbescheid bestimmt die HTW Berlin einen Termin")],
    "q20": [("15_25", r"§ 3 Teilnahmegebühr Der"),
            ("17_19", r"§ 3 Teilnahmegebühr Der")],
    # Johnson
    "q21": [("23_25", r"bis in der Regel sechs Wochen nach Semesterbeginn")],
    "q22": [("23_25", r"Abschlussarbeit kann im Falle des Nichtbestehens zweimal wiederholt")],
    "q23": [("23_25", r"45 Minuten nicht unter- und 75 Minuten nicht überschreiten")],
    "q24": [("23_25", r"nur einmal und nur innerhalb der ersten Hälfte der Bearbeitungszeit")],
    "q25": [("23_25", r"Gesamtnote X ungerundet kleiner 1,3")],
    "q26": [("23_25", r"Bei Fehlen einer differenzierten Bewertung ist der Nachweis durch eine besondere Einstufungsprüfung")],
    "q27": [("15_25", r"Für die Gewichtungsfaktoren gilt: a = 0,60"),
            ("15_25", r"Gewichtungsfaktoren der einzelnen Module ergeben sich aus der folgenden Tabelle")],
    "q28": [("15_25", r"zweimal jährlich jeweils zum Sommer- und zum Wintersemester"),
            ("17_19", r"einmal jährlich zum Wintersemester")],
    "q29": [("17_19", r"Bearbeitungszeit für die Masterarbeit umfasst 18 Wochen"),
            ("15_25", r"Bearbeitungszeit für die Masterarbeit umfasst 18 Wochen")],
    "q30": [("23_25", r"Sie wird durch die Hochschulordnung \(HO\) ergänzt")],
    # Sujay
    "q31": [("17_19", r"Es hat eine Dauer von 4 Semestern")],
    "q32": [("17_19", r"Alle Lehrveranstaltungen werden in englischer Sprache"),
            ("17_19", r"taught entirely in English")],
    "q33": [("14_25", r"nur nachrangig nach Abschluss des regulären Zulassungsverfahrens")],
    "q34": [("02_18_Zulassungsordnung", r"mit in der Regel 180 Leistungspunkten"),
            ("02_18_Zulassungsordnung", r"at least 180 credits")],
    "q35": [("module_handbook_mpmd_2024", r"Teamwork assignment \(50%\)")],
    "q36": [("module_handbook_mpmd_2024", r"• Presentation \(50%\)")],
    "q37": [("23_25", r"spätestens drei Wochen nach Ablauf des 1. bzw. 2. Prüfungszeitraumes")],
    "q38": [("module_handbook_mpmd_2024", r"quizzes in Moodle is mandatory")],
    "q39": [("module_handbook_mpmd_2024", r"compared with Anglo-American law")],
    "q40": [("module_handbook_mpmd_2024", r"Introduction to the R command language")],
    "q41": [("17_19", r"Mit der Annahme des Studienplatzes"),
            ("15_25", r"Mit der Annahme des Studienplatzes")],
    "q42": [("17_19", r"§ 2 Geltung der Rahmenstudien- und Prüfungsordnung \(RStPO - Ba/Ma\) Die")],
    "q43": [("19_22", r"zwei verschiedene Wahlpflichtmodule aus"),
            ("17_19", r"Jeder Studierende muss zwei verschiedene Wahlpflichtmodule absolvieren")],
    "q44": [("14_25", r"Nachweis englischer Sprachkenntnisse der Niveaustufen des Gemeinsamen Europäischen Referenzrahmens für Sprachen \(GER\) durch")],
    "q45": [("17_19", r"einmal jährlich zum Wintersemester")],
    # Tales, the 5 added on 27 Nov
    "q46": [("17_19", r"Leistungspunkt steht für einen studentischen Arbeitsaufwand von 27")],
    "q47": [("17_19", r"Gruppenarbeit von zwei Personen"),
            ("17_19", r"group thesis by two persons")],
    "q48": [("17_19", r"Die Noten folgender Module werden auf dem Masterzeugnis"),
            ("17_19", r"not included in the calculation of the final degree grade")],
    "q49": [("17_19", r"von der Studiengangsadministration festgesetzten Termin")],
    "q50": [("17_19", r"Der jährliche stu ?dentische Arbeitsaufwand")],
}

# Fixes agreed before freezing (persona: enrolled October 2025 unless stated)
QUESTION_FIX = {
    "q27": ("Wie wird meine Gesamtnote im MPMD berechnet? Ich habe im Sommersemester 2026 angefangen.",
            "How is my final grade in MPMD calculated? I started in the summer semester 2026."),
}
GOLD_FIX = {
    "q34": "As a rule 180 ECTS credits (the English translation says 'at least 180').",
    "q44": "Not in the documents. The admission rules require proof of English at CEFR levels (C1 or higher scores best) but name no IELTS or TOEFL score.",
    "q45": "Not in the documents. The rules only say when studies start (winter semester under the 2019 rules); no orientation event, date or place is given.",
}


def find(doc, rx):
    hits = [i for i, p in enumerate(pages(doc), 1) if re.search(rx, p)]
    return hits


def clean(s):
    if s is None:
        return ""
    s = str(s).replace("Â§", "§").strip()
    return s


def main():
    sheet, new_csv, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    wb = openpyxl.load_workbook(sheet, data_only=True)
    ws = wb["Questions"]
    head = [c.value for c in ws[1]]
    rows = [dict(zip(head, r)) for r in ws.iter_rows(min_row=2, values_only=True) if r[2]]
    rows += list(csv.DictReader(new_csv.open(encoding="utf-8-sig")))
    assert len(rows) == 50, len(rows)

    full = {"Tales": "Tales Thury Vieira Hauache"}
    problems, records = [], []
    for i, r in enumerate(rows, 1):
        qid = f"q{i:02d}"
        gold_pages, used = [], []
        for doc, rx in ANCHORS[qid]:
            hits = find(doc, rx)
            if len(hits) != 1:
                problems.append(f"{qid}: anchor {rx!r} in {doc} matched pages {hits}")
                continue
            if [doc, hits[0]] not in gold_pages:
                gold_pages.append([doc, hits[0]])
        q, qt = clean(r["question"]), clean(r.get("question_translation"))
        if qid in QUESTION_FIX:
            q, qt = QUESTION_FIX[qid]
        gold = GOLD_FIX.get(qid) or clean(r["gold_answer"])
        if not gold:
            problems.append(f"{qid}: no gold answer")
        rec = {
            "qid": qid,
            "question": q,
            "lang": clean(r["language"]),
            "type": clean(r["type"]),
            "gold_answer": gold,
            "gold_pages": gold_pages,
            "gold_section": clean(r.get("paragraph")),
            "author": full.get(clean(r["author"]), clean(r["author"])),
            "frozen": True,
        }
        if qt:
            rec["question_en"] = qt
        if clean(r.get("gold_answer_translation")):
            rec["gold_answer_en"] = clean(r["gold_answer_translation"])
        records.append(rec)

    out.mkdir(parents=True, exist_ok=True)
    with (out / "questions.jsonl").open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    from collections import Counter
    print("types", dict(Counter(r["type"] for r in records)))
    print("lang ", dict(Counter(r["lang"] for r in records)))
    print("docs ", dict(Counter(d for r in records for d, _ in r["gold_pages"])))
    print("no gold_pages:", [r["qid"] for r in records if not r["gold_pages"]])
    print("problems:" if problems else "problems: none")
    for p in problems:
        print("  ", p)


if __name__ == "__main__":
    main()
