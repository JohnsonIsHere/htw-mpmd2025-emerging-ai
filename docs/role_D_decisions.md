# Role D (Testing) · why each method

Owner: Tales Thury Vieira Hauache. One entry per decision: what we did, why, what we did not do, and where it comes from in the lectures.
Slide numbers refer to the course decks: L04 = Emerging Tasks of AI, L05 = Frontier Models and Reliability (slide number in the PDF, page number of the full deck in brackets).

## 1 · The test set

### 1.1 Our own 50 questions instead of a public benchmark
- **What.** 50 questions written by the team from the 8 regulation documents.
- **Why.** No public benchmark covers HTW exam rules, and a public score says little about one specific job. Public sets also end up in training data, so a model may recite instead of answer.
- **Not done.** Reusing a legal QA benchmark: different documents, different law, possible contamination.
- **Lecture.** L05 slide 21 (p. 184), saturation and contamination, "a public score [...] does not show it can do your job". L05 slide 24 (p. 187), "Build your own eval: start with 50 items".

### 1.2 50 frozen + 15 practice questions
- **What.** `eval/questions.jsonl` (50, `frozen: true`) is only run at the end. `eval/practice.jsonl` (15) and the 21 dev questions are used for tuning.
- **Why.** If B and C tune prompts and search on the test questions, the final score measures memory of the test, not quality. The practice set was written on topics the 50 do not cover, so tuning cannot leak the answer to a test item.
- **Not done.** The 40/10 split from the lecture. We kept all 50 held out because every comparison needs as many items as possible, and used separate practice questions for development.
- **Lecture.** L05 slide 20 (p. 183), "held-out set: items kept aside, never seen while tuning". L05 slide 24, step 3.

### 1.3 Three question types: 30 simple, 10 tricky, 10 no-answer
- **What.** Simple = answer in one place. Tricky = needs two documents or the right version. No-answer = not in the documents, the system must refuse.
- **Why.** Without no-answer items a system that always guesses looks best, because a guess can score and "I don't know" cannot. The tricky items target the known reasons grounded systems still fail.
- **Not done.** Only answerable questions; that would reward guessing.
- **Lecture.** L05 slide 27 (p. 190), grading that rewards guessing. L05 slide 29 (p. 192), the four failure causes (retrieval miss, passage ignored, outdated passage, citation does not support the claim) and "log how often the system says 'not in my sources', and how often it should have".

### 1.4 No-answer questions are near misses
- **What.** Each no-answer question touches a topic that is in the documents, but not the asked fact (fee exists, amount not stated; chair of the board described, name not given).
- **Why.** An obviously off-topic question is easy to refuse. A near miss tests whether the model guesses a plausible number.
- **Lecture.** L05 slide 27, one-off facts cannot be told apart from plausible fakes.

### 1.5 One default student
- **What.** Unless the question says otherwise, the asker enrolled in October 2025 (17_19 + 19_22 + 23_25).
- **Why.** Several rules differ by cohort. Without a fixed asker, many gold answers would have two correct versions and could not be scored.
- **Lecture.** L05 slide 24, step 2, "If you cannot say what 'correct' is, you cannot score the item".

### 1.6 Gold answers point to PDF pages, checked by a script
- **What.** `gold_pages` lists [document, PDF page]. `scripts/build_questions.py` finds each page from a text anchor and stops if the anchor is not on exactly one page.
- **Why.** Pages do not change when Role A changes the chunking, so the gold stays valid. Checking them by script found real errors: the "2022 amendment" file was only the index of 2022, the English RStPO pages had been written as German pages, and one gold answer used the wrong cohort.
- **Not done.** Chunk ids as gold (break on every re-chunking); gold typed by hand without a check.
- **Lecture.** L05 slide 21: about 6.5% of MMLU questions are wrong, which caps the best possible score. A wrong gold answer makes a correct system look wrong.

## 2 · Grading

### 2.1 Five labels and a separate "source supports it" column
- **What.** `correct`, `partial`, `wrong`, `refused_ok`, `refused_wrong`, plus `cited_page_supports_claim` (yes/no). Rules in `eval/LABELLING_GUIDE.md`, aligned with Chang's 288 dev labels.
- **Why.** Correctness and grounding are different failures. An answer can be right but cite a page that does not say it; a student cannot check it. Two columns let us report both.
- **Lecture.** L05 slide 29 counts "a citation that does not support the claim" as a hallucination.

### 2.2 One definition of hallucination
- **What.** Hallucination = label `wrong` or `cited_page_supports_claim = no`.
- **Why.** A `partial` answer with an invented secondary claim (dev-c-09) stays fair in the accuracy table and still counts as a hallucination.
- **Lecture.** L05 slide 26 (p. 189), "a fluent, confident statement [...] that is simply false"; slide 29, the citation rule.

### 2.3 Penalty score: +1 correct, 0 refused, −3 wrong
- **What.** Besides accuracy, each run gets a penalty score.
- **Why.** With a confidence target t = 0.75 a wrong answer should cost t/(1−t) = 3 points. Then guessing below 75% confidence loses points, and a system that refuses when unsure is not punished for it.
- **Lecture.** L05 slide 27, "let a wrong answer cost t/(1−t) points". L05 slide 30 (p. 193), proper scoring rules.

### 2.4 Blind labelling
- **What.** `scripts/labels.py` hides the variant and model name in the label sheet.
- **Why.** If I know an answer comes from "the good version", I may grade it softer. Hiding the name removes that.
- **Lecture.** L05 slide 22 (p. 185): Chatbot Arena shows two anonymous answers for the same reason.

### 2.5 Labelling sheet with a built-in check
- **What.** `labels.py sheet` puts question, gold answer, answer and the cited text side by side; `labels.py collect` refuses to write labels that break the guide (missing note, `refused_ok` on an answerable item).
- **Why.** Fewer typing errors in 200+ labels, and every label follows the same written rule.

## 3 · The AI judge (my own experiment)

### 3.1 Question
Can an AI judge label our answers as well as a person? If yes, the team can grade every variant; if not, we show where it fails.
- **Lecture.** L05 slide 23 (p. 186), LLM as a judge: cheap and fast, but biased.

### 3.2 How the judge is set up
- **Reference answer and rubric** in the prompt, not "is this good?". Mitigation from slide 23.
- **Never the model under test.** The judge is from another model family than the one that wrote the answers. Slide 23, self-enhancement bias.
- **Two variants:** with reference answer vs without. Shows how much the reference answer helps.
- **Lecture.** L05 slide 23, the mitigations column.

### 3.3 Tune on dev, test on the frozen 50
- **What.** The judge prompt is tuned on Chang's 288 human-labelled dev answers and tested once on the frozen 50 against my human labels.
- **Why.** The same held-out rule as for the system (1.2). A judge tuned and tested on the same answers would look better than it is.
- **Lecture.** L05 slide 23, "calibrate the judge on a human-graded sample"; slide 24, step 6.

### 3.4 Human-human agreement as the ceiling
- **What.** A second person labels the same sample blind; agreement between the two humans is the best a judge can be expected to reach.
- **Why.** Zheng et al. compare the judge with the rate at which humans agree with each other (about 80%), not with 100%.
- **Lecture.** L05 slide 23.

### 3.5 What I check for bias
- **Verbosity:** does the judge give longer answers better labels than the humans do?
- **Limited reasoning:** does it pass an outdated rule or a wrong number written in a fluent sentence (q01, q08, q22 are built for this)?
- **Lecture.** L05 slide 23, the biases column.

### 3.6 Agreement measure: Cohen's kappa next to percent agreement
- **Why.** With 10 no-answer items, a judge that labels every refusal `refused_ok` already agrees often by chance. Kappa corrects for chance agreement.

## 4 · Reporting the numbers

### 4.1 95% range on every rate
- **Why.** 50 questions give approximate results: 50% measured means roughly 37% to 63%. We only say "A beats B" when the evidence supports it.
- **Lecture.** Team plan, "50 questions give approximate results"; L05 slide 20, the eval gives a number you can compare.

### 4.2 McNemar's test for "A vs B"
- **What.** Compare two variants on the questions where exactly one of them is right.
- **Why.** Both variants answer the same 50 questions, so the results are paired. A test for two independent groups would ignore that and need a larger difference.

### 4.3 Brier score for V1T (with Role C)
- **Why.** It checks whether a stated 80% confidence is right 80% of the time, and it is a proper scoring rule.
- **Lecture.** L05 slide 28 (p. 191), calibration and the Brier score; slide 30.

### 4.4 Cost and latency next to accuracy
- **Why.** A version that is 2 points better but costs ten times more may not be the one to deploy.
- **Lecture.** L05 slide 24, step 4, "Track three numbers together: pass rate, cost per run, and latency". L05 slide 11, what thinking costs.

### 4.5 Optional: pass^k
- **What.** Run the best variant 3 times per question and count it right only if all 3 are right.
- **Why.** A student asks once and must get the right rule every time.
- **Caveat.** `run_answers.py` uses temperature 0 and a cache, so repeats must disable the cache.
- **Lecture.** L05 slide 25 (p. 188), pass@k versus pass^k.

## 5 · Where RAG itself comes from
- **Lecture.** L04 slide 50 (p. 155) and 51 (p. 156), RAG and RAG 2.0; L05 slide 29, grounding halves hallucination but does not remove it, with the legal-tool figures (17% and 33%) that our project compares against.
