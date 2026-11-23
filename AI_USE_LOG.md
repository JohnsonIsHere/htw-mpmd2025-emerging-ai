# AI-use log

Required by the course: which tools, for which parts, the prompts or specs that mattered, what was generated as-is and what was rewritten by hand. One entry per piece of work, newest first.

| Date | Who | Tool / model | What it produced | Generated as-is / rewritten | Reviewed by |
|---|---|---|---|---|---|
| 2026-11-23 | Chang Hsuan Yang (C) | Claude Code (Claude Opus 5.5) | `src/answer/` (LLM wrapper, prompt variants CB/V0/V1/V1T/V2, citation + refusal + confidence parsing, pipeline), `scripts/run_answers.py`, `scripts/make_page_chunks.py`, `tests/test_answer.py`, `eval/drafts/gold_pages_chang_hsuan_yang.json` | Generated; spec, variant design and review by Chang Hsuan Yang. AI errors caught: CSV appended with wrong line endings; run configs saved absolute home-folder paths; V1T prompt contradicted itself on refusals; confidence parser missed `**Konfidenz:** 60 %` | Chang Hsuan Yang (to review line by line before 30 Nov) |
| 2026-11-23 | Chang Hsuan Yang (C) | Claude Code (Claude Opus 5.5) | 10 German test questions with gold answers and pages (`eval/drafts/chang_hsuan_yang_questions_de.csv`), English translations; repo scaffolding and `CLAUDE.md` | Generated from the PDFs; pages verified by Chang Hsuan Yang | Chang Hsuan Yang |
