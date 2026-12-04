"""DB-backed end-to-end flow against the isolated QA stack (ports 13001/13003/18003, db jobportal_qa).
Run after: stack.ps1 up, and seed.js (prints ids). Usage: python qa/e2e/flow_test.py qa/e2e/seed.out.json
Writes qa/results/e2e_flow.json. Each check records PASS/FAIL with the observed HTTP status."""
import json, os, sys, time
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
seed = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "seed.out.json")))
AUTH, APP, ATS = "http://localhost:13001/api/v1", "http://localhost:13003/api/v1", "http://localhost:18003/api/v1"
KEY = os.environ.get("INTERNAL_SERVICE_KEY", "qa-internal-key-0123456789-abcdefghijklmnop")
FIX = os.path.join(HERE, "..", "fixtures")
results = []


def check(rid, name, ok, detail=""):
    results.append({"req": rid, "check": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:300]})
    print(("PASS" if ok else "FAIL"), rid, name, "|", str(detail)[:160])


def find_token(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("accessToken", "token") and isinstance(v, str):
                return v
            t = find_token(v)
            if t:
                return t
    return None


def login(email):
    r = requests.post(f"{AUTH}/auth/login", json={"email": email, "password": seed["password"]}, timeout=20)
    t = find_token(r.json()) if r.ok else None
    if not t:
        print("login failed", email, r.status_code, r.text[:300])
    return {"Authorization": f"Bearer {t}"} if t else None


def apply(h, pdf, notice):
    with open(os.path.join(FIX, pdf), "rb") as f:
        return requests.post(f"{APP}/applications", headers=h, timeout=60,
                             data={"jobId": seed["jobId"], "aiNoticeAccepted": str(notice).lower()},
                             files={"cv": (pdf, f, "application/pdf")})


def reset_qa_db():
    """Make the run repeatable: clear applications in the QA database only (never the dev database)."""
    import psycopg2
    url = os.environ["QA_DB_URL"]
    assert url.split("?")[0].endswith("/jobportal_qa"), "refusing to reset a non-QA database"
    c = psycopg2.connect(url.split("?")[0]); c.autocommit = True
    c.cursor().execute('DELETE FROM "DecisionAudit"; DELETE FROM "Application";')


def main():
    reset_qa_db()
    co, strong, weak = login(seed["companyEmail"]), login(seed["strongEmail"]), login(seed["weakEmail"])
    check("R-00", "all three users can log in", bool(co and strong and weak))
    if not (co and strong and weak):
        return

    a = apply(strong, "cv_strong.pdf", True)
    b = apply(weak, "cv_weak.pdf", True)
    check("R-00", "both applications accepted (201)", a.status_code == 201 and b.status_code == 201, f"{a.status_code}/{b.status_code}")
    aid, bid = a.json().get("data", {}).get("id"), b.json().get("data", {}).get("id")
    time.sleep(10)  # background screening

    lst = requests.get(f"{APP}/applications/jobs/{seed['jobId']}/applicants", headers=co, timeout=30)
    body = lst.json()
    rows = body.get("data", body) if isinstance(body, dict) else body
    rows = rows.get("applicants", rows) if isinstance(rows, dict) else rows
    by = {r.get("id") or r.get("applicationId"): r for r in rows} if isinstance(rows, list) else {}
    check("R-07", "no applicant was auto-rejected", bool(by) and all(r.get("status") != "REJECTED" for r in by.values()),
          {k: r.get("status") for k, r in by.items()})
    wr = by.get(bid, {})
    if wr.get("screeningOutcome") is None:
        # Screening needs the AI service, which is not part of the QA stack (AI_SERVICE_URL is a dead port).
        results.append({"req": "R-07", "check": "weak CV flagged NOT_ELIGIBLE", "status": "SKIPPED",
                        "detail": "AI service not running in QA stack; screening falls back to manual (see DEF-040)"})
        print("SKIP R-07 weak CV flagged (AI service not in QA stack)")
    else:
        check("R-07", "weak CV flagged for human review / NOT_ELIGIBLE, still PENDING",
              wr.get("status") == "PENDING" and (wr.get("needsHumanReview") or wr.get("screeningOutcome") == "NOT_ELIGIBLE"),
              {k: wr.get(k) for k in ("status", "needsHumanReview", "screeningOutcome")})

    r = requests.patch(f"{APP}/applications/{bid}/status", headers=co, json={"status": "REJECTED"}, timeout=30)
    check("R-08", "generic status route refuses REJECTED", r.status_code == 400, r.status_code)

    r = requests.patch(f"{APP}/applications/{aid}/reject", headers=co, json={"reasonTitle": "Missing required technical skills"}, timeout=60)
    check("R-08", "strong candidate cannot be rejected for missing skills (422)", r.status_code == 422, f"{r.status_code} {r.text[:120]}")

    r = requests.patch(f"{APP}/applications/{bid}/reject", headers=co, json={"reasonTitle": "Not a cultural fit"}, timeout=60)
    check("R-05", "non-merit reason refused", r.status_code in (400, 422), r.status_code)

    r = requests.patch(f"{APP}/applications/{bid}/reject", headers=co, json={"reasonTitle": "Missing required technical skills"}, timeout=60)
    check("R-08", "weak candidate rejection with supported reason accepted (200)", r.status_code == 200, f"{r.status_code} {r.text[:160]}")
    h = None
    try:
        txt = r.text
        i = txt.find("decisionAuditHash")
        h = json.loads(txt)
        h = (h.get("data") or {}).get("decisionAuditHash") or h.get("decisionAuditHash")
    except Exception:
        pass
    check("R-06", "audit hash returned", bool(h), h)
    if h:
        v = requests.get(f"{ATS}/ats/decision-audit/verify", params={"audit_hash": h}, headers={"X-Service-Key": KEY}, timeout=20).json()
        check("R-06", "audit record found and intact", v.get("found") and v.get("intact"), {k: v.get(k) for k in ("found", "intact")})

    r = apply(weak, "cv_weak.pdf", True)
    check("R-00", "duplicate application refused (409)", r.status_code == 409, r.status_code)

    r = requests.post(f"{APP}/applications/{bid}/request-review", headers=weak, timeout=30)
    check("R-09", "seeker can request human review", r.status_code in (200, 201), f"{r.status_code} {r.text[:120]}")
    r = requests.get(f"{APP}/applications/me/data-export", headers=weak, timeout=30)
    check("R-09", "seeker can export own data", r.status_code == 200 and bid in r.text and aid not in r.text, r.status_code)
    r = requests.get(f"{APP}/applications/me/data-export", headers=strong, timeout=30)
    check("R-09", "export contains only the caller's data", r.status_code == 200 and aid in r.text and bid not in r.text, r.status_code)
    r = requests.post(f"{APP}/applications/{bid}/request-review", headers=strong, timeout=30)
    check("R-09", "another seeker cannot request review of someone else's application", r.status_code in (403, 404), r.status_code)


if __name__ == "__main__":
    main()
    out = os.path.join(HERE, "..", "results", "e2e_flow.json")
    json.dump({"passed": sum(r["status"] == "PASS" for r in results), "total": len(results), "results": results}, open(out, "w"), indent=2)
    print(f"\n{sum(r['status']=='PASS' for r in results)}/{len(results)} passed")
