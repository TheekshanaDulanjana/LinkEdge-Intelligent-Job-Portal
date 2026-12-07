import io
base = r"D:\02. KDU\Final Year Project\LinkEdge\backend\ats-service\src"

def rw(path, fn):
    s = io.open(path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    s2 = fn(s.replace("\r\n", "\n"))
    assert s2 != s.replace("\r\n", "\n"), path
    if crlf:
        s2 = s2.replace("\n", "\r\n")
    io.open(path, "w", encoding="utf-8", newline="").write(s2)

def f1(s):
    s = s.replace('''    "selected another candidate":            ("OTHER_CANDIDATE", "non_merit"),
}''', '''    "selected another candidate":            ("OTHER_CANDIDATE", "non_merit"),
    # wording used by the application-service dropdown
    "qualification mismatch":                 ("EDUCATION_GAP", "merit"),
    "overqualified for the role":             ("OVERQUALIFIED", "non_merit"),
    "cultural fit concerns":                  ("CULTURE_FIT", "non_merit"),
    "position filled internally":             ("FILLED_INTERNALLY", "non_merit"),
    "budget constraints":                     ("BUDGET", "non_merit"),
}''', 1)
    return s
rw(base + r"\matching\decision_audit.py", f1)

def f2(s):
    s = s.replace('breakdown=breakdown, weights=ats_engine.WEIGHTS, decision="rejected",',
                  'breakdown=breakdown, weights=ats_engine.WEIGHTS,\n        decision="rejected" if supported else "rejection_blocked",', 1)
    return s
rw(base + r"\routers\matching_router.py", f2)

def f3(s):
    s = s.replace('"experience_gap": breakdown.get("experience_gap"),', '"experience_gap": breakdown.get("experience_gap"),', 1)
    return s
print("ok")
