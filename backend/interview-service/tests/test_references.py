"""Reference-grounding tests. Run with the service venv: venv\Scripts\python.exe -m unittest tests.test_references -v"""
import json
import os
import unittest
from unittest import mock

os.environ.setdefault("GEMINI_API_KEY", "x")

from src.agents import references as refs
from src.agents import interview_agent as ia


class FakeModel:
    def __init__(self, payload):
        self.payload = payload

    def generate_content(self, prompt):
        class R:
            pass
        r = R()
        r.text = json.dumps(self.payload)
        return r


def base_state(level="mid", skills=("Python",)):
    return {"job_title": "Software Developer", "job_description": "d", "job_requirements": "r",
            "job_skills": list(skills), "job_responsibilities": [], "candidate_level": level,
            "candidate_profile": "", "previous_questions": [], "seeker_answers": []}


class ReferenceTests(unittest.TestCase):
    def test_occupation_matched_with_onet_code(self):
        occ = refs.match_occupation("Senior Backend Developer")
        self.assertIsNotNone(occ)
        self.assertRegex(occ["code"], r"^\d\d-\d{4}\.\d\d$")

    def test_unrelated_title_gets_no_occupation(self):
        self.assertIsNone(refs.match_occupation("Zorblax Wrangler"))

    def test_unverified_source_is_marked(self):
        self.assertEqual(refs.verify_source("ONET:fake:1", {"ONET:real:1"}), "UNVERIFIED")
        self.assertEqual(refs.verify_source("ONET:real:1", {"ONET:real:1"}), "ONET:real:1")

    def test_questions_carry_competency_and_verified_source(self):
        r = refs.build_references("Software Developer", ["Python"])
        first_id = next(iter(r["refs"]))
        texts = ["Explain how Python manages memory for long running services.",
                 "Why would you choose a relational database over a document store?",
                 "A deployment fails only in production. What would you check first?",
                 "A requirement changes the day before release. What would you do?",
                 "Describe a time you disagreed with a colleague about an approach.",
                 "Tell me about a deadline you nearly missed.",
                 "Why does this role interest you and where do you want to grow?"]
        payload = {"questions": [
            {"question": texts[i], "type": "technical",
             "source": first_id if i == 0 else "ONET:made:up"} for i in range(7)]}
        with mock.patch.object(ia, "get_model", return_value=FakeModel(payload)):
            out = ia.question_generator_node(base_state())
        meta = out["question_meta"]
        self.assertEqual(len(out["questions"]), 7)
        self.assertEqual(meta[0]["source"], first_id)
        self.assertEqual(meta[1]["source"], "UNVERIFIED")          # invented id is not trusted
        self.assertEqual(meta[4]["source"], refs.FRAMEWORK_CORE)   # fixed core question
        self.assertEqual(meta[0]["competency"], "technical_knowledge")

    def test_fallback_questions_are_marked_not_referenced(self):
        with mock.patch.object(ia, "get_model", side_effect=RuntimeError("no model")):
            out = ia.question_generator_node(base_state("junior", ()))
        self.assertIn("FALLBACK:generic-bank", [m["source"] for m in out["question_meta"]])


if __name__ == "__main__":
    unittest.main()
