"""Extended ESCO + O*NET layer and field-aware scoring (non-IT fields, no regression for IT)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("GEMINI_API_KEY", "x")

from src.taxonomy.extended_skills import extended_skills
from src.taxonomy.skill_taxonomy import SKILL_TAXONOMY
from src.taxonomy.standard_skills import get_standard_ref
from src.extractors.resume_extractor import extract_resume_data
from src.extractors.job_extractor import extract_job_requirements
from src.matching.ats_engine import ats_engine

ACCOUNTANT_CV = """Nimali Perera
Accountant
Email: nimali@example.com

SKILLS
Prepare financial statements, manage payroll, advise on tax planning, manage budgets

EXPERIENCE
Senior Accountant, ABC Holdings (Jan 2016 - Dec 2024)
- Prepare financial statements and manage payroll for 200 staff
- Advise on tax planning and manage budgets

EDUCATION
Bachelor of Commerce, University of Colombo, 2015
"""

ACCOUNTING_JOB = ("Accountant", "We need an accountant.",
                  "Requirements: 5 years experience. Must be able to prepare financial statements, "
                  "manage payroll and advise on tax planning. Bachelor degree.")
DEV_JOB = ("Backend Developer", "Build APIs.",
           "Requirements: 5 years experience. Python, Django, PostgreSQL, Docker. Bachelor degree in computer science.")


def test_layer_is_loaded_and_large():
    assert extended_skills.available
    assert len(extended_skills.entries) > 15000


def test_non_it_skills_are_extracted_from_cv():
    cv = extract_resume_data(ACCOUNTANT_CV)
    for s in ("Prepare financial statements", "Manage payroll", "Advise on tax planning"):
        assert s in cv.skills, s


def test_non_it_skills_are_extracted_from_job():
    job = extract_job_requirements(*ACCOUNTING_JOB)
    for s in ("Prepare financial statements", "Manage payroll", "Advise on tax planning"):
        assert s in job.required_skills, s


def test_accountant_matches_accounting_job():
    cv = extract_resume_data(ACCOUNTANT_CV)
    job = extract_job_requirements(*ACCOUNTING_JOB)
    r = ats_engine.calculate(cv, job)
    assert r.breakdown.technical_score >= 90
    assert r.overall_score >= 70


def test_accountant_is_low_match_for_developer_job():
    """Thesis limitation: an accountant used to get a Fair match for a developer job."""
    cv = extract_resume_data(ACCOUNTANT_CV)
    job = extract_job_requirements(*DEV_JOB)
    r = ats_engine.calculate(cv, job)
    assert r.breakdown.technical_score == 0
    assert r.overall_score < 40, r.overall_score
    assert "field_relevance" in r.breakdown.explanation


def test_relevance_is_full_when_enough_skills_match():
    assert ats_engine._field_relevance(40.0, ["a"]) == 1.0
    assert ats_engine._field_relevance(100.0, ["a"]) == 1.0
    assert abs(ats_engine._field_relevance(0.0, ["a"]) - 0.4) < 1e-9
    assert ats_engine._field_relevance(0.0, []) == 1.0     # no required skills: unchanged


def test_curated_skills_unchanged_and_not_duplicated():
    cv = extract_resume_data("SKILLS\nPython, Django, PostgreSQL, Docker\n")
    for s in ("Python", "Docker"):
        assert s in cv.skills
    assert all(k not in extended_skills.entries for k in SKILL_TAXONOMY)


def test_extended_skills_carry_a_standard_reference():
    ref = get_standard_ref("Prepare financial statements")
    assert ref and ref["source"] in ("ESCO", "O*NET") and ref["standard_id"]


def test_degree_field_names_are_not_skills():
    cv = extract_resume_data("EDUCATION\nBSc in Computer Science, University of Moratuwa, 2020\n")
    assert "Computer science" not in cv.skills and "Computer technology" not in cv.skills


def test_extraction_stays_fast():
    t = time.time()
    for _ in range(5):
        extract_resume_data(ACCOUNTANT_CV * 3)
    assert (time.time() - t) / 5 < 1.0
