"""Tiny QA harness. A test is a function decorated with @case(...). Result = PASS / FAIL / BLOCKED / NOT RUN.
Every case carries its own metadata, so the Excel/report is generated from one source of truth."""
import json, os, re, time, traceback
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
AUTH = "http://localhost:13001/api/v1"
JOBS = "http://localhost:13002/api/v1"
APP = "http://localhost:13003/api/v1"
AI = "http://localhost:18002/api/v1/ai"
ATS = "http://localhost:18003/api/v1"
INT = "http://localhost:18004/api/v1"
KEY = os.environ.get("INTERNAL_SERVICE_KEY", "qa-internal-key-0123456789-abcdefghijklmnop")
PWD = "QaTest#2026-pass"
FIX = os.path.join(HERE, "..", "fixtures")

CASES = []      # metadata for every case (automated and manual)
RESULTS = {}    # id -> dict(status, detail, ms)


class Blocked(Exception):
    pass


def case(cid, feature, title, ctype="Functional", prio="P2", expected="", steps="", data=""):
    def deco(fn):
        CASES.append(dict(id=cid, feature=feature, title=title, type=ctype, priority=prio, steps=steps or title,
                          data=data, expected=expected, automated="Yes", fn=fn))
        return fn
    return deco


def manual(cid, feature, title, ctype="Functional", prio="P2", expected="", steps="", data="", reason="Needs a human / browser session; not automated in this run"):
    CASES.append(dict(id=cid, feature=feature, title=title, type=ctype, priority=prio, steps=steps or title,
                      data=data, expected=expected, automated="No", fn=None, reason=reason))


def expect(cond, msg=""):
    if not cond:
        raise AssertionError(msg)


def run_all(only=None):
    for c in CASES:
        if only and not c["id"].startswith(only):
            continue
        if c["id"] in globals().get('RESTART_BEFORE', ()):
            restart_auth()
        if c["id"] in globals().get('RESTART_JOB_BEFORE', ()):
            restart_job()
        if c["fn"] is None:
            RESULTS[c["id"]] = dict(status="NOT RUN", detail=c.get("reason", ""), ms=0)
            continue
        t = time.time()
        try:
            c["fn"]()
            RESULTS[c["id"]] = dict(status="PASS", detail="", ms=round((time.time() - t) * 1000))
        except Blocked as e:
            RESULTS[c["id"]] = dict(status="BLOCKED", detail=str(e)[:400], ms=round((time.time() - t) * 1000))
        except AssertionError as e:
            RESULTS[c["id"]] = dict(status="FAIL", detail=str(e)[:400], ms=round((time.time() - t) * 1000))
        except Exception as e:  # noqa
            RESULTS[c["id"]] = dict(status="FAIL", detail=("ERROR " + type(e).__name__ + ": " + str(e))[:400], ms=round((time.time() - t) * 1000))
        print(RESULTS[c["id"]]["status"], c["id"], c["title"][:70], "|", RESULTS[c["id"]]["detail"][:120])


def token_of(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("accessToken", "token") and isinstance(v, str):
                return v
            t = token_of(v)
            if t:
                return t
    return None


def hdr(t):
    return {"Authorization": f"Bearer {t}"}


def login(email, pwd=PWD):
    r = requests.post(f"{AUTH}/auth/login", json={"email": email, "password": pwd}, timeout=30)
    return r


def db():
    import psycopg2
    url = os.environ["QA_DB_URL"]
    assert url.split("?")[0].endswith("/jobportal_qa"), "refusing to touch a non-QA database"
    c = psycopg2.connect(url.split("?")[0]); c.autocommit = True
    return c


def sql(q, args=None):
    c = db(); cur = c.cursor(); cur.execute(q, args)
    try:
        return cur.fetchall()
    except Exception:
        return None
    finally:
        c.close()


def uniq(prefix="u"):
    return f"{prefix}.{int(time.time()*1000)%10**10}@example.test"


_TOK = {}
def tok(email, pwd=PWD):
    """Cached login (tokens live 15 min) so test setup does not exhaust the auth rate limiters."""
    k = (email, pwd); e = _TOK.get(k)
    if e and time.time() - e[1] < 600:
        return e[0]
    r = login(email, pwd); t = token_of(r.json()) if r.status_code == 200 else None
    if t: _TOK[k] = (t, time.time())
    return t


def _run_ps(script, label):
    """Run a restart script. Output goes to a temp file, not a pipe: the restarted service keeps the
    pipe handle open, so a pipe would never reach end-of-file and the call would time out."""
    import subprocess, tempfile
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as out:
        try:
            subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, script)],
                           stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=150)
        except subprocess.TimeoutExpired:
            print(f"  [{label}] timed out")
            return
        out.seek(0)
        print(f"  [{label}]", out.read().strip()[-40:])


def restart_job():
    _run_ps("restart_job.ps1", "restart job")


def restart_auth():
    _run_ps("restart_auth.ps1", "restart auth")
