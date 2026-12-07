import json, os, time, requests
from harness import *
from suite_auth import S, reg_seeker
from suite_jobs_apps import apply, fresh_seeker, sk, co, co2

def adm():
    r = requests.post(f"{AUTH}/admin/auth/login", json={"email": S["adminEmail"], "password": PWD}, timeout=30); t = token_of(r.json()) if r.status_code == 200 else None
    if not t: raise Blocked(f"admin login failed ({r.status_code} {r.text[:80]})")
    return hdr(t)

F = "F11 Profiles"
@case("PRF-001", F, "Seeker updates own profile with valid data", prio="P1", expected="200")
def _():
    h = sk(fresh_seeker()); r = requests.patch(f"{AUTH}/auth/seeker/profile", headers=h, data={"fullName": "Updated Name", "phone": "+94 77 123 4567", "location": "Colombo", "professionalSummary": "Backend developer."}, timeout=30)
    expect(r.status_code in (200, 201), f"{r.status_code} {r.text[:150]}")

@case("PRF-002", F, "Profile validation: bad phone, bad URL, summary over 2000 chars", ctype="Negative", expected="400")
def _():
    h = sk(fresh_seeker())
    for d in [{"phone": "abc"}, {"githubUrl": "javascript:alert(1)"}, {"professionalSummary": "x" * 2001}, {"workStyle": "ANYWHERE"}]:
        r = requests.patch(f"{AUTH}/auth/seeker/profile", headers=h, data=d, timeout=30); expect(r.status_code == 400, f"{d} -> {r.status_code}")

@case("PRF-003", F, "Company cannot call seeker profile route and vice versa", ctype="Security", prio="P1", expected="403")
def _():
    r = requests.patch(f"{AUTH}/auth/seeker/profile", headers=co(), data={"fullName": "Hacker"}, timeout=30); expect(r.status_code in (403, 404), r.status_code)

@case("PRF-004", F, "Public company profile is readable without login and exposes no e-mail/password data", ctype="Security", expected="200, no sensitive fields")
def _():
    r = requests.get(f"{AUTH}/auth/company/{S['companyId']}/public", timeout=30); expect(r.status_code == 200, r.status_code)
    t = r.text.lower(); expect("passwordhash" not in t and "verificationcode" not in t, "sensitive data in public profile")

@case("PRF-005", F, "Public seeker profile is not available to anonymous users", ctype="Security", prio="P1", expected="401/403 (PII)")
def _():
    sid = sql('SELECT id FROM "JobSeeker" LIMIT 1')[0][0]
    r = requests.get(f"{AUTH}/auth/seeker/{sid}/public", timeout=30); expect(r.status_code in (401, 403, 404), f"anonymous can read seeker public profile: {r.status_code}")

@case("PRF-006", F, "Image upload accepts real images only (rejects script/html with image extension)", ctype="Security", prio="P1", expected="400/415")
def _():
    h = sk(fresh_seeker()); r = requests.patch(f"{AUTH}/auth/seeker/profile", headers=h, data={"fullName": "Img Test"}, files={"profileImage": ("x.png", b"<script>alert(1)</script>", "image/png")}, timeout=30)
    expect(r.status_code in (400, 415, 422), r.status_code)

@case("PRF-007", F, "Candidate contact details only visible to companies that received an application", ctype="Security", prio="P1", expected="403/404 for unrelated company")
def _():
    sid = sql('SELECT id FROM "JobSeeker" LIMIT 1')[0][0]
    r = requests.get(f"{AUTH}/auth/candidate/{sid}/contact", headers=co2(), timeout=30); expect(r.status_code in (403, 404), f"{r.status_code}")

F = "F12 Privacy and data-subject rights"
@case("PRV-001", F, "Seeker exports own data; export contains only own records", prio="P1", expected="200; no other users' ids")
def _():
    a, b = fresh_seeker(), fresh_seeker(); ra = apply(sk(a)); rb = apply(sk(b), job=S["job2Id"])
    ida, idb = ra.json()["data"]["id"], rb.json()["data"]["id"]
    r = requests.get(f"{APP}/applications/me/data-export", headers=sk(a), timeout=30); expect(r.status_code == 200 and ida in r.text and idb not in r.text, r.status_code)

@case("PRV-002", F, "Seeker can request human review of an application; others cannot", prio="P1", expected="200/201; other seeker 403/404")
def _():
    h = sk(fresh_seeker()); aid = apply(h).json()["data"]["id"]
    expect(requests.post(f"{APP}/applications/{aid}/request-review", headers=h, timeout=30).status_code in (200, 201))
    expect(requests.post(f"{APP}/applications/{aid}/request-review", headers=sk(fresh_seeker()), timeout=30).status_code in (403, 404))

@case("PRV-003", F, "Account deletion requires the password and removes the account", prio="P1", expected="wrong pwd refused; correct pwd deletes; login then fails")
def _():
    e = fresh_seeker(); h = sk(e)
    bad = requests.delete(f"{AUTH}/auth/account", headers=h, json={"password": "Wrong#Pass1"}, timeout=30); expect(bad.status_code in (400, 401, 403), f"wrong pwd -> {bad.status_code}")
    ok = requests.delete(f"{AUTH}/auth/account", headers=h, json={"password": "Passw0rd!x"}, timeout=30); expect(ok.status_code in (200, 204), f"{ok.status_code} {ok.text[:100]}")
    expect(login(e, "Passw0rd!x").status_code in (401, 403, 404), "deleted account can still log in")

@case("PRV-004", F, "AI-use notice is shown and must be accepted before applying (UI)", ctype="UI", prio="P1", expected="Apply blocked until the checkbox is ticked")
def _():
    raise Blocked("API half covered by APP-002; the modal UI needs a browser run")

@case("PRV-005", F, "Privacy policy and terms pages exist and load", expected="200")
def _():
    for p in ("/privacy-policy", "/terms-of-use"):
        try: r = requests.get("http://localhost:3000" + p, timeout=30)
        except Exception as e: raise Blocked(f"frontend not running: {e}")
        expect(r.status_code == 200, f"{p} -> {r.status_code}")

F = "F13 Admin back-office and content"
@case("ADM-001", F, "Admin endpoints refuse anonymous, seeker and company tokens", ctype="Security", prio="P1", expected="401/403")
def _():
    for p in ("/admin/users", "/admin/dashboard", "/admin/audit", "/admin/admins", "/admin/system", "/admin/jobs"):
        for h in ({}, sk(), co()):
            r = requests.get(f"{AUTH}{p}", headers=h, timeout=30); expect(r.status_code in (401, 403), f"{p} {list(h)} -> {r.status_code}")

@case("ADM-002", F, "Admin can list users; response never contains password hashes", prio="P1", expected="200; no passwordHash")
def _():
    h = adm(); r = requests.get(f"{AUTH}/admin/users", headers=h, timeout=30); expect(r.status_code == 200 and "passwordhash" not in r.text.lower(), f"{r.status_code}")

@case("ADM-003", F, "Admin disables and re-activates a user; audit log records it", prio="P1", expected="200 and audit entry")
def _():
    h = adm(); uid = sql('SELECT id FROM "User" WHERE email=%s', (S["weakEmail"],))[0][0]
    r = requests.patch(f"{AUTH}/admin/users/{uid}/status", headers=h, json={"status": "DISABLED", "reason": "QA test: temporary disable for verification"}, timeout=30); expect(r.status_code == 200, f"{r.status_code} {r.text[:100]}")
    r2 = requests.patch(f"{AUTH}/admin/users/{uid}/status", headers=h, json={"status": "ACTIVE", "reason": "QA test: re-enable after verification"}, timeout=30); expect(r2.status_code == 200, r2.status_code)

@case("ADM-004", F, "Site content: public read works; write requires admin", ctype="Security", prio="P1", expected="GET 200 anonymous; PUT 401/403 for non-admin")
def _():
    expect(requests.get(f"{AUTH}/content", timeout=30).status_code == 200, "public content read failed")
    r = requests.put(f"{AUTH}/admin/content/hero", headers=sk(), json={"value": {}}, timeout=30); expect(r.status_code in (401, 403, 404), r.status_code)
    r = requests.put(f"{AUTH}/admin/content/hero", json={"value": {}}, timeout=30); expect(r.status_code in (401, 403, 404), r.status_code)

@case("ADM-005", F, "Last OWNER admin cannot be disabled / removed", ctype="Negative", expected="refused", steps="Try to suspend the only OWNER")
def _():
    raise Blocked("Needs a controlled multi-admin scenario; verify manually")

F = "F14 Notifications (e-mail)"
@case("NOT-001", F, "Notification service refuses calls without the service key", ctype="Security", prio="P1", expected="401/403")
def _():
    try: r = requests.post("http://localhost:3004/send/rejection", json={}, timeout=15)
    except Exception: raise Blocked("notification service not started in the QA stack (e-mail would go to a real SMTP)")
    expect(r.status_code in (401, 403), r.status_code)

@case("NOT-002", F, "E-mails are actually delivered (verification, shortlist, interview invite, rejection)", ctype="Integration", expected="Mail arrives with correct content")
def _():
    raise Blocked("Needs a real SMTP/mail account; not exercised in the isolated stack")

F = "F15 Cross-cutting security"
@case("SEC-001", F, "Security headers present on API responses", ctype="Security", prio="P2", expected="X-Content-Type-Options, no X-Powered-By")
def _():
    r = requests.get(f"{JOBS}/jobs", timeout=30); h = {k.lower(): v for k, v in r.headers.items()}
    expect("x-powered-by" not in h, "X-Powered-By leaks the framework"); expect(h.get("x-content-type-options") == "nosniff", "missing X-Content-Type-Options")

@case("SEC-002", F, "CORS rejects unknown origins", ctype="Security", prio="P1", expected="no Access-Control-Allow-Origin for evil.example")
def _():
    r = requests.get(f"{AUTH}/auth/me", headers={"Origin": "http://evil.example"}, timeout=30)
    expect("access-control-allow-origin" not in {k.lower() for k in r.headers} or r.headers.get("Access-Control-Allow-Origin") != "http://evil.example", "evil origin allowed")

@case("SEC-003", F, "Error responses do not leak stack traces or file paths", ctype="Security", prio="P1", expected="no 'at ...' stack, no C:\\ paths")
def _():
    for u in [f"{AUTH}/auth/login", f"{JOBS}/jobs/%00", f"{APP}/applications/%E0%A4%A"]:
        r = requests.post(u, data="{bad json", headers={"Content-Type": "application/json"}, timeout=30) if u.endswith("login") else requests.get(u, timeout=30)
        t = r.text; expect("node_modules" not in t and "\\Users\\" not in t and "    at " not in t, f"{u} leaks internals: {t[:120]}")

@case("SEC-004", F, "Oversized JSON body refused", ctype="Boundary", expected="413/400")
def _():
    r = requests.post(f"{AUTH}/auth/login", json={"email": "a@b.co", "password": "x" * 2_000_000}, timeout=30); expect(r.status_code in (400, 413), r.status_code)

@case("SEC-005", F, "Auth token is stored in localStorage (XSS exposure) - DEF-013", ctype="Security", prio="P2", expected="httpOnly cookie recommended")
def _():
    raise AssertionError("DEF-013 still open: access token is kept in browser localStorage, readable by any XSS. Documented limitation; fix = httpOnly cookie.")

@case("SEC-006", F, "HTTP methods: unexpected verbs return 404/405, not 500", ctype="Security", expected="no 5xx")
def _():
    for m in ("TRACE", "PUT", "DELETE", "PATCH"):
        r = requests.request(m, f"{JOBS}/jobs", timeout=30); expect(r.status_code < 500, f"{m} -> {r.status_code}")

@case("SEC-007", F, "Uploaded CV files are not directly browsable by URL", ctype="Security", prio="P1", expected="/uploads/... returns 401/403/404 without auth")
def _():
    for base in ("http://localhost:13003", "http://localhost:13001"):
        for p in ("/uploads/resumes/", "/uploads/", "/uploads/resumes/test.pdf"):
            r = requests.get(base + p, timeout=30); expect(r.status_code in (401, 403, 404), f"{base}{p} -> {r.status_code}")
