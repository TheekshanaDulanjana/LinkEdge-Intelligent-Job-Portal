import re, io
base = r"D:\02. KDU\Final Year Project\LinkEdge\backend\ats-service\src"

# 1) rejection_templates: replace generic echo fallback with data-derived text
p = base + r"\matching\rejection_templates.py"
s = io.open(p, encoding="utf-8", newline="").read()
i = s.index("    return (\r\n        f\"After careful review") if "    return (\r\n        f\"After careful review" in s else s.index("    return (\n        f\"After careful review")
s = s[:i] + '''    # No free-text echo of an unsupported reason: state only what the data shows.
    parts = []
    if missing:
        parts.append("required skills not evidenced in your profile: " + ", ".join(missing[:4]))
    if exp_gap < 0:
        parts.append(f"about {abs(exp_gap):.1f} year(s) less experience than the role requires")
    if edu_match in ("below", "below_one_level"):
        parts.append("education level below the role requirement")
    if parts:
        return (
            f"After review of your application for the {job_title} position, our "
            f"evaluation found: " + "; ".join(parts) + ". We encourage you to apply again "
            f"as your profile develops."
        )
    return (
        f"Thank you for applying for the {job_title} position. Your profile was "
        f"evaluated against the role requirements."
    )
'''
s = s.replace("\r\n", "\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)

# 2) router: gate the reason, add audit record
p = base + r"\routers\matching_router.py"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
s = s.replace("\r\n", "\n")
old = '''    explanation = generate_rejection_explanation(
        request.reason_title, breakdown, request.job_title
    )

    return {
        "has_resume":    True,
        "overall_score": overall_score,
        "explanation":   explanation,
        "breakdown":     breakdown,
    }
'''
new = '''    supported, code, evidence, msg = validate_reason(request.reason_title, breakdown)
    explanation = generate_rejection_explanation(
        request.reason_title if supported else "", breakdown, request.job_title
    )
    record = build_decision_record(
        candidate_id=request.candidate_id, job_id=request.job_id,
        job_title=request.job_title, overall_score=overall_score,
        breakdown=breakdown, weights=ats_engine.WEIGHTS, decision="rejected",
        reason_title=request.reason_title, reason_code=code, evidence=evidence,
    )
    record["reason_supported"] = supported
    record["sha256"] = build_decision_record.__globals__["hashlib"].sha256(
        build_decision_record.__globals__["_canonical"](
            {k: v for k, v in record.items() if k != "sha256"}).encode("utf-8")).hexdigest()
    _append_audit(record)

    return {
        "has_resume":       True,
        "overall_score":    overall_score,
        "explanation":      explanation,
        "breakdown":        breakdown,
        "reason_supported": supported,
        "reason_code":      code,
        "reason_note":      msg,
        "data_reasons":     derive_reasons(breakdown),
        "audit_hash":       record["sha256"],
    }


def _append_audit(record: dict):
    """Append-only JSONL audit log (one decision per line)."""
    import json, os
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                        "data", "decision_audit.jsonl")
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, default=str) + "\\n")
    except OSError:
        pass


@router.get("/decision-audit/verify")
async def verify_audit(audit_hash: str):
    """Find a logged decision by hash and confirm it has not been altered."""
    import json, os
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                        "data", "decision_audit.jsonl")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if rec.get("sha256") == audit_hash:
                    body = {k: v for k, v in rec.items() if k != "sha256"}
                    import hashlib
                    ok = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"),
                                                   default=str).encode("utf-8")).hexdigest() == audit_hash
                    return {"found": True, "intact": ok, "record": rec}
    return {"found": False}
'''
assert old in s
s = s.replace(old, new)
# imports
anchor = "from src.matching.rejection_templates import"
if anchor in s:
    s = s.replace(anchor, "from src.matching.decision_audit import validate_reason, derive_reasons, build_decision_record\n" + anchor, 1)
else:
    raise SystemExit("import anchor not found")
if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
