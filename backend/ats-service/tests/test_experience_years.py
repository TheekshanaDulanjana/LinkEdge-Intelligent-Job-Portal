"""Regression tests: experience years come from the Experience section only,
open-ended and '|' separated date ranges count up to today."""
from src.extractors import resume_extractor as r


def _rng(line):
    x = r._parse_range(line)
    return x and (x["start"], x["end"], x["current"])


def test_open_ended_ranges_run_to_present():
    for line in ["Dev | Jan 2024 -", "Dev | Jan 2024 --", "Acme (2024 - )", "Since March 2023", "From 2022 onwards"]:
        got = _rng(line)
        assert got and got[1] == "Present" and got[2] is True, line


def test_lone_dates_are_not_ranges():
    for line in ["Dev 2024", "Graduated Dec 2023", "Cert issued 2022"]:
        assert _rng(line) is None, line


def test_pipe_separator():
    assert _rng("2025 | Present")[1] == "Present"
    assert _rng("March 2023 | 2025")[1] == "2025"


def test_year_only_range_is_not_two_full_years():
    x = r._parse_range("2022 - 2023")
    assert x["months"] <= 12


CV = """JANE DOE
EDUCATION
BSc IT
2019 - 2023
VOLUNTEERING
Team Lead
2022 | Present
Society
PROFESSIONAL EXPERIENCE
Graphic Designer
2025 | Present
Acme Ltd
"""


def test_volunteering_and_education_are_not_experience():
    years = r.analyze_resume(CV)["experience_years"]
    assert 1.0 <= years <= 2.0  # only the paid role (about 1.5 years), not volunteering or study
