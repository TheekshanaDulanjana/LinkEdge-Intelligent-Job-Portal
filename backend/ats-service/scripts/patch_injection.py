import io
B = r"D:\02. KDU\Final Year Project\LinkEdge\backend"

def rw(path, fn):
    s = io.open(path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    s0 = s.replace("\r\n", "\n")
    s2 = fn(s0)
    assert s2 != s0, path
    if crlf:
        s2 = s2.replace("\n", "\r\n")
    io.open(path, "w", encoding="utf-8", newline="").write(s2)

def sub(s, old, new):
    assert old in s, "anchor missing: " + old[:70]
    return s.replace(old, new, 1)

IMP = "from src.security.untrusted import scan as _scan, wrap as _wrap, UNTRUSTED_RULE\n"

# ---- interview agent
def f_iv(s):
    s = sub(s, "from src.models.state import InterviewState\n", "from src.models.state import InterviewState\n" + IMP)
    # question prompt: candidate profile derived from CV
    s = sub(s, 'CANDIDATE (derived from their CV and profile):\nLevel: {LEVEL_GUIDE.get(level, LEVEL_GUIDE["junior"])}\n{state.get("candidate_profile", "")[:1200]}',
               'CANDIDATE (derived from their CV and profile):\nLevel: {LEVEL_GUIDE.get(level, LEVEL_GUIDE["junior"])}\n{UNTRUSTED_RULE}\n{_wrap("cv_profile", state.get("candidate_profile", "")[:1200])}')
    # evaluator
    s = sub(s, '        qa_pairs += f"\\nQ{i}: {q}\\nA{i}: {answer_text}\\n"',
               '        qa_pairs += f"\\nQ{i}: {q}\\nA{i}: {_wrap(f\'answer_{i}\', answer_text)}\\n"\n        if _scan(answer_text):\n            sec_flags[i - 1] = [f["category"] for f in _scan(answer_text)]')
    s = sub(s, '    qa_pairs = ""\n', '    qa_pairs = ""\n    sec_flags = {}  # question index -> injection categories found in the answer\n')
    s = sub(s, 'Candidate background:\n{state.get("candidate_profile", "")[:800]}\n\nINTERVIEW TRANSCRIPT:',
               '{UNTRUSTED_RULE}\nCandidate background:\n{_wrap("cv_profile", state.get("candidate_profile", "")[:800])}\n\nINTERVIEW TRANSCRIPT:')
    s = sub(s, '            norm.append({\n                "question": q, "answer": a, "score": sc,\n                "feedback": tag + (str(ev.get("feedback", "")).strip() or "No feedback generated."),',
               '            flag = sec_flags.get(i)\n            note = (" [Integrity flag: the answer contains text that tries to instruct the scorer (" + ", ".join(flag) + "); a person should review this score.]") if flag else ""\n            norm.append({\n                "question": q, "answer": a, "score": sc,\n                "feedback": tag + (str(ev.get("feedback", "")).strip() or "No feedback generated.") + note,')
    return s
rw(B + r"\interview-service\src\agents\interview_agent.py", f_iv)

# ---- ai-service ranking agent + parsing agent
def f_rank(s):
    first = s.index("from ")
    s = s[:first] + IMP + s[first:]
    s = sub(s, "CANDIDATE CV:\n{cv_text[:2000]}\n", "CANDIDATE CV:\n{UNTRUSTED_RULE}\n{_wrap('cv', cv_text[:2000])}\n")
    return s
rw(B + r"\ai-service\src\agents\ranking_agent.py", f_rank)

def f_parse(s):
    first = s.index("from ")
    s = s[:first] + IMP + s[first:]
    s = sub(s, 'CV TEXT:\n{state["cv_text"]}\n', 'CV TEXT:\n{UNTRUSTED_RULE}\n{_wrap("cv", state["cv_text"])}\n')
    return s
rw(B + r"\ai-service\src\agents\parsing_agent.py", f_parse)
print("ok")
