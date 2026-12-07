"""
Evidence-gated decisions + tamper-evident audit record.

Goal: a rejection reason can only be issued if the ATS data supports it, and
every decision can be re-derived and verified later.

 - derive_reasons(breakdown)         -> reasons the DATA supports (with evidence)
 - validate_reason(title, breakdown) -> (supported, code, evidence)
 - build_decision_record(...)        -> dict with sha256 hash over canonical JSON
 - verify_decision_record(record)    -> True if the record was not altered

Only job-relevant inputs are used (skills, experience, education, certs,
keywords). No name / gender / age / photo / address is read here.
"""
import hashlib
import json
from datetime import datetime, timezone

SCORING_VERSION = "ats-1.0"
DEFAULT_THRESHOLD = 60.0

# reason title (HR dropdown) -> (reason code, kind)
#   kind "merit"     : must be supported by the breakdown
#   kind "non_merit" : not derived from the candidate's data; can never be
#                      given as the reason for a score-based rejection
REASON_RULES = {
    "missing required technical skills":      ("TECH_SKILLS_GAP", "merit"),
    "insufficient experience":                ("EXPERIENCE_GAP", "merit"),
    "qualifications do not match the role":   ("EDUCATION_GAP", "merit"),
    "position requirements changed":          ("JOB_CHANGED", "non_merit"),
    "profile better suited for another role": ("OTHER_ROLE", "non_merit"),
    "salary expectations do not align":       ("SALARY", "non_merit"),
    "selected another candidate":             ("OTHER_CANDIDATE", "non_merit"),
    # wording used by the application-service dropdown
    "qualification mismatch": ("EDUCATION_GAP", "merit"),
    "overqualified for the role": ("OVERQUALIFIED", "non_merit"),
    "cultural fit concerns": ("CULTURE_FIT", "non_merit"),
    "position filled internally": ("FILLED_INTERNALLY", "non_merit"),
    "budget constraints": ("BUDGET", "non_merit"),
}


def derive_reasons(breakdown: dict) -> list:
    """Reasons the data actually supports, each with its evidence."""
    out = []
    missing = breakdown.get("missing_skills") or []
    gap = breakdown.get("experience_gap", 0) or 0
    edu = breakdown.get("education_match", "") or ""
    if missing:
        out.append({"code": "TECH_SKILLS_GAP", "evidence": {"missing_skills": list(missing)}})
    if gap < 0:
        out.append({"code": "EXPERIENCE_GAP", "evidence": {"experience_gap_years": gap}})
    if edu in ("below", "below_one_level"):
        out.append({"code": "EDUCATION_GAP", "evidence": {"education_match": edu}})
    return out


def validate_reason(reason_title: str, breakdown: dict):
    """(supported: bool, code: str, evidence: dict|None, message: str)"""
    key = (reason_title or "").strip().lower()
    code, kind = REASON_RULES.get(key, ("UNKNOWN", "non_merit"))
    if kind == "non_merit":
        return (False, code, None,
                "This reason is not derived from the candidate's data, so it cannot "
                "be stated as the reason for a score-based rejection.")
    for r in derive_reasons(breakdown):
        if r["code"] == code:
            return True, code, r["evidence"], "supported by ATS data"
    return (False, code, None,
            "The ATS data does not support this reason for this candidate.")


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def build_decision_record(*, candidate_id, job_id, job_title, overall_score,
                          breakdown, weights, decision, reason_title=None,
                          reason_code=None, evidence=None,
                          threshold=DEFAULT_THRESHOLD, taxonomy_versions=None):
    body = {
        "candidate_id": str(candidate_id),
        "job_id": str(job_id),
        "job_title": job_title,
        "decision": decision,                 # shortlisted | rejected | review
        "overall_score": overall_score,
        "threshold": threshold,
        "weights": weights,
        "scoring_version": SCORING_VERSION,
        "taxonomy_versions": taxonomy_versions or {},
        "inputs_used": ["skills", "experience", "education", "certifications", "keywords"],
        "inputs_excluded": ["name", "gender", "age", "photo", "address", "ethnicity"],
        "matched_skills": breakdown.get("matched_skills", []),
        "missing_skills": breakdown.get("missing_skills", []),
        "experience_gap": breakdown.get("experience_gap"),
        "education_match": breakdown.get("education_match"),
        "eligibility": eligibility(breakdown),
        "policy_version": POLICY_VERSION,
        "reason_title": reason_title,
        "reason_code": reason_code,
        "reason_evidence": evidence,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    record = dict(body)
    record["sha256"] = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
    return record


def seal(record: dict) -> dict:
    """Recompute the hash after adding fields."""
    body = {k: v for k, v in record.items() if k != "sha256"}
    record["sha256"] = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
    return record


def verify_decision_record(record: dict) -> bool:
    body = {k: v for k, v in record.items() if k != "sha256"}
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest() == record.get("sha256")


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
