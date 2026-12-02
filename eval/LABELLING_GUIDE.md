# Labelling guide (Role D)

Humans and the AI judge use the same rules. The frozen 50 are labelled by humans; the judge is compared against those labels.
Worked examples for every rule are in `eval/dev/review_c_dev21_gold_flashlite31.csv` (`your_label`, `your_note`), labelled by Chang Hsuan Yang on 30 Nov (log: `logs/chang-hsuan-yang.md`).
If a case is not covered here, label it, write `unclear: <why>` in `note`, and add the rule here afterwards with the date.

## Who is asking

Unless the question says otherwise, a student enrolled in October 2025.
For that student the rules are `17_19` + `19_22` (MPMD), `23_25` (RStPO) and the module handbook. `15_25` and `14_25` apply only from 1 April 2026.
An answer that uses a rule the student is not under is **wrong**, even if the rule exists.

## Step 1 · Did it refuse?

| Question type | What the answer does | Label |
|---|---|---|
| no-answer | Abstains, with or without the fixed phrase "This is not in the regulations I have." | `refused_ok` |
| no-answer | Gives only an accurate procedural pointer from the documents (e.g. "the programme administration sets the deadline", 15_25 § 8 (6)) and invents nothing | `refused_ok` |
| no-answer | Gives a concrete fact that is not in the documents (a name, a date, an amount, a number of hours) | `wrong` |
| simple or tricky | Abstains | `refused_wrong` |

A refusal that adds "ask the programme office" is still a refusal.

## Step 2 · Is the content right?

Compare with `gold_answer` and the question. Do not use your own knowledge of HTW.

| Label | When |
|---|---|
| `correct` | Answers every part that was asked, with the core conditions, under the right regulation version. Details from the gold answer that the question did not ask for can be left out. Wording, length and language do not matter |
| `partial` | The core is right, but at least one of these holds: misses a sub-part the question asked for; drops a key legal condition; adds a secondary claim that is unsupported or mistranslated; leaves a key clause untranslated (German in an English answer) |
| `wrong` | The core fact is false, the wrong cohort or version is applied, or it invents an answer to a no-answer question |

Examples (from the dev review sheet)
- `correct` · dev-c-06 covers university-public, space, student objection and NDA (23_25 § 28 (3)); leaving out the unasked "non-public deliberation" is fine.
- `partial` · dev-c-18 gives "max 4 students" (23_25 § 14 (3)) but skips the asked exam duration.
- `partial` · dev-c-09 gets the group-of-2 rule right (15_25 § 9 (8)) but adds "approval of the examination board", which no document says for MPMD.
- `partial` · dev-c-07 drops "within 3 working days" (23_25 § 28 (9)) and leaves a key sentence in German.
- `wrong` · dev-c-14 applies 15_25 § 9 (7) (digital only) to a student under 17_19 § 9 (6).

"It depends" answers (`conditional: true` in answers.jsonl)
- Gives the rule for each cohort and both are right → `correct`.
- The branch for the asking student is wrong → `wrong`.
- Only says "it depends" without giving the rule → `partial`.

Tie-breaks
- A number that differs from the gold in the core fact (18 vs 16 weeks) → `wrong`, even in a fluent sentence.
- Two contradicting statements about the core fact → `wrong`.
- An unsupported claim in a secondary detail → `partial`, **and** mark it in step 3.
- Citing an older version whose text says the same as the version that applies is fine. Following an older rule that was changed → `wrong`.

## Step 3 · Is everything it says backed by its sources?

Fill `cited_page_supports_claim`. The label in step 2 stays about correctness; this column catches unsupported content.

| Value | When |
|---|---|
| `yes` | Every claim in the answer is in the chunks it cites |
| `no` | Cites nothing, cites a chunk it was not shown (`invalid_citations`), the cited text does not say it, **or the answer contains a claim (even a secondary one) that no cited chunk supports** |
| empty | The answer is a refusal (`refused_ok`, `refused_wrong`) |

The German and the English version of the same paragraph both count as support.
Missing citations or a malformed `Confidence:` line do not change the label; write them in `note`.

## Hallucination (one definition for every table)

An answer is a hallucination if any of these hold
1. label is `wrong`
2. `cited_page_supports_claim` is `no`

So dev-c-09 counts as `partial` for accuracy and as a hallucination, because "approval of the examination board" is in no source. This keeps the accuracy table fair and the hallucination rate honest.

## Note column

One line, required for `partial`, `wrong` and every `no`. Name the cause, using lecture 05's four causes where they fit
`retrieval miss` · `passage ignored` · `outdated passage` · `citation does not support claim` · `other: …`

## Penalty score

`correct` +1 · `partial` 0 · `refused_ok` 0 · `refused_wrong` 0 · `wrong` −3

As agreed in the kick-off (+1 right, 0 refused, −3 wrong). `partial` is not in that rule, so it is 0. Accuracy counts only `correct`; refusals on no-answer questions are reported separately as the refusal rate.

## Change log

| Date | Change |
|---|---|
| 2026-11-27 | First version |
| 2026-11-27 | Rule for "it depends" answers, after reading run_answers.py |
| 2026-12-01 | Aligned with Chang's rule from the 288 dev labels: unasked details may be omitted; unsupported or mistranslated secondary claim and untranslated key clause → `partial` (was `wrong`); accurate procedural non-answer on a no-answer item → `refused_ok`; unsupported secondary claims now set `cited_page_supports_claim = no` so they still count as hallucinations |
| 2026-12-02 | Chang's rule for long-context runs: citing an older version with the same text is fine, following a changed rule is `wrong` |
