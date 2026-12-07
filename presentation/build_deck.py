"""Build presentation/DRAGulator_final.pptx from the team's kick-off deck (presentation/DRAGulator_template.pptx).

    uv run --with python-pptx python presentation/build_deck.py

The template is never changed. Every slide is defined below: edit the text here (e.g. replace a red
"[... to confirm]" placeholder made with ph(...)) and rerun. Style copied from the template: Space Grotesk
titles, Inter body, JetBrains Mono for file names, navy 14213D, accent 2F5FD0, grey 4A5568, card border C9CED8,
backgrounds F7F6F2 / ECEEF3. Every number comes from the repo; each slide's footer names its source.
python-pptx is only needed to build the deck, so it is not a project dependency (hence --with).
"""
import copy
import sys
from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
SRC = sys.argv[1] if len(sys.argv) > 1 else HERE / "DRAGulator_template.pptx"
OUT = sys.argv[2] if len(sys.argv) > 2 else HERE / "DRAGulator_final.pptx"
NAVY, ACC, GREY, BORDER = "14213D", "2F5FD0", "4A5568", "C9CED8"
OFF, BLUE, LIGHT, MUTED, PLACE = "F7F6F2", "ECEEF3", "8FB0FF", "6B7280", "B4472B"
HEAD, BODY, MONO = "Space Grotesk", "Inter", "JetBrains Mono"
rgb = lambda h: RGBColor.from_string(h)

prs = Presentation(SRC)
LAYOUT = prs.slide_layouts[0]
orig = list(prs.slides)  # 0..8 = template slides 1..9


# ---------- helpers ----------
def set_bg(slide, hexcol):
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb(hexcol)


def _run(p, text, font=BODY, size=14, bold=False, color=GREY, italic=False):
    r = p.add_run()
    r.text = text.replace(' %', '\u00a0%')
    f = r.font
    f.name, f.size, f.bold, f.italic = font, Pt(size), bold, italic
    f.color.rgb = rgb(color)
    return r


def text(slide, x, y, w, h, paras, font=BODY, size=14, bold=False, color=GREY, align=PP_ALIGN.LEFT,
         spacing=1.17, after=0, anchor=MSO_ANCHOR.TOP, name=None):
    """paras: str | list of paragraphs; a paragraph is str or list of (text, opts) runs."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(paras, str):
        paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(after)
        runs = [(para, {})] if isinstance(para, str) else para
        for t, o in runs:
            _run(p, t, o.get("font", font), o.get("size", size), o.get("bold", bold), o.get("color", color),
                 o.get("italic", False))
    return tb


def ph(t):
    """A visible placeholder for something a teammate has to supply."""
    return (t, {"italic": True, "color": PLACE})


def card(slide, x, y, w, h, fill="FFFFFF"):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.047
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    s.line.color.rgb = rgb(BORDER)
    s.line.width = Pt(1)
    st = s._element.find(qn('p:style'))
    if st is not None:
        s._element.remove(st)
    s.text_frame.text = ""
    return s


def kicker(slide, t):
    text(slide, 0.89, 0.62, 11.9, 0.26, t.upper(), size=14, bold=True, color=ACC, name="Kicker")


def title(slide, t, size=34):
    text(slide, 0.89, 0.95, 11.6, 1.05, t, font=HEAD, size=size, bold=True, color=NAVY, spacing=1.0, name="Title")


def footer(slide, t):
    text(slide, 0.89, 6.98, 11.6, 0.3, t, size=10, color=MUTED, name="Sources")


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


def new_slide(bg=OFF):
    s = prs.slides.add_slide(LAYOUT)
    set_bg(s, bg)
    return s


def boxed(slide, x, y, w, h, head, body, head_size=17, body_size=13, head_color=NAVY):
    card(slide, x, y, w, h)
    text(slide, x + 0.22, y + 0.2, w - 0.44, 0.35, head, font=HEAD, size=head_size, bold=True, color=head_color)
    text(slide, x + 0.22, y + 0.62, w - 0.44, h - 0.8, body, size=body_size, after=5)


def stat(slide, x, y, w, h, big, label, sub, big_color=NAVY):
    card(slide, x, y, w, h)
    text(slide, x + 0.22, y + 0.15, w - 0.44, 0.75, big, font=HEAD, size=36, bold=True, color=big_color)
    text(slide, x + 0.22, y + 0.92, w - 0.44, 0.3, label, size=13, bold=True, color=NAVY)
    text(slide, x + 0.22, y + 1.24, w - 0.44, h - 1.35, sub, size=12)


def _cell_border(cell, color="C5C4C1"):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        ln = etree.SubElement(tcPr, qn(tag), w="12700", cap="flat", cmpd="sng")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr"), val=color)


def table(slide, x, y, colw, rows, size=12, row_h=0.36, head_fill="E5E4E0", bold_first_col=False):
    nrows, ncols = len(rows), len(rows[0])
    gs = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(sum(colw)), Inches(row_h * nrows))
    tbl = gs.table
    tblPr = tbl._tbl.tblPr
    for k in ("firstRow", "bandRow"):
        tblPr.set(k, "0")
    for j, w in enumerate(colw):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.05)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            runs = [(val, {})] if isinstance(val, str) else [val] if isinstance(val, tuple) else val
            for t, o in runs:
                _run(p, t, o.get("font", BODY), o.get("size", size),
                     o.get("bold", i == 0 or (bold_first_col and j == 0)), o.get("color", NAVY),
                     o.get("italic", False))
            if i == 0:
                c.fill.solid()
                c.fill.fore_color.rgb = rgb(head_fill)
            else:
                c.fill.background()
            _cell_border(c)
    return gs


def style_chart(chart, colors, size=11):
    chart.font.name = BODY
    chart.font.size = Pt(size)
    chart.font.color.rgb = rgb(GREY)
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.TOP
    chart.legend.include_in_layout = False
    chart.legend.font.size = Pt(size)
    va = chart.value_axis
    va.maximum_scale, va.minimum_scale, va.major_unit = 100, 0, 25
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb("D9DCE3")
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(size - 1)
    ca = chart.category_axis
    ca.format.line.color.rgb = rgb(BORDER)
    ca.tick_labels.font.size = Pt(size - 1)
    plot = chart.plots[0]
    plot.gap_width, plot.overlap = 60, -5
    for s, col in zip(plot.series, colors):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = rgb(col)
        s.invert_if_negative = False
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format, dl.number_format_is_linked = '0', False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(size - 2)
    dl.font.color.rgb = rgb(NAVY)


def set_shape_text(shape, paras):
    """Replace a template shape's text, keeping the first run's formatting."""
    tf = shape.text_frame
    first = tf.paragraphs[0]
    rpr = copy.deepcopy(first.runs[0]._r.find(qn("a:rPr")))
    ppr = first._p.find(qn("a:pPr"))
    ppr = copy.deepcopy(ppr) if ppr is not None else None
    txBody = tf._txBody
    for p in list(txBody.findall(qn("a:p"))):
        txBody.remove(p)
    if isinstance(paras, str):
        paras = [paras]
    for para in paras:
        p = etree.SubElement(txBody, qn("a:p"))
        if ppr is not None:
            p.append(copy.deepcopy(ppr))
        runs = [(para, {})] if isinstance(para, str) else para
        for t, o in runs:
            r = etree.SubElement(p, qn("a:r"))
            rp = copy.deepcopy(rpr)
            if o.get("italic"):
                rp.set("i", "1")
            if "bold" in o:
                rp.set("b", "1" if o["bold"] else "0")
            if "color" in o:
                for sf in rp.findall(qn("a:solidFill")):
                    rp.remove(sf)
                sf = etree.Element(qn("a:solidFill"))
                etree.SubElement(sf, qn("a:srgbClr"), val=o["color"])
                rp.insert(0, sf)
            r.append(rp)
            etree.SubElement(r, qn("a:t")).text = t.replace(' %', '\u00a0%')


def shape(slide, name):
    return next(s for s in slide.shapes if s.name == name)


SPEAKERS = "Sujay Suhas Gaikwad · Lakshya Garg · Chang Hsuan Yang · Tales Thury Vieira Hauache · Angela Salapa"

# ======================================================================
# 1 Title (template slide 1, edited) — Angela
s1 = orig[0]
set_shape_text(shape(s1, "Google Shape;16;p3"), "MPMD 3.4 · EMERGING TECHNOLOGIES AND AI · FINAL PRESENTATION · 7 DEC 2026")
set_shape_text(shape(s1, "Google Shape;17;p3"), "DRAGulator")
set_shape_text(shape(s1, "Google Shape;18;p3"),
               "A retrieval assistant that answers MPMD exam-rule questions only from HTW's official regulations, "
               "and the measurement of how far to trust it.")
sub = shape(s1, "Google Shape;18;p3")
sub.height = Inches(0.8)
text(s1, 0.89, 5.55, 11.9, 0.35, SPEAKERS, size=14, color="C9D3E6")
text(s1, 0.89, 5.95, 11.9, 0.3, "Roles A Data · B Search · C Answers · D Testing · E Business & law", size=12,
     color=LIGHT)
notes(s1, "ANGELA (0:30)\n\nWe built DRAGulator: an assistant that answers MPMD students' exam-rule questions only "
          "from the official HTW regulations, with document, paragraph and page, or says the answer is not in the "
          "documents. The real product is the measurement: how often it is right, how often it makes things up, "
          "and what an answer costs. Five of us, one role each, in the order you will hear us.")

# 2 Problem and named user (template slide 2, edited) — Angela
s2 = orig[1]
set_shape_text(shape(s2, "Google Shape;24;p4"), "TECHNOLOGY & APPLICATION")
set_shape_text(shape(s2, "Google Shape;25;p4"),
               "A student asks about exam rules; the binding answer is in German, in one of eight PDFs")
set_shape_text(shape(s2, "Google Shape;27;p4"), "Named user and context")
set_shape_text(shape(s2, "Google Shape;28;p4"), [
    [("MPMD student ", {}), ("enrolled", {"bold": True}), (" in October 2025, asking in English or German), e.g. "
     "“How often can I retake a failed exam?”", {})]])
set_shape_text(shape(s2, "Google Shape;30;p4"), "The task the retrieval assistant has:")
set_shape_text(shape(s2, "Google Shape;31;p4"),
               "Find the rule that applies to their cohort, with document, § and page, or hear clearly that "
               "the regulations do not say.")
set_shape_text(shape(s2, "Google Shape;33;p4"), "Measured outcome")
set_shape_text(shape(s2, "Google Shape;34;p4"),
               "On 50 frozen questions: share correct, share hallucinated, refusals, and € per answer.")
set_shape_text(shape(s2, "Google Shape;35;p4"), [
    [("Technology: ", {"bold": True, "color": NAVY}),
     ("retrieval-augmented generation (RAG). First, a search finds the right passages in the regulations "
      "(English or German). Then, a model writes a short answer but it may ", {}),
     ("only", {"bold": True}), (" use what the search found and it must cite it.", {})]])
shape(s2, "Google Shape;35;p4").height = Inches(1.0)
footer(s2, "Sources: Emerging_AI_Showcase.pdf, course brief (A) · eval/questions.jsonl (own test set)")
notes(s2, "ANGELA (1:00)\n\nThe user is an MPMD student. MPMD is taught in English, but the rules are binding "
          "only in German and spread over eight PDFs that refer to each other, and which one applies depends on "
          "when you enrolled. The outcome we measure is whether the answer is correct and supported by the cited "
          "page, or a correct refusal. Default asker in our test set: enrolled October 2025.")

# 3 Maturity & hype (new) — Angela
s3 = new_slide(BLUE)
kicker(s3, "Maturity & hype: how ready is the technology?")
title(s3, "The method is mature, our prototype is not")
table(s3, 0.89, 2.25, [1.55, 4.15], [
    ["Attribute", "Evidence"],
    ["Novelty", [("It's ", {}), ("new", {"bold": True}), (": answers tied to one fixed set of documents, with page citations", {})]],
    ["Growth", [("It's ", {}), ("growing", {"bold": True}), (": Gartner calls RAG foundational for GenAI apps (B)", {})]],
    ["Coherence", [("It's ", {}), ("settling", {"bold": True}), (" into one standard setup: embeddings + reranker + LLM API; built without a framework", {})]],
    ["Impact", [("The impact is ", {}), ("large", {"bold": True}), (": €2.86 per staff answer vs €0.00063 per RAG answer (slide 13)", {})]],
    ["Uncertainty", [("It's still ", {}), ("uncertain", {"bold": True}), (": 66 % correct, 8 % hallucination on our 50 questions; liability", {})]],
], size=12, row_h=0.62, bold_first_col=True)
boxed(s3, 6.95, 2.25, 5.5, 3.95, "Where it sits", [
    [("TRL: ", {"bold": True, "color": NAVY}), ("RAG in general 7–9, companies sell it (Gartner via TechRepublic, B). "
                                               "Our prototype 4–5: validated on 50 questions in the lab, never used by real students.", {})],
    [("Hype cycle: ", {"bold": True, "color": NAVY}), ("generative AI passed peak in 2025 & entered the trough of disillusionment (Gartner TMCnet, B).", {})],
    [("Adoption: ", {"bold": True, "color": NAVY}), ("universities are early adopters; Georgia State's chatbot: 21.4 % less “summer melt”, "
                                                    "< 1 % of 50,000+ messages needed staff (Campus Technology 2017, B).", {})],
    [("Life cycle: ", {"bold": True, "color": NAVY}), ("ascent", {"bold": True, "color": NAVY}),
     (". Adoption is growing fast and the method is settling, but it isn't mature yet: how to test and trust it is still open.", {})],
], body_size=12.5)
footer(s3, "Sources: Shein 2025, TechRepublic (B) · Tehrani 2025, TMCnet (B) · Ravipati 2017, Campus Technology (B) · own results: eval/results.csv")
notes(s3, "ANGELA (1:30)\n\nFive attributes from lecture 01 on the left, each with our evidence. Maturity: RAG as "
          "a pattern is in products (TRL 7–9 per Gartner, secondary source, grade B). Our own system is a lab "
          "prototype: TRL 4–5, our own assessment. Hype: generative AI is in the trough after the peak, which fits "
          "what we found: it works, but not well enough to run unsupervised. Open uncertainties: accuracy 66 %, "
          "legal liability for a wrong rule, rules changing every year.")

# 4 Documents (template slide 3, edited) — Sujay
s4 = orig[2]
for sh in s4.shapes:
    if sh.has_text_frame and sh.text_frame.text.startswith("THE DADA"):
        set_shape_text(sh, "THE DATA: OUR DOCUMENTS")
    if sh.has_table:
        tbl = sh.table
        rows = tbl._tbl.findall(qn("a:tr"))

        def set_cell(r, c, t):
            cell = tbl.cell(r, c)
            para = cell.text_frame.paragraphs[0]
            para.runs[0].text = t
            for extra in para.runs[1:]:
                extra._r.getparent().remove(extra._r)
        set_cell(6, 0, "02_18")
        set_cell(6, 1, "Admission rules 2017 (AMBl. 02/18)")
        set_cell(6, 2, "repealed with effect from 30 Nov 2025")
        set_cell(7, 1, "Module handbook: semester, credits, how each module is assessed")
        set_cell(7, 2, "descriptive only, not a regulation")
footer(s4, "Sources: HTW Amtliche Mitteilungsblätter 23/25, 15/25, 17/19, 19/22, 14/25, 02/18; MPMD module handbook 2024 (all A) · data/documents.json")
notes(s4, "SUJAY (1:00)\n\nEight PDFs. Only the German texts are binding. Which programme rules apply depends on "
          "the enrolment date: before 1 April 2026 the 2019 rules plus the 2022 amendment, from 1 April 2026 the "
          "2024 rules. Precedence: programme rules beat general rules, newer beats older for the students it "
          "covers, an amendment changes only the paragraphs it names. Typical trap: the 2019 rules say "
          "certificates only in English; the 2022 amendment says German and English.")

# 5 The AI task (new) — Sujay
s5 = new_slide(OFF)
kicker(s5, "The AI task")
title(s5, "Three AI tasks in a chain; the hard one is picking the rule version that applies")
for i, (h, b) in enumerate([
    ("1 · Cross-lingual search", [[("In: ", {"bold": True, "color": NAVY}), ("a question in English or German", {})],
                                  [("Out: ", {"bold": True, "color": NAVY}), ("top 5 of 737 chunks, mostly German legal text", {})]]),
    ("2 · Grounded answer", [[("In: ", {"bold": True, "color": NAVY}), ("question + 5 passages", {})],
                             [("Out: ", {"bold": True, "color": NAVY}), ("1–3 sentences; every claim cites a passage, shown as document, § and page", {})]]),
    ("3 · Refusal", [[("When: ", {"bold": True, "color": NAVY}), ("the passages don't contain the fact, incl. near misses", {})],
                     [("Out: ", {"bold": True, "color": NAVY}), ("“This is not in the regulations I have.” and a pointer to the programme office", {})]]),
]):
    boxed(s5, 0.9 + i * 3.94, 2.25, 3.65, 2.05, h, b, head_size=16)
text(s5, 0.89, 4.8, 11.6, 1.9, [
    [("The hard part: ", {"bold": True, "color": NAVY}),
     ("the right version. 2019 rules + 2022 amendment vs 2024 rules, general vs programme rules. Example q08: "
      "certificate language changed from “English only” to German and English.", {})],
    [("Rejected formulations: ", {"bold": True, "color": NAVY}),
     ("closed-book QA (98 % of answers ungrounded) · all documents in the prompt (51× the cost, no significant "
      "gain) · showing students a confidence number (always 100 %).", {})],
], size=14, after=8)
footer(s5, "Sources: docs/role_C_decisions.md · eval/results.csv, eval/final50_grading/mcnemar_final50.csv (own runs)")
notes(s5, "SUJAY (1:15)\n\nThe system does three AI tasks: cross-lingual search, grounded generation with "
          "citations, and abstention. The hard one is not finding text but choosing the version that applies to "
          "the student. We rejected three formulations; the numbers behind them come later in the talk.")

# 6 Chunking (new) — Sujay
s6 = new_slide(BLUE)
kicker(s6, "Data: chunking experiment")
title(s6, "Section chunks found more gold pages than fixed windows with dense search")
stat(s6, 0.9, 2.25, 2.75, 2.0, "67.5 %", "Section chunks · 737", "Recall@5, dense search, 27 of 40 answerable")
stat(s6, 3.85, 2.25, 2.75, 2.0, "55.0 %", "Fixed windows · 262", "Recall@5, dense search, 22 of 40 answerable", big_color=GREY)
table(s6, 0.9, 4.5, [2.3, 1.85, 1.55], [
    ["Search method", "Section", "Fixed"],
    ["BM25", "47.5 %", "32.5 %"],
    ["Dense (bge-m3)", "67.5 %", "55.0 %"],
    ["Hybrid RRF", "55.0 %", "52.5 %"],
    ["RRF + rerank", "57.5 %", "57.5 %"],
], size=12, row_h=0.4)
boxed(s6, 6.95, 2.25, 5.5, 2.05, "Multi-page fix", [
    "486 of 737 section chunks span more than one page. Checking only a chunk's first page dropped gold pages: "
    "coverage rose from 255 to 269 pages (section) and 220 to 270 (fixed) after counting every page (Role C fix)."],
       body_size=12.5)
boxed(s6, 6.95, 4.5, 5.5, 2.0, "Limit", [
    "Retrieval only. Answer accuracy on fixed chunks was not graded; V2 on fixed chunks refused 4 of 40 answerable "
    "questions vs 10 of 40 on section chunks, so the answer-level comparison is open."], body_size=12.5)
footer(s6, "Sources: data/processed/chunks_{section,fixed}.jsonl · runs/b_*_8doc (own runs, scripts/eval_retrieval.py) · docs/role_C_decisions.md 3.2")
notes(s6, "SUJAY (1:00)\n\nI compared fixed token windows with section-based chunks that keep each paragraph "
          "together. With dense search, section chunks put a gold page in the top 5 for 27 of 40 questions, fixed "
          "windows for 22. With RRF plus rerank they tie. The multi-page fix made sure every page a chunk covers "
          "counts. Limit: we only graded answers on section chunks.")

# 7 Pipeline and stack (template slide 4, edited) — Lakshya
s7 = orig[3]
set_shape_text(shape(s7, "Google Shape;50;p6"), "METHOD & BUILD")
set_shape_text(shape(s7, "Google Shape;51;p6"), "Five roles, one file each: pretrained models plus retrieval, no fine-tuning")
for sid, who in [(55, "Sujay"), (60, "Lakshya"), (65, "Chang"), (70, "Tales"), (75, "Angela")]:
    # owner's name on a second line in the same mono style as the hand-over file name
    tf = shape(s7, f"Google Shape;{sid};p6").text_frame
    new_p = copy.deepcopy(tf.paragraphs[0]._p)
    tf._txBody.append(new_p)
    tf.paragraphs[-1].runs[0].text = who
set_shape_text(shape(s7, "Google Shape;76;p6"), [
    [("Role D twice: ", {"bold": True, "color": NAVY}),
     ("the 50 questions at the start, the grades at the end. Every hand-over is a file with a fixed format, so "
      "each part was built and tested alone.", {})]])
boxed(s7, 0.9, 5.25, 11.55, 1.5, "Stack", [
    "PyMuPDF (PDF text) · bge-m3 embeddings via Ollama · BM25 (rank_bm25) · cross-encoder BAAI/bge-reranker-v2-m3 "
    "· gemini-3.1-flash-lite at temperature 0 · numpy, no vector database · Python 3.12, no LangChain. "
    "Training approach: pretrained as-is + RAG. Large parts of the code came from coding agents (slide 15)."],
       head_size=15, body_size=12.5)
footer(s7, "Sources: docs/HANDOVERS.md · Chen et al. 2024, M3-Embedding (B) · BAAI bge-reranker-v2-m3 model card (A) · Robertson & Zaragoza 2009, BM25 (A)")
notes(s7, "LAKSHYA (1:00)\n\nThe architecture is a chain: A cuts PDFs into chunks, B finds the top 5 per "
          "question, C answers from them, D grades, E turns tokens into cost. No fine-tuning: pretrained models "
          "and retrieval. No vector database: about 1,000 chunks fit in one numpy matrix.")

# 8 Retrieval chart (new) — Lakshya
s8 = new_slide(OFF)
kicker(s8, "Search: Recall@5 on 40 answerable questions")
title(s8, "Reranking the dense top 15 found a gold page for 31 of 40 questions")
cd = CategoryChartData()
cd.categories = ["BM25", "Dense", "Hybrid RRF", "RRF + rerank", "Dense + rerank"]
cd.add_series("All (40)", (47.5, 67.5, 55.0, 57.5, 77.5))
cd.add_series("English (28)", (28.6, 53.6, 35.7, 39.3, 67.9))
cd.add_series("German (12)", (91.7, 100, 100, 100, 100))
gf = s8.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.8), Inches(2.1), Inches(7.3), Inches(4.7), cd)
style_chart(gf.chart, [NAVY, ACC, LIGHT])
boxed(s8, 8.4, 2.25, 4.05, 2.15, "Chosen on dev, not on the test", [
    "29 dev/practice questions: dense + rerank 79.3 % vs dense 62.1 %. Then run once on the frozen 50: 77.5 %."],
       head_size=15, body_size=12.5)
boxed(s8, 8.4, 4.6, 4.05, 2.15, "Why BM25 fails", [
    "English questions over German text: BM25 28.6 % EN vs 91.7 % DE. Counting the official English translation "
    "of the gold paragraph, dense + rerank reaches 35/40 (87.5 %)."], head_size=15, body_size=12.5)
footer(s8, "Sources: runs/b_*_bgem3_section_8doc, runs/c_devret29_* (own runs, section chunks) · Cormack et al. 2009, RRF (A)")
notes(s8, "LAKSHYA (1:30)\n\nRecall@5: is any gold page among the pages of the top 5 chunks. German questions are "
          "easy for every method. English questions are where methods differ: BM25 matches words, and English "
          "words don't appear in German text. Reranking the dense top 15 with a cross-encoder, without BM25 in "
          "the candidates, was chosen on dev questions only and then run once on the 50: 77.5 %, or 87.5 % if a "
          "hit on the official English translation counts.")

# 9 Answer ladder (new) — Chang
s9 = new_slide(BLUE)
kicker(s9, "The answer step")
title(s9, "Six prompt variants, each adds one rule; run on gold pages and on search results")
table(s9, 0.9, 2.25, [0.85, 4.85], [
    ["", "What the prompt adds"],
    ["CB", "nothing: question only, no passages (closed-book)"],
    ["V0", "passages + “cite them”"],
    ["V1", "+ strict citations + fixed refusal sentence"],
    ["V1D", "+ explain conditions with a verbatim quote"],
    ["V1T", "+ confidence target t = 0.75, “Confidence: NN%”"],
    ["V2", "+ scope line per passage + version / precedence rules"],
], size=12.5, row_h=0.5, bold_first_col=True)
boxed(s9, 6.95, 2.25, 5.5, 2.1, "Gold mode vs retrieval mode", [
    "Gold: the model gets the gold pages, so every error is the answer step's. Retrieval: the search top 5, so "
    "extra errors are search misses. Same chunks, prompt and model."], head_size=15, body_size=12.5)
boxed(s9, 6.95, 4.55, 5.5, 2.2, "Model: gemini-3.1-flash-lite", [
    "Temperature 0, responses cached. Rejected gemini-3.8-flash: 1 answer in 9 h on the free tier, and it billed "
    "288 output tokens for a 49-token reply (239 hidden reasoning tokens, ≈ 6×)."], head_size=15, body_size=12.5)
footer(s9, "Sources: src/answer/prompts.py · docs/role_C_decisions.md 1.1–1.5, 4.1–4.2 · Google Gemini API docs, thinking and pricing (A) · Kalai et al. 2025 (B)")
notes(s9, "CHANG (1:15)\n\nEach variant adds one block to the prompt, so a difference between two variants is "
          "caused by that block. CB is the closed-book baseline from lecture 05. V1T tests Kalai et al.'s "
          "confidence target: a wrong answer costs t/(1−t) = 3 points. V2 adds a scope line per passage and "
          "precedence rules. Every variant runs twice: on the gold pages and on the search results. Model "
          "choice: thinking models bill hidden reasoning tokens as output, so cost per answer must count them.")

# 10 Failures / calibration / LC ablation (new) — Chang
s10 = new_slide(OFF)
kicker(s10, "Evidence: what failed")
title(s10, "Three lessons: the model's confidence is useless, search is the weak link, and more text is no fix")
def insight(slide, x, head, big, label, body, y=2.25, w=3.65, h=3.85):
    """Card: lesson as heading, one big number, then two short lines and the takeaway."""
    card(slide, x, y, w, h)
    text(slide, x + 0.22, y + 0.2, w - 0.44, 0.35, head, font=HEAD, size=15, bold=True, color=NAVY)
    text(slide, x + 0.22, y + 0.62, w - 0.44, 0.75, big, font=HEAD, size=38, bold=True, color=ACC)
    text(slide, x + 0.22, y + 1.4, w - 0.44, 0.5, label, size=11.5, color=GREY)
    text(slide, x + 0.22, y + 2.05, w - 0.44, h - 2.2, body, size=13, after=5)


insight(s10, 0.9, "1 · It is always “100 % sure”", "100 %", "stated confidence on every answer, wrong ones included", [
    "A number that never changes tells the student nothing.",
    [("So we show the source page, not a confidence score.", {"bold": True, "color": NAVY})]])
insight(s10, 4.84, "2 · Most errors start in search", "10 to 3", "", [
    "The right page was found more often (68 % → 78 %), so wrongly refused questions fell from 10 to 3.", "",
    [("Better search helps more than a better prompt.", {"bold": True, "color": NAVY})]])
insight(s10, 8.78, "3 · All 270 pages in the prompt", "≈ 50×", "the cost per answer, for 74 % vs 66 % correct (no clear difference on 50 questions)", [
    "It still answered from a repealed rule.",
    [("Picking the version that applies stays the hard part.", {"bold": True, "color": NAVY})]])
footer(s10, "Sources: runs/c_final50_*_V1T/calibration.json · eval/final50_grading/summary_final50.csv, mcnemar_final50.csv · eval/results.csv · runs/c_dev21p2_longcontext_flashlite31_V2 (own runs) · lecture 05, four failure causes")
notes(s10, "CHANG (1:30)\n\n"
          "1. Confidence: V1T asked for a stated confidence. Every answer said 100 %, so the Brier score is just one "
          "minus accuracy (0.025 on 40 gold answers) and slightly worse than always stating the average (0.0244). "
          "The confidence target worked as a refusal rule, not as calibration. That is why students see evidence, "
          "not a number (lecture 06, UX for uncertainty).\n"
          "2. Search: same prompt V2, first search (dense) vs final search (dense + reranker): correct 27 → 33 of 50, "
          "Recall@5 27/40 → 31/40, wrong refusals 10 → 3. McNemar p = 0.15, so a direction, not a proven gain; "
          "hallucination rose 4 % → 8 %. Prompt variants moved retrieval accuracy by at most 4 points (54–58 %). "
          "With the gold pages, 0 wrong refusals in every variant. Example causes (lecture 05): retrieval miss (q31, q48 refused in every search run), "
          "passage ignored (q36), outdated or wrong rule (q15, capacity instead of places admitted), citation not "
          "supporting (4 V2 dates came from our own scope line).\n"
          "3. Long context: 37 vs 33 correct of 50, McNemar p = 0.34, €32.17 vs €0.63 per 1,000 answers (≈ 51×). "
          "On practice question dev-c-21 it answered from the repealed 2018 admission rules.\n"
          "Limits: 50 team-written questions, one model, one run per variant, each answer graded once.")

# 11 Eval design (new) — Tales
s11 = new_slide(BLUE)
kicker(s11, "Evidence: how we measured")
title(s11, "50 frozen questions, 450 blind labels, one definition of hallucination")
stat(s11, 0.9, 2.25, 3.65, 2.1, "50", "Frozen questions", "30 simple · 10 tricky · 10 no-answer; 15 in German. Tuning only on 15 practice + 21 dev questions.")
stat(s11, 4.84, 2.25, 3.65, 2.1, "450", "Blind human labels", "9 runs × 50 answers; 5 graders × 90; run names and chunk ids hidden.")
stat(s11, 8.78, 2.25, 3.65, 2.1, "κ 0.713", "Human–human agreement", "Tales vs Chang on 30 practice answers: 83.3 % agreement.")
boxed(s11, 0.9, 4.6, 11.55, 2.15, "Definitions", [
    [("Accuracy ", {"bold": True, "color": NAVY}), ("= correct / 50.  ", {}),
     ("Hallucination ", {"bold": True, "color": NAVY}), ("= wrong, or the cited page does not support the claim.  ", {}),
     ("Penalty ", {"bold": True, "color": NAVY}), ("+1 correct, 0 refusal or partial, −3 wrong (t = 0.75).", {})],
    [("Statistics: ", {"bold": True, "color": NAVY}), ("95 % Wilson ranges; exact McNemar for paired comparisons on the same 50 questions.  ", {}),
     ],
    [("AI judge: ", {"bold": True, "color": NAVY}), ("Qwen2.5 7B, run locally via Ollama, graded the same 450 answers. 71 % agreement with us (κ 0.52), "
     "below 83 % between two humans; it caught only 2 of 31 wrong refusals.", {})]], head_size=15, body_size=12.5)
footer(s11, "Sources: eval/questions.jsonl · eval/LABELLING_GUIDE.md · docs/role_D_decisions.md · eval/judge/t1_human_vs_human (own)")
notes(s11, "TALES (1:15)\n\nThe 50 questions were frozen before any final run; tuning used separate practice and "
          "dev questions. Every answer was graded blind by one of five graders against one rubric. Hallucination "
          "has one definition for every table. Kappa 0.713 is our human-human agreement on a double-labelled "
          "sample. The AI judge got the same guide and the gold answer, with the run name hidden. It agrees less with "
          "us than we agree with each other, and it almost never flags a wrong refusal, so the human labels stay "
          "the reference.")

# 12 Results (new) — Tales
s12 = new_slide(OFF)
kicker(s12, "Evidence: final results, 50 questions")
title(s12, "Grounding is the one significant effect at n = 50")
cd = CategoryChartData()
cd.categories = ["CB", "V1 gold", "V1T gold", "V2 gold", "V1 dense", "V1T dense", "V2 dense", "V2 d+rerank", "LC"]
cd.add_series("Correct %", (36, 76, 78, 76, 58, 58, 54, 66, 74))
cd.add_series("Hallucination %", (98, 4, 2, 6, 2, 4, 4, 8, 8))
gf = s12.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.8), Inches(2.0), Inches(7.6), Inches(4.85), cd)
style_chart(gf.chart, [NAVY, PLACE], size=11)
heads = [
    ("Grounding works. ", "vs closed-book: 66 % vs 36 % correct (p = 0.0015), 8 % vs 98 % hallucination (p < 0.0001)."),
    ("No significant accuracy gap vs. long context ", "(66% vs. 74%, p = 0.34), at 1/51st the cost (€0.63 vs. €32.17 per 1,000)."),
    ("Not significant either: ", "reranking vs plain dense (33 vs 27 correct, p = 0.146), gold pages vs search (38 vs 33, p = 0.125)."),
]
for i, (h, b) in enumerate(heads):
    card(s12, 8.65, 2.15 + i * 1.5, 3.8, 1.35)
    text(s12, 8.85, 2.27 + i * 1.5, 3.4, 1.15, [[(h, {"bold": True, "color": NAVY}), (b, {})]], size=12.5)
text(s12, 8.65, 6.65, 3.8, 0.3, "CB: 48 % factually wrong; 98 % counts uncited answers.", size=10.5, color=MUTED)
footer(s12, "Sources: eval/results.csv · eval/final50_grading/summary_final50.csv, mcnemar_final50.csv (own runs, exact McNemar, 8 tests, no correction)")
notes(s12, "TALES (1:30)\n\nNine runs, same 50 questions. Correct is the share labelled correct; hallucination is "
          "wrong or unsupported. Closed-book hallucinates on almost every answer because it cites nothing, 48 % "
          "are also factually wrong. The one significant effect is grounding. Long context is 8 points ahead, "
          "not significant: only 10 questions differ (3 vs 7). Not significant does not mean equal. Eight tests, "
          "no correction; with Bonferroni the two closed-book results still hold.")

# 13 Business case (new) — Angela
s13 = new_slide(BLUE)
kicker(s13, "The golden question: is it worth it?")
title(s13, "An answer costs €2.86 from staff, €0.032 with long context, €0.00063 with RAG")
stat(s13, 0.9, 2.25, 3.65, 2.1, "€2.86", "Program office", "~7 min per question × €24.55/h (public-sector pay table HTW uses, lowest relevant pay group)")
stat(s13, 4.84, 2.25, 3.65, 2.1, "€0.032", "Long context", "143,308 input tokens per answer, all 270 pages in AI prompt", big_color=GREY)
stat(s13, 8.78, 2.25, 3.65, 2.1, "€0.00063", "RAG", "2,362 input tokens per answer; 5 best passages, 51× cheaper than long context, thousands time cheaper than human", big_color=ACC)
card(s13, 0.9, 4.6, 11.55, 2.15)
text(s13, 1.12, 4.85, 11.11, 1.85, [
    [("Cost per answer isn’t the problem, ", {}), ("accuracy", {"bold": True, "color": NAVY}), (" is. At 66 % correct, the assistant cannot answer students alone.", {})],
    [("Our recommendation is ", {}), ("a conditional go: a staff-assisted pilot", {"bold": True, "color": NAVY}), (".", {})],
    "",
    [("Who pays: ", {"bold": True, "color": NAVY}), ("HTW, from the program office / faculty budget; value = staff time saved and faster, cited answers for students.", {})],
    [("Build and run: ", {"bold": True, "color": NAVY}), ("Main running cost isn't the AI, it's keeping the documents up to date (~1 working day a year). "
     "The pilot pays for itself from around 120 emails a year (two or three a week).", {})]],
     size=12.5, after=5)
footer(s13, "Sources: business/cost_inputs.csv: VKA TVöD pay table (A), Gemini API pricing (A), ECB rate (A) · business/run_costs_role_c_final50.csv, runs/e_final50_longcontext_flashlite31 (own runs)")
notes(s13, "ANGELA (1:30)\n\nPrices at the paid tier, €0.2238 / €1.3426 per million input / output tokens. "
          "The staff figure is a lower bound. Per answer, the assistant is thousands of times cheaper than staff, "
          "so the go / no-go rests on accuracy and oversight, not on tokens. "
          "NOTE: Angela's log says €0.0004 per RAG answer (practice, V1); the final V2 dense + rerank figure is "
          "€0.00063. Use one figure.")

# 14 AI Act (new) — Angela
s14 = new_slide(OFF)
kicker(s14, "EU AI Act: is it allowed?")
title(s14, "Transparency and human oversight by design.")
for i, (h, b) in enumerate([
    ("Risk tier", [[("Limited risk, not high-risk.", {"bold": True, "color": NAVY})], "",
                   "Education is a sensitive area in AI Act.",
                   "Assistant informs but decides nothing about students, so it falls outside Annex III point 3. The "
                   "Commission's AI Act Service Desk lists a near-identical admission chatbot as not high-risk."]),
    ("Transparency, Art. 50", ["A system that talks to people must tell them they are dealing with an AI. "
                               "The answer screen says so."]),
    ([[("HTW is provider ", {}), ("and", {"italic": True}), (" deployer", {})]],
     ["It builds the assistant and puts it into service under its own name. Google is the provider of the "
      "underlying LLM (its duties are separate under Art. 53)."]),
    ("Human oversight (although it’s not required)", ["Every claim cites document, § and page so a student can check; "
                         "refusals point to the program office; the office reviews drafts in the pilot.", "",
                         "A named person at the program office can check, correct and switch the assistant off "
                         "(Art. 14 applied voluntarily)."]),
]):
    boxed(s14, 0.9 + (i % 2) * 5.9, 2.25 + (i // 2) * 2.3, 5.65, 2.1, h, b, head_size=15, body_size=12.5)
footer(s14, "Sources: European Commission, AI Act Service Desk: Art. 2, 14, 50, Annex III (A) ; Gemini API Additional Terms, 23 Mar 2026 (A) · Role E memo, docs/role_E_ai_act_memo.md")
notes(s14, "ANGELA (1:15)\n\nOur reading of the AI Act, from the Commission's AI Act Service Desk; full memo in "
          "docs/role_E_ai_act_memo.md. Tiers checked top down: not prohibited, not high-risk (no admission, grading, "
          "level assessment or exam monitoring), so limited risk with the Art. 50(1) disclosure. It would become "
          "high-risk if it used a student's own data to tell them whether they may register, retake or be admitted. "
          "Art. 14 oversight is only required for high-risk systems; we follow it anyway because the main risk is a "
          "student acting on a wrong or outdated answer. GDPR: a pilot needs the paid API tier, since free-tier "
          "prompts may be used by Google. This is a course assessment, not legal advice.")

# 15 AI-use declaration (new) — Chang / all
s15 = new_slide(BLUE)
kicker(s15, "AI use declaration")
title(s15, "Where we used AI, and what it got wrong")
table(s15, 0.9, 2.15, [1.5, 1.75, 4.25, 4.05], [
    ["Member", "Tool", "What it produced", "AI error we caught"],
    ["Sujay (A)", "Claude Code", "Written the scripts ,code helped to give me the chunk size and it can fit with the project architecture",
     "The AI-generated section chunker treated bold paragraphs or numbered lists as new legal section headings."],
    ["Lakshya (B)", "Gemini", "Search pipeline, retrieval runs, Colab reranking script; all Recall@5 checked locally",
     "Colab script reranked the top 10, not the top 15 (default --top-k 10)"],
    ["Chang (C)", "Claude Code", "Answer step, runners, calibration and report scripts; prompts, specs and all decisions mine",
     "Reported mean confidence 0.72 / 0.88 by mixing in refusals; every answer actually said 100 %"],
    ["Tales (D)", "Claude Code", "Test scripts (build_questions, labels.py, agreement.py, build_results.py), first drafts of the labelling guide and decisions file",
     "Raw chunk IDs and § headings in the blind sheet, so long-context answers were recognisable (page-level IDs). Caught before grading"],
    ["Angela (E)", "Claude", "Long-context run commands, source search, memo drafts; labels by hand",
     "“1 in 3 answers not fully correct” counted correct refusals as failures; corrected to 3 of 21"],
], size=11.5, row_h=0.66, bold_first_col=True)
text(s15, 0.89, 6.25, 11.6, 0.6, [[("All team’s 90 labels were written without AI", {}),
     (". Generated code stays marked “to review line by line” in AI_USE_LOG.md until its owner has read it.", {})]],
     size=12.5)
footer(s15, "Sources: AI_USE_LOG.md · logs/<name>.md")
notes(s15, "CHANG (1:15), each member may add one sentence on their own row.\n\nThe course requires this slide. "
          "We used coding agents for most code; the specs, decisions and all 450 labels are ours. "
          "Sujay: please add your row to AI_USE_LOG.md so this slide matches the log.")

# 16 Decisions, repo, Q&A (new) — all
s16 = new_slide(OFF)
kicker(s16, "Decisions, repository, questions")
title(s16, "Five decisions behind the numbers")
table(s16, 0.9, 2.15, [3.9, 5.55, 2.1], [
    ["Decision", "Why", "Lecture"],
    ["50 frozen questions; tuning only on practice and dev", "A score on seen questions measures memory, not quality", "L05 s20"],
    ["Gold mode and retrieval mode", "Separates search misses from answer-step errors", "L05 s29"],
    ["Retriever chosen on dev questions", "The first choice had been made on test-set Recall@5", "L05 s20, s24"],
    ["No confidence number shown to students", "Uncalibrated: 100 % on every answer, including wrong ones", "L05 s28, L06 s15"],
    ["Blind labels, one hallucination definition", "Graders can't favour a variant; tables stay comparable", "L05 s24, s29"],
], size=12, row_h=0.5, bold_first_col=True)
card(s16, 0.9, 5.4, 11.55, 1.3, fill=NAVY)
text(s16, 1.15, 5.55, 8.0, 1.0, [
    [("Repository: ", {"bold": True, "color": "FFFFFF"}), ("github.com/JohnsonIsHere/htw-mpmd2025-emerging-ai", {"font": MONO, "color": "FFFFFF", "size": 13})],
    [("Results eval/results.csv · sources SOURCES.md (graded A/B/C) · AI_USE_LOG.md", {"color": "C9D3E6", "size": 12.5})]],
     size=14)
text(s16, 9.4, 5.6, 2.85, 0.9, "Questions?", font=HEAD, size=32, bold=True, color="FFFFFF", align=PP_ALIGN.RIGHT,
     anchor=MSO_ANCHOR.MIDDLE)
footer(s16, "Sources: docs/role_C_decisions.md, docs/role_D_decisions.md · lecture slides 05 and 06 (course material, A)")
notes(s16, "ALL (1:15)\n\nOne decision per row, each tied to a lecture slide. The repository has every run, label "
           "and script behind these numbers.")

# Backup divider (new)
sb = new_slide(NAVY)
text(sb, 0.89, 3.0, 11.9, 0.3, "BACKUP", size=14, bold=True, color=LIGHT)
text(sb, 0.89, 3.4, 11.9, 0.9, "Kick-off slides kept for questions", font=HEAD, size=44, bold=True, color="F7F6F2")
notes(sb, "Not presented. For questions only.")

# backup: template 5 (gold vs retrieval), 6 (repo), 7 (Qwen smoke test) stay as they are
for o in (orig[4], orig[5], orig[6]):
    k = next(sh for sh in o.shapes if sh.has_text_frame and sh.text_frame.text.isupper())
    set_shape_text(k, "BACKUP · " + k.text_frame.text)
footer(orig[6], "Superseded by the final runs (slide 12): local Qwen2.5 3B, 13 practice questions, first-pass labels.")

def normalize(slide, kname, tname):
    k, t = shape(slide, kname), shape(slide, tname)
    k.top = Inches(0.62)
    t.top, t.height = Inches(0.95), Inches(1.05)
    for p in t.text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(34)


normalize(s2, "Google Shape;24;p4", "Google Shape;25;p4")
normalize(s7, "Google Shape;50;p6", "Google Shape;51;p6")
for o in (s4, orig[4], orig[5], orig[6]):
    tx = [sh for sh in o.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
    normalize(o, tx[0].name, tx[1].name)

# ---------- order: drop template 8 and 9, then reorder ----------
sldIdLst = prs.slides._sldIdLst
ids = list(sldIdLst)
for idx in (8, 7):  # template slides 9 and 8 (placeholders)
    el = ids[idx]
    prs.part.drop_rel(el.get(qn("r:id")))
    sldIdLst.remove(el)
by_slide = {}
for el in sldIdLst:
    by_slide[prs.part.related_part(el.get(qn("r:id")))] = el
order = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15, s16, sb, orig[4], orig[5], orig[6]]
els = [by_slide[s.part] for s in order]
for el in list(sldIdLst):
    sldIdLst.remove(el)
for el in els:
    sldIdLst.append(el)
prs.save(OUT)
print("saved", OUT, len(els), "slides")
