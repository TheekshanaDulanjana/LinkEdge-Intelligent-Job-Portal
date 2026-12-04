"""Rubric tests. Run: python -m unittest tests.test_rubric -v   (no Gemini key needed)"""
import json
import unittest
from unittest import mock

from src.agents import rubric
from src.agents import interview_agent as ia


class FakeResp:
    def __init__(self, text): self.text = text


class FakeModel:
    def __init__(self, text): self._t = text
    def generate_content(self, prompt): return FakeResp(self._t)


class RubricTests(unittest.TestCase):
    def test_core_questions_same_for_every_candidate(self):
        a = rubric.core_questions("Backend Developer", "mid", 0)
        b = rubric.core_questions("Backend Developer", "mid", 0)
        self.assertEqual(a, b)
        self.assertEqual(len(a), 2)

    def test_core_questions_rotate_between_attempts(self):
        self.assertNotEqual(rubric.core_questions("QA Engineer", "junior", 0),
                            rubric.core_questions("QA Engineer", "junior", 1))

    def test_every_competency_has_five_anchors(self):
        for comp in set(rubric.BLUEPRINT.values()):
            self.assertEqual(sorted(rubric.ANCHORS[comp]), [1, 2, 3, 4, 5])

    def test_score_is_derived_from_rating(self):
        self.assertEqual(rubric.score_from_rating(4, 10.0), 82.0)
        self.assertEqual(rubric.score_from_rating("x", 55.0), 55.0)

    def test_evaluator_uses_rating_and_tags_feedback(self):
        qs = [f"Q{i}" for i in range(7)]
        ans = ["A"] * 6 + [""]
        evals = [{"score": 99, "rating": 4, "feedback": "ok", "model_answer": "m"} for _ in range(7)]
        fake = FakeModel(json.dumps({"evaluations": evals, "total_score": 0,
                                     "overall_feedback": "x", "improvement_tips": []}))
        state = {"questions": qs, "seeker_answers": ans, "job_title": "Dev", "job_requirements": "",
                 "job_skills": [], "candidate_level": "mid", "candidate_profile": ""}
        with mock.patch.object(ia, "get_model", return_value=fake):
            out = ia.evaluator_node(state)
        self.assertEqual(out["evaluations"][0]["score"], 82.0)       # from rating, not the model's 99
        self.assertIn("BARS 4/5", out["evaluations"][0]["feedback"])
        self.assertLessEqual(out["evaluations"][6]["score"], 10.0)   # no answer capped


if __name__ == "__main__":
    unittest.main()