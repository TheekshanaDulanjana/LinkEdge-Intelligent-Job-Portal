import io
base = r"D:\02. KDU\Final Year Project\LinkEdge\backend\ats-service\src"

def rw(path, fn):
    s = io.open(path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    s = fn(s.replace("\r\n", "\n"))
    if crlf:
        s = s.replace("\n", "\r\n")
    io.open(path, "w", encoding="utf-8", newline="").write(s)

# 1) decision_audit: eligibility policy
def f1(s):
    s += '''

# --------------------------------------------------------------------------
# Eligibility policy (decision basis). No weights, no TF-IDF, no thresholds
# that someone picked by hand: the candidate is checked against the job's
# OWN stated requirements (job-related criteria, as required by the
# Uniform Guidelines on Employee Selection Procedures / SIOP Principles /
# EU AI Act Art. 10-14 transparency). The weighted score is a RANKING AID
# for HR only; it is never the reason for a decision.
# --------------------------------------------------------------------------
POLICY_VERSION = "eligibility-1.0"


def eligibility(breakdown: dict) -> dict:
    """Criterion-by-criterion pass/fail against the job's stated requirements.

    outcome:
      ELIGIBLE      every stated requirement is met -> recommend shortlist
      NOT_ELIGIBLE  >=1 stated requirement is not met -> reasons listed;
                    a human must confirm (no solely-automated rejection)
    """
    missing = breakdown.get("missing_skills") or []
    matched = breakdown.get("matched_skills") or []
    gap = breakdown.get("experience_gap", 0) or 0
    edu = breakdown.get("education_match", "") or ""

    criteria = [
        {"criterion": "required_skills", "met": not missing,
         "evidence": {"matched": list(matched), "missing": list(missing)}},
        {"criterion": "required_experience", "met": gap >= 0,
         "evidence": {"experience_gap_years": gap}},
        {"criterion": "required_education",
         "met": edu not in ("below", "below_one_level"),
         "evidence": {"education_match": edu}},
    ]
    failed = [c["criterion"] for c in criteria if not c["met"]]
    return {
        "policy_version": POLICY_VERSION,
        "outcome": "ELIGIBLE" if not failed else "NOT_ELIGIBLE",
        "failed_criteria": failed,
        "criteria": criteria,
        "human_confirmation_required": bool(failed),
        "score_role": "ranking aid only; not used for the decision",
    }
'''
    s = s.replace('        "reason_title": reason_title,', '        "eligibility": eligibility(breakdown),\n        "policy_version": POLICY_VERSION,\n        "reason_title": reason_title,')
    return s
rw(base + r"\matching\decision_audit.py", f1)

# 2) schema field
def f2(s):
    return s.replace('    taxonomy_note:       str = ""\n',
                     '    taxonomy_note:       str = ""\n    eligibility:         Dict[str, Any] = {}\n', 1)
rw(base + r"\models\schemas.py", f2)

# 3) engine
def f3(s):
    s = s.replace("            experience_gap      = round(exp_gap, 1),\n",
                  "            experience_gap      = round(exp_gap, 1),\n", 1)
    s = s.replace("        return ATSResult(\n            overall_score = overall,",
                  "        from src.matching.decision_audit import eligibility as _elig\n"
                  "        breakdown.eligibility = _elig(breakdown.dict())\n\n"
                  "        return ATSResult(\n            overall_score = overall,", 1)
    return s
rw(base + r"\matching\ats_engine.py", f3)

# 4) router response
def f4(s):
    return s.replace('        "taxonomy_note": result.breakdown.taxonomy_note,\n',
                     '        "taxonomy_note": result.breakdown.taxonomy_note,\n'
                     '        "eligibility": result.breakdown.eligibility,\n', 1)
rw(base + r"\routers\matching_router.py", f4)
print("ok")
