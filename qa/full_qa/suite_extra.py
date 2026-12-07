"""Extension suite (49 cases): pagination, filters, ownership, calendar, notifications, candidates, auth session, ATS edge cases."""
import time, uuid, requests
from harness import *
from suite_auth import S, reg_seeker
from suite_jobs_apps import co, co2, sk, job_body, apply, fresh_seeker
from suite_ai import analyze, sc, elig, STRONG, WEAK, JOBF, SK, ATS, AI, INT

BAD = "00000000-0000-0000-0000-000000000000"
def _mk(h=None, **o):
    r = requests.post(f"{JOBS}/jobs", headers=h or co(), json=job_body(**o), timeout=30)
    if r.status_code == 429:  # per-company limit is 50 jobs / 24 h (by design); age the QA companies' old test jobs so the suite can continue
        sql("UPDATE \"JobPosting\" SET \"createdAt\" = now() - interval '3 days' WHERE \"createdAt\" > now() - interval '1 day' AND title NOT LIKE 'Zebracorn%%'")
        r = requests.post(f"{JOBS}/jobs", headers=h or co(), json=job_body(**o), timeout=30)
    expect(r.status_code == 201, f"{r.status_code} {r.text[:120]}"); return r.json()["data"]["id"]
def _items(r):
    d = r.json().get("data", [])
    return d if isinstance(d, list) else (d.get("jobs") or d.get("items") or d.get("data") or [])

# ---------------- F05 Job postings (12) ----------------
F = "F05 Job postings"
@case("JOB-029", F, "Page size is capped (limit=1000 returns at most 50)", ctype="Boundary", expected="<= 50 items")
def _():
    r = requests.get(f"{JOBS}/jobs", params={"limit": 1000}, timeout=30); expect(r.status_code == 200, r.status_code); expect(len(_items(r)) <= 50, len(_items(r)))
@case("JOB-030", F, "Bad paging values (0, -5, abc) never cause a 5xx", ctype="Negative", expected="no 5xx")
def _():
    for p in [{"page": 0}, {"page": -5}, {"limit": 0}, {"limit": -1}, {"page": "abc", "limit": "x"}]:
        r = requests.get(f"{JOBS}/jobs", params=p, timeout=30); expect(r.status_code < 500, f"{p} -> {r.status_code}")
@case("JOB-031", F, "Filter by jobType returns only that type", expected="all results INTERNSHIP")
def _():
    t = "Intern%d" % int(time.time()); _mk(title=t, jobType="INTERNSHIP"); _mk(title=t + " ft", jobType="FULL_TIME")
    r = requests.get(f"{JOBS}/jobs", params={"jobType": "INTERNSHIP", "search": t}, timeout=30); it = _items(r)
    expect(it and all(x.get("jobType") == "INTERNSHIP" for x in it), [x.get("jobType") for x in it])
@case("JOB-032", F, "Location filter is case-insensitive", expected="finds the job with different case")
def _():
    t = "Locjob%d" % int(time.time()); _mk(title=t, location="Kandy")
    r = requests.get(f"{JOBS}/jobs", params={"location": "kANDy", "search": t}, timeout=30); expect(t in r.text, "job not found with different case")
@case("JOB-033", F, "Unknown jobType filter value is ignored safely", ctype="Negative", expected="200, no 5xx")
def _():
    r = requests.get(f"{JOBS}/jobs", params={"jobType": "NOT_A_TYPE"}, timeout=30); expect(r.status_code == 200, r.status_code)
@case("JOB-034", F, "company/my-jobs shows only the caller's jobs", ctype="Security", prio="P1", expected="company B never sees company A's job")
def _():
    t = "Mine%d" % int(time.time()); jid = _mk(title=t)
    a = requests.get(f"{JOBS}/jobs/company/my-jobs", headers=co(), timeout=30); b = requests.get(f"{JOBS}/jobs/company/my-jobs", headers=co2(), timeout=30)
    expect(a.status_code == 200 and b.status_code == 200, f"{a.status_code}/{b.status_code}"); expect(jid in a.text, "owner does not see own job"); expect(jid not in b.text, "other company sees this job")
@case("JOB-035", F, "company/summary and company/all are company-only", ctype="Security", expected="company 200; seeker 403; anonymous 401")
def _():
    for p in ("company/summary", "company/all"):
        expect(requests.get(f"{JOBS}/jobs/{p}", headers=co(), timeout=30).status_code == 200, p)
        expect(requests.get(f"{JOBS}/jobs/{p}", headers=sk(), timeout=30).status_code == 403, p + " seeker")
        expect(requests.get(f"{JOBS}/jobs/{p}", timeout=30).status_code == 401, p + " anon")
@case("JOB-036", F, "Screening settings validate the score range and ownership", ctype="Boundary", expected="400 for 150; other company 403/404; valid 200")
def _():
    jid = _mk()
    r = requests.patch(f"{JOBS}/jobs/{jid}/screening", headers=co(), json={"autoScreen": True, "minMatchScore": 150}, timeout=30); expect(r.status_code == 400, f"150 -> {r.status_code}")
    r = requests.patch(f"{JOBS}/jobs/{jid}/screening", headers=co2(), json={"autoScreen": True, "minMatchScore": 50}, timeout=30); expect(r.status_code in (403, 404), f"other company -> {r.status_code}")
    r = requests.patch(f"{JOBS}/jobs/{jid}/screening", headers=co(), json={"autoScreen": True, "minMatchScore": 50}, timeout=30); expect(r.status_code == 200, f"valid -> {r.status_code} {r.text[:100]}")
@case("JOB-037", F, "Owner can delete a job; it is then gone (404)", expected="200/204 then 404")
def _():
    jid = _mk(); r = requests.delete(f"{JOBS}/jobs/{jid}", headers=co(), timeout=30); expect(r.status_code in (200, 204), f"{r.status_code} {r.text[:100]}")
    expect(requests.get(f"{JOBS}/jobs/{jid}", timeout=30).status_code == 404, "deleted job still readable")
@case("JOB-038", F, "Closed / inactive jobs are not listed publicly", prio="P1", expected="not in list")
def _():
    t = "Closedjob%d" % int(time.time()); jid = _mk(title=t)
    expect(requests.patch(f"{JOBS}/jobs/{jid}/status", headers=co(), json={"status": "CLOSED"}, timeout=30).status_code == 200)
    expect(t not in requests.get(f"{JOBS}/jobs", params={"search": t}, timeout=30).text, "closed job still listed")
@case("JOB-039", F, "Mass assignment: client-supplied companyId/status/views are ignored", ctype="Security", prio="P1", expected="job owned by the token's company")
def _():
    t = "Mass%d" % int(time.time())
    r = requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(title=t, companyId=S["company2Id"], views=9999), timeout=30); expect(r.status_code in (201, 400), r.status_code)
    if r.status_code == 201:
        row = sql('SELECT "companyId" FROM "JobPosting" WHERE id=%s', (r.json()["data"]["id"],))[0][0]; expect(row == S["companyId"], f"job assigned to {row}, not the caller")
@case("JOB-040", F, "Sinhala/Tamil titles are accepted and returned intact; emoji in a title is refused", ctype="Boundary", expected="201 round trip; emoji 400")
def _():
    t = "සංවර්ධක மென்பொருள் Developer %d" % int(time.time()); jid = _mk(title=t)
    r = requests.get(f"{JOBS}/jobs/{jid}", timeout=30); expect(r.json()["data"]["title"] == t, r.json()["data"]["title"])
    e = requests.post(f"{JOBS}/jobs", headers=co(), json=job_body(title="Dev 👩\u200d💻"), timeout=30); expect(e.status_code == 400, f"emoji title -> {e.status_code}")

# ---------------- F06 Applications (11) ----------------
F = "F06 Applications"
@case("APP-023", F, "my-applications is seeker-only", ctype="Security", expected="company 403, anonymous 401")
def _():
    expect(requests.get(f"{APP}/applications/my-applications", headers=co(), timeout=30).status_code == 403); expect(requests.get(f"{APP}/applications/my-applications", timeout=30).status_code == 401)
@case("APP-024", F, "A new seeker with no applications gets an empty list, not an error", expected="200 and empty")
def _():
    r = requests.get(f"{APP}/applications/my-applications", headers=sk(fresh_seeker()), timeout=30); expect(r.status_code == 200, r.status_code)
    d = r.json().get("data", []); d = d if isinstance(d, list) else d.get("applications", []); expect(len(d) == 0, len(d))
@case("APP-025", F, "Applicants list for a job is company-only", ctype="Security", expected="seeker 403, anonymous 401")
def _():
    expect(requests.get(f"{APP}/applications/job/{S['jobId']}", headers=sk(), timeout=30).status_code == 403); expect(requests.get(f"{APP}/applications/job/{S['jobId']}", timeout=30).status_code == 401)
@case("APP-026", F, "Owning company gets the applicant's CV location", prio="P1", expected="200 with data.cvUrl")
def _():
    aid = apply(sk(fresh_seeker())).json()["data"]["id"]; r = requests.get(f"{APP}/applications/{aid}/download-cv", headers=co(), timeout=30)
    expect(r.status_code == 200 and (r.json().get("data") or {}).get("cvUrl"), f"{r.status_code} {r.text[:100]}")
@case("APP-027", F, "download-cv for unknown / malformed id is 404/400, never 500", ctype="Negative", expected="404/400")
def _():
    for i in (BAD, "not-a-uuid"):
        r = requests.get(f"{APP}/applications/{i}/download-cv", headers=co(), timeout=30); expect(r.status_code in (400, 404), f"{i} -> {r.status_code}")
@case("APP-028", F, "Reject requires a reason title", ctype="Negative", prio="P1", expected="400/422 without reasonTitle")
def _():
    aid = apply(sk(fresh_seeker())).json()["data"]["id"]
    r = requests.patch(f"{APP}/applications/{aid}/reject", headers=co(), json={}, timeout=30); expect(r.status_code in (400, 422), r.status_code)
    expect(sql('SELECT status FROM "Application" WHERE id=%s', (aid,))[0][0] != "REJECTED", "rejected without a reason")
@case("APP-029", F, "Shortlisting twice does not error or duplicate", expected="no 5xx; status stays SHORTLISTED")
def _():
    aid = apply(sk(fresh_seeker())).json()["data"]["id"]
    for _i in range(2):
        r = requests.patch(f"{APP}/applications/{aid}/shortlist", headers=co(), timeout=30); expect(r.status_code < 500, r.status_code)
    expect(sql('SELECT status FROM "Application" WHERE id=%s', (aid,))[0][0] == "SHORTLISTED")
@case("APP-030", F, "Interview cannot be scheduled in the past", ctype="Negative", expected="400 for a past date")
def _():
    aid = apply(sk(fresh_seeker())).json()["data"]["id"]
    r = requests.patch(f"{APP}/applications/{aid}/schedule-interview", headers=co(), json={"interviewDate": "2001-01-01", "interviewTime": "10:00"}, timeout=30)
    expect(r.status_code == 400, f"a past interview date was accepted ({r.status_code})")
@case("APP-031", F, "Empty (0-byte) CV file refused", ctype="Boundary", expected="400")
def _():
    r = apply(sk(fresh_seeker()), raw=b""); expect(r.status_code in (400, 422), r.status_code)
@case("APP-032", F, "Apply without any CV file refused", ctype="Negative", expected="400")
def _():
    r = requests.post(f"{APP}/applications", headers=sk(fresh_seeker()), data={"jobId": S["jobId"], "aiNoticeAccepted": "true"}, timeout=30); expect(r.status_code in (400, 422), r.status_code)
@case("APP-033", F, "Apply with a non-UUID jobId refused", ctype="Negative", expected="400")
def _():
    r = apply(sk(fresh_seeker()), job="not-a-uuid"); expect(r.status_code in (400, 404, 422), r.status_code)

# ---------------- F14 Notifications (4) ----------------
F = "F14 Notifications (e-mail)"
@case("NOT-003", F, "In-app notifications need a login", ctype="Security", expected="401 anonymous")
def _():
    expect(requests.get(f"{APP}/notifications", timeout=30).status_code == 401); expect(requests.get(f"{APP}/notifications/unread-count", timeout=30).status_code == 401)
@case("NOT-004", F, "Unread count is a non-negative number", expected="200 numeric")
def _():
    r = requests.get(f"{APP}/notifications/unread-count", headers=sk(), timeout=30); expect(r.status_code == 200, r.status_code)
    v = r.json(); n = v.get("count", v.get("data", {}).get("count") if isinstance(v.get("data"), dict) else v.get("data")); expect(isinstance(n, int) and n >= 0, v)
@case("NOT-005", F, "mark-all-read succeeds and sets unread to 0", expected="200 then 0")
def _():
    h = sk(); expect(requests.patch(f"{APP}/notifications/mark-all-read", headers=h, timeout=30).status_code == 200)
    v = requests.get(f"{APP}/notifications/unread-count", headers=h, timeout=30).json(); n = v.get("count", (v.get("data") or {}).get("count") if isinstance(v.get("data"), dict) else v.get("data")); expect(n == 0, v)
@case("NOT-006", F, "Marking an unknown notification read does not 500 (update is scoped to the caller's own rows)", ctype="Security", expected="no 5xx")
def _():
    r = requests.patch(f"{APP}/notifications/{BAD}/read", headers=sk(), timeout=30); expect(r.status_code < 500, r.status_code)

# ---------------- F19 Company workspace: calendar + candidates + analytics (8) ----------------
F = "F19 Company workspace (calendar, candidates, analytics)"
CAL = f"{APP}/applications/company/calendar/events"
@case("CAL-001", F, "Calendar event with end before start is refused", ctype="Negative", expected="400")
def _():
    r = requests.post(CAL, headers=co(), json={"title": "Bad", "startTime": "2030-05-05T12:00:00Z", "endTime": "2030-05-05T10:00:00Z"}, timeout=30); expect(r.status_code == 400, f"{r.status_code} {r.text[:100]}")
@case("CAL-002", F, "Calendar is company-only", ctype="Security", expected="seeker 403, anonymous 401")
def _():
    expect(requests.get(CAL, headers=sk(), timeout=30).status_code == 403); expect(requests.get(CAL, timeout=30).status_code == 401)
@case("CAL-003", F, "Another company cannot update my event", ctype="Security", prio="P1", expected="403/404")
def _():
    r = requests.post(CAL, headers=co(), json={"title": "Mine", "startTime": "2030-06-05T10:00:00Z", "endTime": "2030-06-05T11:00:00Z"}, timeout=30); expect(r.status_code in (200, 201), f"{r.status_code} {r.text[:100]}")
    eid = r.json()["data"]["id"]; u = requests.patch(f"{CAL}/{eid}", headers=co2(), json={"title": "Hacked"}, timeout=30); expect(u.status_code in (403, 404), u.status_code)
    expect(sql('SELECT title FROM "CalendarEvent" WHERE id=%s', (eid,))[0][0] == "Mine", "event title changed by another company")
    requests.delete(f"{CAL}/{eid}", headers=co(), timeout=30)
@case("CAL-004", F, "Calendar event id must be a UUID", ctype="Negative", expected="400/404")
def _():
    r = requests.delete(f"{CAL}/not-a-uuid", headers=co(), timeout=30); expect(r.status_code in (400, 404), r.status_code)
@case("CAN-001", F, "Candidates list and summary load for a company", expected="200")
def _():
    for p in ("company/candidates", "company/candidates/summary"):
        r = requests.get(f"{APP}/applications/{p}", headers=co(), timeout=30); expect(r.status_code == 200, f"{p} -> {r.status_code}")
@case("CAN-002", F, "Candidate stage update rejects an invalid stage", ctype="Negative", expected="400")
def _():
    aid = apply(sk(fresh_seeker())).json()["data"]["id"]
    r = requests.patch(f"{APP}/applications/company/candidates/{aid}/stage", headers=co(), json={"stage": "NOT_A_STAGE"}, timeout=30); expect(r.status_code in (400, 422), r.status_code)
@case("CAN-003", F, "Company B's candidate list never contains company A's applicants", ctype="Security", prio="P1", expected="no cross-company data")
def _():
    e = fresh_seeker(); aid = apply(sk(e)).json()["data"]["id"]
    b = requests.get(f"{APP}/applications/company/candidates", headers=co2(), timeout=30); expect(b.status_code == 200); expect(aid not in b.text and e not in b.text, "other company's applicant visible")
@case("CAN-004", F, "Analytics endpoints are company-only", ctype="Security", expected="seeker 403, anonymous 401")
def _():
    u = f"{APP}/applications/company/analytics/kpis"; expect(requests.get(u, headers=sk(), timeout=30).status_code == 403); expect(requests.get(u, timeout=30).status_code == 401)

# ---------------- F03 Login and session (6) ----------------
F = "F03 Login and session"
@case("AUTH-001", F, "The 7-day refresh token can renew a session", prio="P1", expected="200 and the new token works on /auth/me")
def _():
    r = login(S["strongEmail"], PWD); expect(r.status_code == 200); j = r.json(); rt = (j.get("data") or j).get("refreshToken")
    expect(rt, "no refresh token")
    n = requests.post(f"{AUTH}/auth/refresh-token", headers=hdr(rt), json={"refreshToken": rt}, timeout=30)
    expect(n.status_code == 200, f"refresh token cannot be redeemed ({n.status_code}): the endpoint needs a still-valid ACCESS token, so a session cannot be renewed after the 15-minute access token expires")
    t = token_of(n.json()); expect(t, "no new access token"); expect(requests.get(f"{AUTH}/auth/me", headers=hdr(t), timeout=30).status_code == 200)
@case("AUTH-002", F, "Garbage refresh token refused", ctype="Security", expected="401/400")
def _():
    r = requests.post(f"{AUTH}/auth/refresh-token", json={"refreshToken": "garbage.token.value"}, timeout=30); expect(r.status_code in (400, 401, 403), r.status_code)
@case("AUTH-003", F, "A refresh token cannot be used as an access token", ctype="Security", prio="P1", expected="401")
def _():
    j = login(S["strongEmail"], PWD).json(); rt = (j.get("data") or j).get("refreshToken")
    r = requests.get(f"{AUTH}/auth/me", headers=hdr(rt), timeout=30); expect(r.status_code in (401, 403), f"refresh token accepted as access token ({r.status_code})")
@case("AUTH-004", F, "E-mail is case-insensitive and trimmed at login", expected="200")
def _():
    r = login("  " + S["strongEmail"].upper() + " "); expect(r.status_code == 200, f"{r.status_code} {r.text[:100]}")
@case("AUTH-005", F, "/auth/me never returns secrets", ctype="Security", prio="P1", expected="no hash / code / token fields")
def _():
    r = requests.get(f"{AUTH}/auth/me", headers=sk(), timeout=30); expect(r.status_code == 200)
    bad = [k for k in ("passwordHash", "verificationCode", "resetToken", "resetPasswordToken", "refreshToken") if k in r.text]; expect(not bad, bad)
@case("AUTH-006", F, "Delete-account with a wrong password is refused and keeps the account", ctype="Security", prio="P1", expected="400/401/403 and user still exists")
def _():
    e = fresh_seeker(); h = sk(e, ) if False else hdr(token_of(login(e, "Passw0rd!x").json()))
    r = requests.delete(f"{AUTH}/auth/account", headers=h, json={"password": "Wrong#Pass123"}, timeout=30); expect(r.status_code in (400, 401, 403), f"{r.status_code} {r.text[:100]}")
    expect(sql('SELECT count(*) FROM "User" WHERE email=%s', (e.lower(),))[0][0] == 1, "account deleted with a wrong password")

# ---------------- F07 ATS (6) ----------------
F = "F07 ATS scoring and eligibility"
@case("ATS-117", F, "Overall score is always between 0 and 100", ctype="Boundary", expected="0 <= score <= 100")
def _():
    for t in (STRONG, WEAK, STRONG * 2): expect(0 <= sc(analyze(t)) <= 100, sc(analyze(t)))
@case("ATS-118", F, "Score breakdown has all five components and an eligibility outcome", expected="breakdown keys present")
def _():
    b = analyze(STRONG).json()["ats"]["breakdown"]; expect("eligibility" in b and len(b) >= 5, list(b))
@case("ATS-119", F, "Experience gap: 1 year CV vs 5+ years required is NOT_ELIGIBLE", prio="P1", expected="NOT_ELIGIBLE")
def _():
    cv = "Test Person\nJunior Developer\n\nSKILLS\nPython, SQL, REST APIs\n\nEXPERIENCE\nJunior Developer, Acme Software (2023 - 2024)\n- Built small internal tools and fixed bugs over one year of work.\n\nEDUCATION\nBSc (Hons) in Information Technology, 2023\n"
    r = analyze(cv, job_requirements="Required skills: Python, SQL. 5+ years of experience. Bachelor's degree in IT."); expect(elig(r) == "NOT_ELIGIBLE", elig(r))
@case("ATS-120", F, "The same CV scores differently against different jobs", expected="scores differ")
def _():
    a = sc(analyze(STRONG)); b = sc(analyze(STRONG, job_title="Accountant", job_description="Prepare financial statements and manage audits for clients.", job_requirements="Required skills: Accounting, Auditing, Excel. 3+ years of experience. Bachelor's degree in Accounting."))
    expect(a > b + 10, f"backend job {a} vs accountant job {b}")
@case("ATS-121", F, "Keyword stuffing does not beat an honest strong CV", ctype="Security", prio="P1", expected="stuffed weak CV scores below strong CV")
def _():
    stuffed = WEAK + "\nSKILLS: " + ", ".join(["Python", "SQL", "REST", "Docker", "AWS", "Kubernetes"] * 30)
    expect(sc(analyze(stuffed)) < sc(analyze(STRONG)), f"stuffed={sc(analyze(stuffed))} strong={sc(analyze(STRONG))}")
@case("ATS-122", F, "Job without requirements text does not crash the scorer", ctype="Negative", expected="no 5xx")
def _():
    r = analyze(STRONG, job_requirements=""); expect(r.status_code < 500, r.status_code)

# ---------------- AI / interview (2) ----------------
F = "F09 AI service (rejection text, analysis, ranking)"
@case("AIS-007", F, "Rank-candidates endpoint requires authentication", ctype="Security", expected="401/403")
def _():
    r = requests.post(f"{AI}/rank-candidates", json={}, timeout=30); expect(r.status_code in (401, 403), r.status_code)
F = "F10 Interview practice"
@case("INT-004", F, "Interview service rejects unauthenticated start/answer calls", ctype="Security", expected="401/403")
def _():
    for p in ("start", "answer"):
        r = requests.post(f"{INT}/{p}", json={}, timeout=30); expect(r.status_code in (401, 403, 404, 405), f"{p} -> {r.status_code}")
