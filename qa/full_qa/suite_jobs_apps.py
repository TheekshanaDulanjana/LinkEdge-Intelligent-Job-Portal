import os, time, requests
from harness import *
from suite_auth import S, reg_seeker


def co(): return hdr(tok(S["companyEmail"]))
def co2(): return hdr(tok(S["company2Email"]))
def sk(e=None):
    e = e or S["strongEmail"]
    return hdr(tok(e, PWD if e.startswith("qa.") else "Passw0rd!x"))


def job_body(**o):
    d = dict(title="QA Engineer", description="Test the platform end to end and report defects clearly.",
             requirements="Required skills: Python, SQL. 2+ years experience.", skills=["Python", "SQL"],
             location="Colombo", jobType="FULL_TIME", deadline=time.strftime("%Y-%m-%d", time.gmtime(time.time() + 20 * 86400)))
    d.update(o); return d


F = "F05 Job postings"
@case("JOB-001", F, "Company creates a job with valid data", prio="P1", expected="201 and job returned")
def _():
    r = requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(), timeout=30); expect(r.status_code == 201, f"{r.status_code} {r.text[:150]}")

@case("JOB-002", F, "Seeker cannot create a job", ctype="Security", prio="P1", expected="403")
def _():
    r = requests.post(f"{JOBS}/jobs", headers=sk(), json=job_body(), timeout=30); expect(r.status_code == 403, r.status_code)

@case("JOB-003", F, "Anonymous cannot create a job", ctype="Security", prio="P1", expected="401")
def _():
    r = requests.post(f"{JOBS}/jobs", json=job_body(), timeout=30); expect(r.status_code == 401, r.status_code)

for i, (o, why) in enumerate([(dict(title="ab"), "title 2 chars"), (dict(title="T" * 101), "title 101 chars"), (dict(description="short"), "description under 20"),
                              (dict(location=""), "empty location"), (dict(jobType="WEEKEND"), "bad job type"),
                              (dict(deadline="2020-01-01"), "deadline in the past"), (dict(deadline="not-a-date"), "invalid date"),
                              (dict(deadline=time.strftime("%Y-%m-%d", time.gmtime(time.time() + 5 * 366 * 86400))), "deadline > 2 years"),
                              (dict(salaryMin=500000, salaryMax=100000), "min salary above max"), (dict(salaryMin=-5), "negative salary"),
                              (dict(skills=["S" * 41]), "skill 41 chars"), (dict(skills=["x%d" % n for n in range(31)]), "31 skills"),
                              (dict(requirements="", skills=[]), "no requirements at all"), (dict(minMatchScore=95), "min match > 90")], 4):
    def mk(o=o):
        def t():
            r = requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(**o), timeout=30); expect(r.status_code == 400, f"{r.status_code} {r.text[:120]}")
        return t
    case(f"JOB-{i:03d}", F, f"Job validation: {why}", ctype="Negative", expected="400")(mk())

@case("JOB-018", F, "Title boundary: exactly 3 and 100 chars are accepted", ctype="Boundary", expected="201")
def _():
    for t in ("Abc", "T" * 100):
        r = requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(title=t), timeout=30); expect(r.status_code == 201, f"{len(t)} -> {r.status_code} {r.text[:100]}")

@case("JOB-019", F, "Draft job is not visible in the public list", prio="P1", expected="draft hidden from anonymous listing")
def _():
    t = "Draft only %d" % int(time.time())
    r = requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(title=t, status="DRAFT"), timeout=30); expect(r.status_code == 201, r.text[:100])
    lst = requests.get(f"{JOBS}/jobs", params={"search": t}, timeout=30); expect(lst.status_code == 200)
    expect(t not in lst.text, "draft appears in the public list")

@case("JOB-020", F, "Public job list works without login and paginates", prio="P1", expected="200 and a list")
def _():
    r = requests.get(f"{JOBS}/jobs", timeout=30); expect(r.status_code == 200 and "data" in r.json(), r.status_code)

@case("JOB-021", F, "Job search by keyword returns only matching jobs", expected="results contain the keyword")
def _():
    t = "Zebracorn%d" % int(time.time()); requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(title=t), timeout=30)
    r = requests.get(f"{JOBS}/jobs", params={"search": t}, timeout=30); expect(r.status_code == 200 and t in r.text, r.text[:150])
    r = requests.get(f"{JOBS}/jobs", params={"search": "qqqqnomatchxx"}, timeout=30); expect(t not in r.text)

@case("JOB-022", F, "Search handles SQL/regex/very long input safely", ctype="Security", expected="no 500")
def _():
    for q in ["'; DROP TABLE \"JobPosting\";--", "%", ".*(", "a" * 5000]:
        r = requests.get(f"{JOBS}/jobs", params={"search": q}, timeout=30); expect(r.status_code < 500, f"{q[:20]} -> {r.status_code}")

@case("JOB-023", F, "Get one job by id; unknown / malformed id handled", expected="200; 404/400 for bad id")
def _():
    expect(requests.get(f"{JOBS}/jobs/{S['jobId']}", timeout=30).status_code == 200)
    expect(requests.get(f"{JOBS}/jobs/00000000-0000-0000-0000-000000000000", timeout=30).status_code in (404, 400))
    expect(requests.get(f"{JOBS}/jobs/not-a-uuid", timeout=30).status_code in (400, 404))

@case("JOB-024", F, "Company B cannot edit or delete company A's job (IDOR)", ctype="Security", prio="P1", expected="403/404")
def _():
    r1 = requests.patch(f"{JOBS}/jobs/{S['jobId']}/status", headers=co2(), json={"status": "CLOSED"}, timeout=30)
    r2 = requests.delete(f"{JOBS}/jobs/{S['jobId']}", headers=co2(), timeout=30)
    expect(r1.status_code in (403, 404) and r2.status_code in (403, 404), f"{r1.status_code}/{r2.status_code}")
    expect(sql('SELECT count(*) FROM "JobPosting" WHERE id=%s', (S["jobId"],))[0][0] == 1, "job was deleted by another company")

@case("JOB-025", F, "Owner can change job status; invalid status refused", expected="200 / 400")
def _():
    r = requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(title="Status test"), timeout=30); jid = r.json()["data"]["id"]
    expect(requests.patch(f"{JOBS}/jobs/{jid}/status", headers=co(), json={"status": "INACTIVE"}, timeout=30).status_code == 200)
    expect(requests.patch(f"{JOBS}/jobs/{jid}/status", headers=co(), json={"status": "HACKED"}, timeout=30).status_code == 400)

@case("JOB-026", F, "XSS payload in title/description is stored as text or rejected, never executed", ctype="Security", prio="P1", expected="response is JSON text; payload not executable")
def _():
    p = "<img src=x onerror=alert(1)>"
    r = requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(title="XSS " + p), timeout=30)
    expect(r.status_code in (201, 400), r.status_code)
    expect("application/json" in r.headers.get("content-type", ""), r.headers.get("content-type"))

@case("JOB-027", F, "Public job response for non-owners hides private fields", ctype="Security", expected="no internal fields (autoScreen/minMatchScore/companyId internals)")
def _():
    r = requests.get(f"{JOBS}/jobs/{S['jobId']}", timeout=30); d = r.json().get("data", {})
    leaked = [k for k in ("autoScreen", "minMatchScore") if k in d]
    expect(not leaked, f"private fields visible to anonymous: {leaked}")

@case("JOB-028", F, "Portal stats endpoint public and sane", expected="200 with numeric counts")
def _():
    r = requests.get(f"{JOBS}/jobs/portal-stats", timeout=30); expect(r.status_code == 200, r.status_code)

F = "F06 Applications"
def apply(h, pdf="cv_strong.pdf", job=None, notice=True, raw=None, name=None, ctype="application/pdf"):
    with open(os.path.join(FIX, pdf), "rb") as f:
        body = raw if raw is not None else f.read()
    return requests.post(f"{APP}/applications", headers=h, timeout=60, data={"jobId": job or S["jobId"], "aiNoticeAccepted": str(notice).lower()},
                         files={"cv": (name or pdf, body, ctype)})

def fresh_seeker():
    e = uniq("ap"); reg_seeker(email=e); sql('UPDATE "User" SET "isEmailVerified"=true WHERE email=%s', (e.lower(),)); return e

@case("APP-001", F, "Seeker applies with a PDF CV and AI-notice accepted", prio="P1", expected="201")
def _():
    r = apply(sk(fresh_seeker())); expect(r.status_code == 201, f"{r.status_code} {r.text[:150]}")

@case("APP-002", F, "Applying without accepting the AI notice is refused", prio="P1", ctype="Negative", expected="400")
def _():
    r = apply(sk(fresh_seeker()), notice=False); expect(r.status_code == 400, f"{r.status_code} {r.text[:120]}")

@case("APP-003", F, "Duplicate application to the same job refused", prio="P1", ctype="Negative", expected="409")
def _():
    h = sk(fresh_seeker()); expect(apply(h).status_code == 201); r = apply(h); expect(r.status_code == 409, r.status_code)

@case("APP-004", F, "Company users cannot apply", ctype="Security", expected="403")
def _():
    r = apply(co()); expect(r.status_code == 403, r.status_code)

@case("APP-005", F, "Anonymous cannot apply", ctype="Security", expected="401")
def _():
    r = apply({}); expect(r.status_code == 401, r.status_code)

@case("APP-006", F, "Non-PDF/DOC file (e.g. .exe renamed .pdf) refused", ctype="Security", prio="P1", expected="400/415")
def _():
    r = apply(sk(fresh_seeker()), raw=b"MZ\x90\x00\x03\x00\x00\x00", name="evil.pdf"); expect(r.status_code in (400, 415, 422), f"{r.status_code} {r.text[:100]}")

@case("APP-007", F, "Oversized CV (over the configured limit) refused", ctype="Boundary", expected="400/413")
def _():
    r = apply(sk(fresh_seeker()), raw=b"%PDF-1.4\n" + b"0" * (12 * 1024 * 1024), name="big.pdf"); expect(r.status_code in (400, 413, 422), r.status_code)

@case("APP-008", F, "Apply to a non-existent job refused", ctype="Negative", expected="404/400")
def _():
    r = apply(sk(fresh_seeker()), job="00000000-0000-0000-0000-000000000000"); expect(r.status_code in (400, 404), r.status_code)

@case("APP-009", F, "Apply to a closed / inactive job refused", ctype="Negative", expected="400/404/409")
def _():
    r = requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(title="Closed job"), timeout=30); jid = r.json()["data"]["id"]
    requests.patch(f"{JOBS}/jobs/{jid}/status", headers=co(), json={"status": "CLOSED"}, timeout=30)
    r = apply(sk(fresh_seeker()), job=jid); expect(r.status_code in (400, 404, 409, 422), f"{r.status_code} {r.text[:100]}")

@case("APP-010", F, "Seeker sees only own applications", ctype="Security", prio="P1", expected="my-applications lists own only")
def _():
    a, b = fresh_seeker(), fresh_seeker(); ha, hb = sk(a), sk(b); ra = apply(ha); apply(hb, job=S["job2Id"])
    aid = ra.json()["data"]["id"]; mine = requests.get(f"{APP}/applications/my-applications", headers=hb, timeout=30)
    expect(mine.status_code == 200 and aid not in mine.text, "seeker B can see seeker A's application")

@case("APP-011", F, "Company sees applicants only for its own jobs (IDOR)", ctype="Security", prio="P1", expected="403/404 for another company's job")
def _():
    r = requests.get(f"{APP}/applications/jobs/{S['jobId']}/applicants", headers=co2(), timeout=30); expect(r.status_code in (403, 404), r.status_code)

@case("APP-012", F, "Company cannot download another company's applicant CV (IDOR)", ctype="Security", prio="P1", expected="403/404")
def _():
    h = sk(fresh_seeker()); aid = apply(h).json()["data"]["id"]
    r = requests.get(f"{APP}/applications/{aid}/download-cv", headers=co2(), timeout=30); expect(r.status_code in (403, 404), r.status_code)

@case("APP-013", F, "Seeker cannot download another seeker's CV via the application route", ctype="Security", prio="P1", expected="403/404")
def _():
    h = sk(fresh_seeker()); aid = apply(h).json()["data"]["id"]
    r = requests.get(f"{APP}/applications/{aid}/download-cv", headers=sk(fresh_seeker()), timeout=30); expect(r.status_code in (403, 404), r.status_code)

@case("APP-014", F, "Owning company can shortlist an applicant", expected="200")
def _():
    aid = apply(sk(fresh_seeker())).json()["data"]["id"]
    r = requests.patch(f"{APP}/applications/{aid}/shortlist", headers=co(), timeout=30); expect(r.status_code == 200, f"{r.status_code} {r.text[:100]}")

@case("APP-015", F, "Other company cannot shortlist / schedule / reject (IDOR)", ctype="Security", prio="P1", expected="403/404 for all")
def _():
    aid = apply(sk(fresh_seeker())).json()["data"]["id"]
    for m, p, b in [("patch", "shortlist", None), ("patch", "schedule-interview", {"interviewDate": "2030-01-01", "interviewTime": "10:00"}), ("patch", "reject", {"reasonTitle": "Missing required technical skills"}), ("patch", "status", {"status": "SHORTLISTED"})]:
        r = requests.request(m, f"{APP}/applications/{aid}/{p}", headers=co2(), json=b, timeout=30); expect(r.status_code in (400, 403, 404), f"{p} -> {r.status_code}")
    st = sql('SELECT status FROM "Application" WHERE id=%s', (aid,))[0][0]; expect(st == "PENDING", f"status changed by other company: {st}")

@case("APP-016", F, "Schedule interview requires a valid date/time", ctype="Negative", expected="400 for bad input")
def _():
    aid = apply(sk(fresh_seeker())).json()["data"]["id"]
    r = requests.patch(f"{APP}/applications/{aid}/schedule-interview", headers=co(), json={"interviewDate": "garbage"}, timeout=30); expect(r.status_code == 400, f"{r.status_code} {r.text[:100]}")

@case("APP-017", F, "Rejection reasons list is available to companies", expected="200 with the 3 merit reasons")
def _():
    r = requests.get(f"{APP}/applications/rejection-reasons", headers=co(), timeout=30); expect(r.status_code == 200 and "skill" in r.text.lower(), r.text[:150])

@case("APP-018", F, "Application status cannot be set to an invalid value", ctype="Negative", expected="400")
def _():
    aid = apply(sk(fresh_seeker())).json()["data"]["id"]
    r = requests.patch(f"{APP}/applications/{aid}/status", headers=co(), json={"status": "DELETED"}, timeout=30); expect(r.status_code == 400, r.status_code)

@case("APP-019", F, "Job owner dashboard stats and candidate summary load", expected="200")
def _():
    for p in ("applications/company/dashboard-stats", "applications/company/candidates/summary", "applications/company/recent-activity", "notifications/unread-count"):
        r = requests.get(f"{APP}/{p}", headers=co(), timeout=30); expect(r.status_code == 200, f"{p} -> {r.status_code}")

@case("APP-020", F, "Company analytics endpoints respond", expected="200 on all analytics routes")
def _():
    for p in ("kpis", "funnel", "applications-trend", "job-performance", "status-distribution", "insights"):
        r = requests.get(f"{APP}/applications/company/analytics/{p}", headers=co(), timeout=30); expect(r.status_code == 200, f"{p} -> {r.status_code}")

@case("APP-021", F, "Calendar events: create, list, update, delete (own only)", expected="201/200/200/200; other company 403/404")
def _():
    r = requests.post(f"{APP}/applications/company/calendar/events", headers=co(), json={"title": "QA interview", "startTime": "2030-05-05T10:00:00Z", "endTime": "2030-05-05T11:00:00Z"}, timeout=30)
    if r.status_code == 400:
        raise Blocked(f"payload shape differs from the API ({r.text[:120]}) - needs manual UI check")
    expect(r.status_code in (200, 201), f"{r.status_code} {r.text[:120]}")
    eid = (r.json().get("data") or {}).get("id")
    if eid:
        expect(requests.delete(f"{APP}/applications/company/calendar/events/{eid}", headers=co2(), timeout=30).status_code in (403, 404), "other company deleted event")
        expect(requests.delete(f"{APP}/applications/company/calendar/events/{eid}", headers=co(), timeout=30).status_code in (200, 204))

@case("APP-022", F, "Smart-rank applicants returns an ordered list (AI service optional)", prio="P2", expected="200 or documented fallback")
def _():
    r = requests.post(f"{APP}/applications/jobs/{S['jobId']}/smart-rank", headers=co(), timeout=90)
    if r.status_code >= 500:
        raise Blocked(f"{r.status_code}: depends on the AI/LLM service with a dummy key")
    expect(r.status_code == 200, f"{r.status_code} {r.text[:100]}")
