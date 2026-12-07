import time, requests
from harness import *

S = {}  # shared state filled by run_all (seed ids)


def reg_seeker(**o):
    d = dict(email=uniq("s"), password="Passw0rd!x", confirmPassword="Passw0rd!x", fullName="Test Seeker")
    d.update(o)
    return requests.post(f"{AUTH}/auth/register/seeker", json=d, timeout=30)


def reg_company(**o):
    d = dict(email=uniq("c"), password="Passw0rd!x", confirmPassword="Passw0rd!x", companyName="Test Co Ltd")
    d.update(o)
    return requests.post(f"{AUTH}/auth/register/company", json=d, timeout=30)


F = "F01 Registration"
@case("REG-001", F, "Seeker registers with valid data", prio="P1", expected="201 and account created (unverified)")
def _():
    r = reg_seeker(); expect(r.status_code == 201, f"{r.status_code} {r.text[:150]}")

@case("REG-002", F, "Company registers with valid data", prio="P1", expected="201")
def _():
    r = reg_company(); expect(r.status_code == 201, f"{r.status_code} {r.text[:150]}")

@case("REG-003", F, "Duplicate e-mail is refused", prio="P1", expected="409")
def _():
    e = uniq("dup"); expect(reg_seeker(email=e).status_code == 201)
    r = reg_seeker(email=e); expect(r.status_code == 409, r.status_code)

@case("REG-004", F, "Duplicate e-mail differing only by letter case is refused", ctype="Negative", expected="409 (e-mail normalised to lower case)")
def _():
    e = uniq("case"); expect(reg_seeker(email=e).status_code == 201)
    r = reg_seeker(email=e.upper()); expect(r.status_code == 409, r.status_code)

for i, (bad, why) in enumerate([("not-an-email", "no @"), ("a@b", "no TLD"), ("", "empty"), ("x" * 250 + "@example.test", "254+ chars")], 5):
    def mk(bad=bad):
        def t():
            r = reg_seeker(email=bad); expect(r.status_code == 400, f"{r.status_code} {r.text[:100]}")
        return t
    case(f"REG-{i:03d}", F, f"Invalid e-mail rejected ({why})", ctype="Negative", expected="400")(mk())

for i, (pw, why) in enumerate([("short1", "7 chars"), ("allletters", "no digit"), ("12345678", "no letter"), ("a1" + "x" * 80, ">72 chars")], 9):
    def mk(pw=pw):
        def t():
            r = reg_seeker(password=pw, confirmPassword=pw); expect(r.status_code == 400, f"{r.status_code} {r.text[:100]}")
        return t
    case(f"REG-{i:03d}", F, f"Weak/invalid password rejected ({why})", ctype="Negative", prio="P1", expected="400")(mk())

@case("REG-013", F, "Password boundary: exactly 8 chars with letter+digit is accepted", ctype="Boundary", expected="201")
def _():
    r = reg_seeker(password="abcdefg1", confirmPassword="abcdefg1"); expect(r.status_code == 201, f"{r.status_code} {r.text[:100]}")

@case("REG-014", F, "Password and confirmation mismatch rejected", ctype="Negative", expected="400")
def _():
    r = reg_seeker(confirmPassword="Different1x"); expect(r.status_code == 400, r.status_code)

for i, (nm, why) in enumerate([("A", "1 char"), ("John123", "digits"), ("<script>alert(1)</script>", "HTML"), ("J" * 81, "81 chars")], 15):
    def mk(nm=nm):
        def t():
            r = reg_seeker(fullName=nm); expect(r.status_code == 400, f"{r.status_code} {r.text[:100]}")
        return t
    case(f"REG-{i:03d}", F, f"Invalid full name rejected ({why})", ctype="Negative", expected="400")(mk())

@case("REG-019", F, "Unicode (Sinhala/Tamil) full name is accepted", ctype="Boundary", expected="201")
def _():
    r = reg_seeker(fullName="සුනිල් පෙරේරා"); expect(r.status_code == 201, f"{r.status_code} {r.text[:100]}")

@case("REG-020", F, "Invalid phone rejected", ctype="Negative", expected="400")
def _():
    expect(reg_seeker(phone="abc").status_code == 400); expect(reg_seeker(phone="123").status_code == 400)

@case("REG-021", F, "Company name with only symbols rejected", ctype="Negative", expected="400")
def _():
    r = reg_company(companyName="@@@@"); expect(r.status_code == 400, r.status_code)

@case("REG-022", F, "Company website must be http(s)", ctype="Negative", expected="400 for javascript:, 201 for https")
def _():
    expect(reg_company(website="javascript:alert(1)").status_code == 400)
    expect(reg_company(website="https://example.test").status_code == 201)

@case("REG-023", F, "SQL-injection style e-mail/name does not cause a 5xx", ctype="Security", prio="P1", expected="400, never 500")
def _():
    r = reg_seeker(email="a'; DROP TABLE \"User\";--@example.test"); expect(r.status_code < 500, r.status_code)
    r = reg_seeker(fullName="Robert'); DROP TABLE Students;--"); expect(r.status_code < 500, r.status_code)

@case("REG-024", F, "Mass-assignment: role/isEmailVerified in body is ignored", ctype="Security", prio="P1", expected="Account is SEEKER and unverified")
def _():
    e = uniq("mass")
    r = reg_seeker(email=e, role="ADMIN", isEmailVerified=True); expect(r.status_code in (201, 400), r.status_code)
    if r.status_code == 201:
        row = sql('SELECT role,"isEmailVerified" FROM "User" WHERE email=%s', (e.lower(),))
        expect(row and row[0][0] == "SEEKER" and row[0][1] is False, f"{row}")

F = "F02 Email verification"
@case("VER-001", F, "Login before verifying e-mail is refused", prio="P1", expected="401/403")
def _():
    e = uniq("unv"); reg_seeker(email=e)
    r = login(e, "Passw0rd!x"); expect(r.status_code in (401, 403), f"{r.status_code} {r.text[:120]}")

@case("VER-002", F, "Correct 6-digit code verifies the account and login works", prio="P1", expected="verify 200, then login 200 with token")
def _():
    e = uniq("ver"); reg_seeker(email=e)
    code = sql('SELECT "verificationCode" FROM "User" WHERE email=%s', (e.lower(),))[0][0]
    expect(code, "no verification code stored")
    r = requests.post(f"{AUTH}/auth/verify-email", json={"email": e, "code": code}, timeout=30)
    expect(r.status_code == 200, f"verify {r.status_code} {r.text[:120]}")
    r = login(e, "Passw0rd!x"); expect(r.status_code == 200 and token_of(r.json()), f"login {r.status_code} {r.text[:120]}")

@case("VER-003", F, "Wrong code is refused", ctype="Negative", expected="400/401")
def _():
    e = uniq("badc"); reg_seeker(email=e)
    r = requests.post(f"{AUTH}/auth/verify-email", json={"email": e, "code": "000000"}, timeout=30)
    expect(r.status_code in (400, 401, 422), r.status_code)

@case("VER-004", F, "Non 6-digit code format rejected", ctype="Negative", expected="400")
def _():
    r = requests.post(f"{AUTH}/auth/verify-email", json={"email": "x@example.test", "code": "12ab"}, timeout=30); expect(r.status_code == 400, r.status_code)

@case("VER-005", F, "Expired code is refused", ctype="Negative", expected="400/401/410")
def _():
    e = uniq("exp"); reg_seeker(email=e)
    code = sql('SELECT "verificationCode" FROM "User" WHERE email=%s', (e.lower(),))[0][0]
    sql('UPDATE "User" SET "verificationExpiresAt"=now()-interval \'1 hour\' WHERE email=%s', (e.lower(),))
    r = requests.post(f"{AUTH}/auth/verify-email", json={"email": e, "code": code}, timeout=30)
    expect(r.status_code in (400, 401, 410), f"{r.status_code} {r.text[:100]}")

@case("VER-006", F, "Resend verification for unknown e-mail does not reveal account existence", ctype="Security", expected="same generic response (no 404 vs 200 difference)")
def _():
    a = requests.post(f"{AUTH}/auth/resend-verification", json={"email": uniq("nobody")}, timeout=30)
    e = uniq("known"); reg_seeker(email=e)
    b = requests.post(f"{AUTH}/auth/resend-verification", json={"email": e}, timeout=30)
    expect(a.status_code == b.status_code, f"unknown={a.status_code} known={b.status_code}")

F = "F03 Login and session"
def _seeded(role="seeker"):
    return {"seeker": S["strongEmail"], "company": S["companyEmail"]}[role]

@case("LOG-001", F, "Seeker logs in with valid credentials", prio="P1", expected="200 + access token")
def _():
    r = login(S["strongEmail"]); expect(r.status_code == 200 and token_of(r.json()), f"{r.status_code} {r.text[:120]}")

@case("LOG-002", F, "Company logs in with valid credentials", prio="P1", expected="200 + token")
def _():
    r = login(S["companyEmail"]); expect(r.status_code == 200 and token_of(r.json()), r.status_code)

@case("LOG-003", F, "Wrong password refused with a generic message", prio="P1", ctype="Negative", expected="401, message does not say which field was wrong")
def _():
    r = login(S["strongEmail"], "Wrong#Pass1"); expect(r.status_code == 401, r.status_code)

@case("LOG-004", F, "Unknown e-mail and wrong password give the same response (no user enumeration)", ctype="Security", prio="P1", expected="Same status and message")
def _():
    a = login(uniq("ghost"), "Wrong#Pass1"); b = login(S["strongEmail"], "Wrong#Pass1")
    expect(a.status_code == b.status_code, f"{a.status_code} vs {b.status_code}")
    expect(a.json().get("message") == b.json().get("message"), f"{a.json().get('message')} vs {b.json().get('message')}")

@case("LOG-005", F, "Empty body / missing password rejected", ctype="Negative", expected="400")
def _():
    expect(requests.post(f"{AUTH}/auth/login", json={}, timeout=30).status_code == 400)
    expect(requests.post(f"{AUTH}/auth/login", json={"email": S["strongEmail"]}, timeout=30).status_code == 400)

@case("LOG-006", F, "SQL injection in login fields does not authenticate", ctype="Security", prio="P1", expected="400/401, never 200/500")
def _():
    for e, p in [("' OR '1'='1@example.test", "x"), (S["strongEmail"], "' OR '1'='1")]:
        r = login(e, p); expect(r.status_code in (400, 401), f"{r.status_code}")

@case("LOG-007", F, "Repeated wrong passwords are throttled (5 failures -> LOGIN_LOCKED 429)", ctype="Security", prio="P1", expected="429 LOGIN_LOCKED within 7 failed attempts; correct password also blocked while locked")
def _():
    e = uniq("lock"); reg_seeker(email=e)
    sql('UPDATE "User" SET "isEmailVerified"=true WHERE email=%s', (e.lower(),))
    codes = [login(e, f"Wrong#Pass{i}").status_code for i in range(7)]
    expect(429 in codes, f"no throttle after 7 failures: {codes}")
    expect(login(e, "Passw0rd!x").status_code == 429, "correct password accepted while the lock is active (or lock not applied)")

@case("LOG-008", F, "/auth/me returns the logged-in user", expected="200 with matching e-mail")
def _():
    t = token_of(login(S["strongEmail"]).json()); r = requests.get(f"{AUTH}/auth/me", headers=hdr(t), timeout=30)
    expect(r.status_code == 200 and S["strongEmail"] in r.text, r.status_code)

@case("LOG-009", F, "Protected endpoint without token is refused", ctype="Security", prio="P1", expected="401")
def _():
    expect(requests.get(f"{AUTH}/auth/me", timeout=30).status_code == 401)

@case("LOG-010", F, "Tampered / garbage / 'alg:none' JWT is refused", ctype="Security", prio="P1", expected="401")
def _():
    import base64, json as j
    t = token_of(login(S["strongEmail"]).json()); h, p, s = t.split(".")
    none = base64.urlsafe_b64encode(j.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    for bad in [t[:-3] + "abc", "garbage", f"{none}.{p}.", f"{h}.{p}.", t + "x"]:
        r = requests.get(f"{AUTH}/auth/me", headers=hdr(bad), timeout=30); expect(r.status_code == 401, f"{bad[:20]} -> {r.status_code}")

@case("LOG-011", F, "Expired token is refused", ctype="Security", expected="401", steps="Sign a token with a past exp using the wrong secret")
def _():
    raise Blocked("Needs the JWT secret to forge a validly signed expired token; wrong-secret forgery is covered by LOG-010")

@case("LOG-012", F, "Server-side logout / token revocation for seekers and companies", prio="P3", expected="Logout endpoint invalidates the token (or limitation documented)")
def _():
    t = tok(S["strongEmail"])
    r = requests.post(f"{AUTH}/auth/logout", headers=hdr(t), timeout=30)
    expect(r.status_code in (200, 204), f"no server-side logout for seekers/companies (HTTP {r.status_code}): logout only clears the browser copy; token stays valid until it expires (15 min access / 7 d refresh)")

@case("LOG-013", F, "Suspended account cannot log in", ctype="Security", prio="P1", expected="403")
def _():
    e = uniq("susp"); reg_seeker(email=e)
    sql('UPDATE "User" SET "isEmailVerified"=true, status=\'DISABLED\' WHERE email=%s', (e.lower(),))
    r = login(e, "Passw0rd!x"); expect(r.status_code in (401, 403), f"{r.status_code} {r.text[:100]}")

@case("LOG-014", F, "Login response never contains the password hash", ctype="Security", prio="P1", expected="no passwordHash/verificationCode/resetToken in any auth response")
def _():
    r = login(S["strongEmail"]); t = r.text.lower()
    expect("passwordhash" not in t and "verificationcode" not in t and "resettoken" not in t, "sensitive field leaked in login")
    m = requests.get(f"{AUTH}/auth/me", headers=hdr(token_of(r.json())), timeout=30).text.lower()
    expect("passwordhash" not in m and "verificationcode" not in m and "resettoken" not in m, "sensitive field leaked in /me")

@case("LOG-015", F, "Rate limit on login endpoint", ctype="Security", expected="429 after many rapid attempts", steps="QA stack raises the limit to 1000 for testing, so this is verified in the dev configuration review")
def _():
    raise Blocked("QA stack sets AUTH_RATE_LIMIT_MAX=1000 so other tests are not throttled; the account-lock control is tested in LOG-007")

F = "F04 Password reset and change"
@case("PWD-001", F, "Forgot-password for unknown e-mail gives the same response as a known one", ctype="Security", prio="P1", expected="same status")
def _():
    a = requests.post(f"{AUTH}/auth/forgot-password", json={"email": uniq("ghost")}, timeout=30)
    b = requests.post(f"{AUTH}/auth/forgot-password", json={"email": S["strongEmail"]}, timeout=30)
    expect(a.status_code == b.status_code, f"{a.status_code} vs {b.status_code}")

@case("PWD-002", F, "Reset with valid token sets a new password and old one stops working", prio="P1", expected="200; old pwd 401; new pwd 200")
def _():
    e = uniq("rst"); reg_seeker(email=e); sql('UPDATE "User" SET "isEmailVerified"=true WHERE email=%s', (e.lower(),))
    requests.post(f"{AUTH}/auth/forgot-password", json={"email": e}, timeout=30)
    tok = sql('SELECT "resetToken" FROM "User" WHERE email=%s', (e.lower(),))[0][0]
    expect(tok, "no reset token stored")
    r = requests.post(f"{AUTH}/auth/reset-password", json={"token": tok, "newPassword": "Newpass12x"}, timeout=30)
    expect(r.status_code == 200, f"{r.status_code} {r.text[:100]}")
    expect(login(e, "Passw0rd!x").status_code == 401, "old password still works")
    expect(login(e, "Newpass12x").status_code == 200, "new password does not work")

@case("PWD-003", F, "Reset token is single-use", ctype="Security", prio="P1", expected="second use refused")
def _():
    e = uniq("rst1"); reg_seeker(email=e); sql('UPDATE "User" SET "isEmailVerified"=true WHERE email=%s', (e.lower(),))
    requests.post(f"{AUTH}/auth/forgot-password", json={"email": e}, timeout=30)
    tok = sql('SELECT "resetToken" FROM "User" WHERE email=%s', (e.lower(),))[0][0]
    expect(requests.post(f"{AUTH}/auth/reset-password", json={"token": tok, "newPassword": "Newpass12x"}, timeout=30).status_code == 200)
    r = requests.post(f"{AUTH}/auth/reset-password", json={"token": tok, "newPassword": "Another12x"}, timeout=30)
    expect(r.status_code in (400, 401, 410), f"token reusable: {r.status_code}")

@case("PWD-004", F, "Expired reset token refused", ctype="Negative", expected="400/401/410")
def _():
    e = uniq("rst2"); reg_seeker(email=e); sql('UPDATE "User" SET "isEmailVerified"=true WHERE email=%s', (e.lower(),))
    requests.post(f"{AUTH}/auth/forgot-password", json={"email": e}, timeout=30)
    tok = sql('SELECT "resetToken" FROM "User" WHERE email=%s', (e.lower(),))[0][0]
    sql('UPDATE "User" SET "resetTokenExpiresAt"=now()-interval \'1 hour\' WHERE email=%s', (e.lower(),))
    r = requests.post(f"{AUTH}/auth/reset-password", json={"token": tok, "newPassword": "Newpass12x"}, timeout=30)
    expect(r.status_code in (400, 401, 410), r.status_code)

@case("PWD-005", F, "Reset with weak new password refused", ctype="Negative", expected="400")
def _():
    r = requests.post(f"{AUTH}/auth/reset-password", json={"token": "x" * 20, "newPassword": "short"}, timeout=30); expect(r.status_code == 400, r.status_code)

@case("PWD-006", F, "Logged-in seeker/company can change their password (needs current password)", prio="P2", expected="Endpoint exists; wrong current password refused; correct one accepted")
def _():
    e = uniq("chg"); reg_seeker(email=e); sql('UPDATE "User" SET "isEmailVerified"=true WHERE email=%s', (e.lower(),))
    t = tok(e, "Passw0rd!x")
    r = requests.post(f"{AUTH}/auth/change-password", headers=hdr(t), json={"currentPassword": "Nope#Nope1", "newPassword": "Newpass12x"}, timeout=30)
    expect(r.status_code != 404, "change-password is not implemented for seekers/companies (only the admin portal has it); the only way is the e-mail reset flow")
    expect(r.status_code in (400, 401, 403), f"wrong current password not refused: {r.status_code}")

@case("LOG-016", F, "Access token is short-lived (<= 30 min) and a refresh token is issued", ctype="Security", prio="P2", expected="exp - iat <= 1800 s")
def _():
    import base64, json as j
    r = login(S["strongEmail"]); t = token_of(r.json()); p = t.split(".")[1]; p += "=" * (-len(p) % 4)
    d = j.loads(base64.urlsafe_b64decode(p)); expect(d["exp"] - d["iat"] <= 1800, f"lifetime {d['exp'] - d['iat']}s")
    expect("refresh" in r.text.lower(), "no refresh token in login response")
