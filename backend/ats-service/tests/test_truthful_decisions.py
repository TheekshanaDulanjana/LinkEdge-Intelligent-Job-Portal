import sys, os, copy
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.matching.decision_audit import (
    validate_reason, derive_reasons, build_decision_record,
    verify_decision_record, REASON_RULES)
from src.matching.rejection_templates import generate_rejection_explanation

STRONG = {"matched_skills": ["Python", "SQL"], "missing_skills": [],
          "experience_gap": 1.0, "education_match": "meets"}
WEAK = {"matched_skills": ["SQL"], "missing_skills": ["Docker", "AWS"],
        "experience_gap": -2.0, "education_match": "below"}


def test_false_technical_reason_rejected():
    ok, code, _, _ = validate_reason("Missing required technical skills", STRONG)
    assert not ok and code == "TECH_SKILLS_GAP"


def test_false_experience_reason_rejected():
    assert not validate_reason("Insufficient experience", STRONG)[0]


def test_false_education_reason_rejected():
    assert not validate_reason("Qualifications do not match the role", STRONG)[0]


def test_true_reasons_accepted_with_evidence():
    for t in ("Missing required technical skills", "Insufficient experience",
              "Qualifications do not match the role"):
        ok, _, ev, _ = validate_reason(t, WEAK)
        assert ok and ev


def test_non_merit_reasons_never_valid_for_score_rejection():
    for t, (_, kind) in REASON_RULES.items():
        if kind == "non_merit":
            assert not validate_reason(t, WEAK)[0]
            assert not validate_reason(t, STRONG)[0]


def test_unknown_reason_rejected():
    assert not validate_reason("because I said so", WEAK)[0]


def test_strong_candidate_has_no_data_reasons():
    assert derive_reasons(STRONG) == []


def test_explanation_never_echoes_unsupported_reason():
    txt = generate_rejection_explanation("", WEAK, "Dev").lower()
    assert "docker" in txt
    txt2 = generate_rejection_explanation("", STRONG, "Dev").lower()
    assert "salary" not in txt2 and "another candidate" not in txt2


def test_explanation_uses_only_breakdown_facts():
    txt = generate_rejection_explanation("", WEAK, "Dev")
    assert "Docker" in txt and "2.0" in txt


def test_audit_record_tamper_evident():
    rec = build_decision_record(candidate_id="c1", job_id="j1", job_title="Dev",
                                overall_score=41.0, breakdown=WEAK,
                                weights={"technical": 0.4}, decision="rejected",
                                reason_title="Missing required technical skills",
                                reason_code="TECH_SKILLS_GAP", evidence={"x": 1})
    assert verify_decision_record(rec)
    bad = copy.deepcopy(rec)
    bad["reason_code"] = "SALARY"
    assert not verify_decision_record(bad)
    bad2 = copy.deepcopy(rec)
    bad2["overall_score"] = 99
    assert not verify_decision_record(bad2)


def test_audit_declares_excluded_attributes():
    rec = build_decision_record(candidate_id="c", job_id="j", job_title="t",
                                overall_score=1, breakdown=WEAK, weights={},
                                decision="rejected")
    for a in ("name", "gender", "age", "photo"):
        assert a in rec["inputs_excluded"]


def test_eligibility_matches_requirements_exactly():
    from src.matching.decision_audit import eligibility
    assert eligibility(STRONG)["outcome"] == "ELIGIBLE"
    e = eligibility(WEAK)
    assert e["outcome"] == "NOT_ELIGIBLE"
    assert set(e["failed_criteria"]) == {"required_skills", "required_experience", "required_education"}
    assert e["human_confirmation_required"]


def test_eligibility_and_reasons_never_disagree():
    import itertools
    from src.matching.decision_audit import eligibility
    for miss, gap, edu in itertools.product([[], ["X"]], [0.0, -1.0, 2.0],
                                            ["meets", "below", "below_one_level", "not_required"]):
        b = {"matched_skills": ["A"], "missing_skills": miss,
             "experience_gap": gap, "education_match": edu}
        elig = eligibility(b)
        reasons = derive_reasons(b)
        assert (elig["outcome"] == "ELIGIBLE") == (reasons == [])
        assert len(elig["failed_criteria"]) == len(reasons)


def test_eligibility_ignores_score_and_irrelevant_fields():
    from src.matching.decision_audit import eligibility
    b = dict(STRONG, overall_score=1, name="X", gender="F", keyword_score=0)
    assert eligibility(b)["outcome"] == "ELIGIBLE"
