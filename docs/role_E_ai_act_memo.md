# EU AI Act classification memo and human-oversight plan – MPMD Regulations Assistant (DRAGulator)

Role E (Angela Salapa) · EU AI Act checklist items 1 (classification) and 4 (human oversight) · 2 Dec 2026, numbers updated 6 Dec 2026

This memo is a course assessment, not legal advice. Before real use, HTW's legal office and data protection officer should confirm it.

---

## Part 1 · Classification (checklist item 1)

### Result

The MPMD Regulations Assistant is **not high-risk** under the EU AI Act. It is a limited-risk chatbot: its only legal duty is to tell users they are talking to an AI (Art. 50(1)). As a course project it is not yet placed on the market or put into service, so even that applies only if HTW puts it into service.

### What the system does

The assistant answers students' questions about MPMD exam and admission rules, in English or German. It searches 8 HTW regulation PDFs (270 pages), passes the top 5 passages to a language model (gemini-3.1-flash-lite via API), and returns an answer that cites document, § and PDF page. If the answer is not in the documents, it refuses with one fixed sentence: "This is not in the regulations I have."

What it does **not** do:

- decide on admission, enrolment or exam registration
- grade, evaluate or rank students
- assess what level of education someone can access
- monitor students during exams
- store or use personal data about the student (it needs only the question text)

The binding answer stays with the programme office and the examination board. The assistant points students to the rule; it does not apply the rule to them.

### Users and affected persons

| Who | Role | How they are affected |
| --- | --- | --- |
| MPMD students and applicants | Users: ask questions | Rely on the answer for exam, thesis and admission decisions; a wrong or outdated answer can make them miss a deadline or a retake |
| Programme office and examination board staff | Oversight: answer what the assistant refuses, correct errors | Fewer routine emails; still responsible for the binding answer |
| HTW Berlin | Would put the system into service | Liable for what the system says on its behalf |

The main risk to students is not a decision made about them but **wrong information they act on**. Our tests show it: with all 270 pages in the prompt, the model answered from the repealed 2018 admission rules and cited the 2024 ones (practice question dev-c-21).

### Our role and whether the Act applies yet

**Today the Act does not apply to us.** [Article 2(8)](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2) excludes research, testing and development of AI systems before they are placed on the market or put into service. Our project tests on fixed question sets, not on real students, so it is development. The exclusion does not cover testing in real-world conditions: a pilot with real MPMD students would end it.

We do not rely on the scientific-research exclusion (Art. 2(6)). That needs a system built for the *sole* purpose of research, and ours is meant to be used by HTW.

**If HTW put it into service:**

| Party | Role under the Act | Main duties |
| --- | --- | --- |
| HTW Berlin | **Provider** (builds it and puts it into service under its own name) **and deployer** (uses it) | Art. 50(1) disclosure; AI literacy of staff (Art. 4) |
| Google | Provider of the general-purpose model (gemini-3.1-flash-lite) | GPAI model duties (Art. 53), not ours |
| Our team | Developers of the prototype for HTW | None directly; we document so HTW can meet its duties |

### Risk tier and the articles that say so

We checked the four tiers from the top down; the first that fits is the tier.

| Tier | Test | Our system | Result |
| --- | --- | --- | --- |
| Prohibited | Art. 5, e.g. emotion recognition in education, manipulation, social scoring | None of these | No |
| High-risk | Art. 6(2) + [Annex III point 3](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3): (a) access or admission, (b) evaluating learning outcomes, (c) assessing the level of education, (d) monitoring exams | Gives general information; decides, evaluates, assesses and monitors nothing | No |
| Limited risk (transparency) | [Art. 50(1)](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50): AI system that interacts directly with people | A chatbot students talk to | **Yes** |
| Minimal risk | Everything else | – | – |

**Why not high-risk.** The Commission's AI Act Service Desk gives a near-identical case as *not* high-risk: a university chatbot answering questions on admission requirements and the application process. It makes no admission decisions and only gives general information, so it cannot materially influence the decision ([Service Desk, education](https://ai-act-service-desk.ec.europa.eu/en/education-and-vocational-training)). Ours is the same, for exam rules as well as admission. It also does no profiling, so even a borderline case could use the Art. 6(3) filter (narrow or preparatory task).

**What applies.** Art. 50(1): users must be told they are interacting with an AI, unless that is obvious. It applies from 2 August 2026; the 2026 Digital Omnibus did not move it ([White & Case](https://www.whitecase.com/insight/eu-agrees-digital-omnibus-deal-simplify-ai-rules)). Our answers are generated text, so Art. 50(2) (machine-readable marking of AI output) probably applies to HTW as provider too. Open question: its exact date for new systems after the Omnibus.

For context: had it been high-risk, Annex III duties would now start on 2 December 2027 after the Omnibus ([Orrick](https://www.orrick.com/ja-JP/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes)).

### What would make it high-risk

The classification holds only while the assistant gives general information. It would likely become high-risk under Annex III point 3 if it:

- took a student's own data (enrolment date, grades) and told them whether *they* may register, retake or be admitted: 3(a) or (c), and if that counts as profiling, the Art. 6(3) filter no longer helps
- pre-sorted applications or exam requests for the office: 3(a)
- suggested grades or checked submitted work: 3(b)

Any such change needs a new classification before it goes live.

### Data protection (GDPR), in short

Student questions can contain personal data, including health data ("I got sick during my thesis", Art. 9 GDPR). HTW would be controller, Google processor. Google's Gemini API terms (effective 23 March 2026) allow only paid services for users in the EEA; on the free tier submitted content is used to improve Google's products and may be read by human reviewers, and Google advises not to submit personal information. On the paid tier, prompts and responses are not used to improve products and are processed under Google's data processing addendum (Art. 28 GDPR). A pilot therefore needs the paid tier. Our prototype used the free tier only with team-written test questions that contain no real student data.

---

## Part 2 · Human-oversight plan (checklist item 4)

### Who oversees the assistant

One named person at the MPMD programme office oversees the assistant, with one backup. They can check every answer, correct it, and switch the assistant off. They already answer student emails on these rules, so they know when an answer is wrong.

| Role | Who | Why this person |
| --- | --- | --- |
| Oversight lead | *[name, MPMD programme office – to confirm]* | Answers the questions the assistant replaces; knows the rules and the cohorts |
| Backup | *[name – to confirm]* | Covers holidays and sick days, so the assistant is never unsupervised |
| Escalation | MPMD examination board | Gives the binding decision when a rule is unclear |

**Why voluntarily.** Article 14 (human oversight) is a duty for high-risk systems only. Our assistant is limited-risk, so this plan is good practice, as the course checklist asks. We follow Art. 14(4) because its five abilities fit our main risk: students acting on a wrong or outdated answer. In the proposed staff-assisted pilot, the office checks every draft before it reaches a student.

### What the oversight person can do (Art. 14(4))

| Art. 14(4) ability | How we provide it |
| --- | --- |
| (a) Understand what it can and cannot do; spot anomalies | A one-page briefing: accuracy on the 50 frozen test questions (66 % correct, 8 % hallucination for the final RAG system) and the known failure types: outdated rule versions, cited page not supporting the claim, wrong cohort, search misses |
| (b) Stay aware of automation bias | Briefing states the measured error rates; the weekly check samples answers at random, not only those students complain about. Students never see a confidence number (it said 100 % on every answer, including wrong ones) |
| (c) Read the output correctly | Every answer cites document, § and PDF page, so it can be checked in one click. Refusals use one fixed sentence, so they can be counted |
| (d) Decide not to use it, or override an answer | The person sends the student the correct answer and adds the case to a known-issues list. Topics that keep going wrong (e.g. questions that depend on the enrolment date) can be routed straight to the office |
| (e) Stop it | One switch: the API key is disabled and the page shows "Please email the programme office". That is the safe state: students fall back to today's process |

The system logs every answer with its question, cited pages, model and settings (`answers.jsonl` + `config.yaml`), so any answer can be reviewed afterwards.

### Routine

**Every week (about 30 minutes):**

- Check 10 random answers: does the cited page say what the answer claims, and is it the right rule version for the student's cohort?
- Count refusals and wrong answers found; note them in the known-issues list.
- During exam registration and thesis deadlines, check 20 instead of 10.

**Switch off at once if:**

- a new or amended regulation is published and not yet added to the documents
- a sampled answer cites a page that does not support it and the error could cost a student a deadline or attempt
- Google changes or retires the model behind the assistant

**When the rules change:** the new PDF is added and the old one marked as repealed, the 50 test questions are rerun, and the assistant goes back online only if accuracy is no worse than before.

---

## Sources

- [AI Act Article 2: Scope](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2), [Article 14: Human oversight](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-14), [Article 50: Transparency](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50), [Annex III](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3), [Education examples](https://ai-act-service-desk.ec.europa.eu/en/education-and-vocational-training) (AI Act Service Desk, European Commission, A)
- [EU agrees Digital Omnibus deal to simplify AI rules](https://www.whitecase.com/insight/eu-agrees-digital-omnibus-deal-simplify-ai-rules) (White & Case, May 2026, B)
- [EU AI Act Update: Digital Omnibus Finalizes 8 Compliance Changes](https://www.orrick.com/ja-JP/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes) (Orrick, July 2026, B)
- [Gemini API Additional Terms of Service](https://ai.google.dev/gemini-api/terms), effective 23 March 2026 (Google, A)
- Team results: `eval/results.csv`, `eval/final50_grading/labels_human_all450.csv`, `runs/e_final50_longcontext_flashlite31/`
- Drafted with Claude (claude.ai), reviewed by Angela Salapa; see `AI_USE_LOG.md`
