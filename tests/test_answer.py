"""Unit tests for the answer step. Run: python3 -m unittest discover tests"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from answer.llm import LLMConfig  # noqa: E402
from answer.parse import (  # noqa: E402
    detect_abstention, extract_citations, render_for_student, split_confidence)
from answer.pipeline import answer_question  # noqa: E402
from answer.prompts import ABSTAIN, build_messages, system_prompt  # noqa: E402

P1 = {"chunk_id": "23_25_p020", "doc": "23_25", "page": 20, "text": "§ 16 (9) Nachteilsausgleich ..."}
P2 = {"chunk_id": "15_25_p007", "doc": "15_25", "page": 7, "text": "§ 7 Ablauf des Studiums ..."}
IDS = {P1["chunk_id"], P2["chunk_id"]}


class TestCitations(unittest.TestCase):
    def test_single_and_grouped(self):
        valid, invalid = extract_citations("A [23_25_p020]. B [15_25_p007, 23_25_p020].", IDS)
        self.assertEqual(valid, ["23_25_p020", "15_25_p007"])
        self.assertEqual(invalid, [])

    def test_unseen_passage_is_flagged(self):
        valid, invalid = extract_citations("A [23_25_p099].", IDS)
        self.assertEqual(valid, [])
        self.assertEqual(invalid, ["23_25_p099"])

    def test_paragraph_chunk_ids_flagged_when_unseen(self):
        valid, invalid = extract_citations("A [23_25_p022_03].", IDS)
        self.assertEqual((valid, invalid), ([], ["23_25_p022_03"]))

    def test_non_id_brackets_ignored(self):
        self.assertEqual(extract_citations("Note [sic] and [1].", IDS), ([], []))


class TestAbstention(unittest.TestCase):
    def test_fixed_phrase_de(self):
        self.assertEqual(detect_abstention(ABSTAIN["de"], []), (True, "phrase"))

    def test_soft_refusal_without_citation(self):
        self.assertEqual(detect_abstention("The page count is not specified.", []), (True, "soft"))

    def test_soft_wording_with_citation_is_an_answer(self):
        self.assertEqual(detect_abstention("No page count is specified [23_25_p020].", ["23_25_p020"]),
                         (False, "none"))


class TestConfidence(unittest.TestCase):
    def test_last_line_removed(self):
        self.assertEqual(split_confidence("Ja [x_p001].\nConfidence: 85%"), ("Ja [x_p001].", 0.85))

    def test_bold_and_german_label(self):
        self.assertEqual(split_confidence("Nein.\n**Konfidenz:** 60 %")[1], 0.6)

    def test_inline_at_end_of_sentence(self):
        # seen with qwen2.5:3b in the first dev run
        self.assertEqual(split_confidence("You need half the points [23_25_p021]. Confidence: 100%"),
                         ("You need half the points [23_25_p021].", 1.0))

    def test_missing(self):
        self.assertEqual(split_confidence("Ja."), ("Ja.", None))


class TestPrompts(unittest.TestCase):
    def test_v1t_states_target_and_penalty(self):
        sp = system_prompt("V1T", "en", t=0.75)
        self.assertIn("at least 75% confident", sp)
        self.assertIn("loses 3 points", sp)

    def test_v1d_adds_quoted_condition_rule_on_top_of_refusal(self):
        sp = system_prompt("V1D", "en")
        self.assertIn(ABSTAIN["en"], sp)  # the refusal rule stays
        self.assertIn("quote of the passage's own words", sp)
        self.assertIn("explain in English", sp)
        self.assertIn("explain in German", system_prompt("V1D", "de"))
        self.assertIn("Never say \"it depends\" on your own judgement", sp)
        self.assertNotIn("passage's own words", system_prompt("V1", "en"))

    def test_v1t_defines_confidence_after_refusal(self):
        sp = system_prompt("V1T", "en", t=0.75)
        self.assertIn("never about refusing", sp)
        self.assertIn("below 75%", sp)

    def test_v2_forbids_guessing_other_versions(self):
        sp = system_prompt("V2", "en")
        self.assertIn("Never guess what another version", sp)
        self.assertNotIn("then one sentence on the older rule", sp)

    def test_closed_book_has_no_passages(self):
        user = build_messages("Q?", [P1], "CB", "en")[1]["content"]
        self.assertNotIn("Passages", user)

    def test_v0_has_no_refusal_rule(self):
        self.assertNotIn(ABSTAIN["en"], system_prompt("V0", "en"))

    def test_v1_uses_question_language(self):
        self.assertIn(ABSTAIN["de"], system_prompt("V1", "de"))

    def test_scope_line_only_in_v2(self):
        v1 = build_messages("Q?", [P2], "V1", "en")[1]["content"]
        v2 = build_messages("Q?", [P2], "V2", "en")[1]["content"]
        self.assertNotIn("Applies to:", v1)
        self.assertIn("Applies to: applies to MPMD students enrolled from 1 April 2026", v2)


class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.cfg = LLMConfig(provider="mock", model="mock", cache_dir=tempfile.mkdtemp())
        self.q = {"qid": "t-01", "question": "Frage?", "lang": "de"}

    def test_record_has_team_schema(self):
        rec = answer_question(self.q, [P1, P2], "V1", self.cfg)
        for key in ["qid", "answer", "cited_chunk_ids", "abstained", "tokens_in", "tokens_out", "cost_eur"]:
            self.assertIn(key, rec)
        self.assertEqual(rec["cited_chunk_ids"], ["23_25_p020"])
        self.assertFalse(rec["abstained"])

    def test_closed_book_sends_no_passages(self):
        rec = answer_question(self.q, [P1, P2], "CB", self.cfg)
        self.assertEqual(rec["passage_ids"], [])
        self.assertEqual(rec["cited_chunk_ids"], [])

    def test_v1t_confidence_parsed_and_hidden_from_student(self):
        rec = answer_question(self.q, [P1], "V1T", self.cfg, t=0.75)
        self.assertEqual(rec["confidence"], 0.8)
        self.assertNotIn("Confidence", rec["answer_for_student"])
        self.assertEqual(rec["t"], 0.75)

    def test_render_for_student(self):
        shown = render_for_student("Ja [23_25_p020].", [P1])
        self.assertEqual(shown, "Ja [RStPO Ba/Ma 2024/2025 (AMBl. 23/25), PDF p. 20].")


class TestRetries(unittest.TestCase):
    """Free tiers time out or drop connections: the wrapper waits and tries again."""

    def _cfg(self):
        return LLMConfig(provider="ollama", model="m", cache_dir=tempfile.mkdtemp(), max_retries=3)

    def test_timeout_then_success(self):
        import io, json
        from unittest import mock
        from answer import llm
        reply = io.BytesIO(json.dumps({"choices": [{"message": {"content": "ok"}}],
                                       "usage": {"prompt_tokens": 3, "completion_tokens": 1}}).encode())
        with mock.patch.object(llm.urllib.request, "urlopen", side_effect=[TimeoutError(), reply]), \
                mock.patch.object(llm.time, "sleep"):
            self.assertEqual(llm._http_chat([{"role": "user", "content": "hi"}], self._cfg()), ("ok", 3, 1, 0))

    def test_reasoning_tokens_count_as_output(self):
        """gemini-3.8-flash: 8 in, 1 visible out, total 83 -> 74 hidden thinking tokens are billed."""
        import io, json
        from unittest import mock
        from answer import llm
        reply = io.BytesIO(json.dumps({"choices": [{"message": {"content": "ok"}}],
                                       "usage": {"prompt_tokens": 8, "completion_tokens": 1,
                                                 "total_tokens": 83}}).encode())
        with mock.patch.object(llm.urllib.request, "urlopen", return_value=reply):
            self.assertEqual(llm._http_chat([{"role": "user", "content": "hi"}], self._cfg()), ("ok", 8, 75, 74))

    def test_gives_up_with_clear_error(self):
        from unittest import mock
        from answer import llm
        with mock.patch.object(llm.urllib.request, "urlopen", side_effect=TimeoutError()), \
                mock.patch.object(llm.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "no reply after 3 tries"):
                llm._http_chat([{"role": "user", "content": "hi"}], self._cfg())


if __name__ == "__main__":
    unittest.main()
