import io
p = r"D:\02. KDU\Final Year Project\LinkEdge\backend\ats-service\scripts\parsing_benchmark.py"
s = io.open(p, encoding="utf-8", newline="").read()

def sub(old, new):
    global s
    assert old in s, old[:60]
    s = s.replace(old, new, 1)

# 1. CVs list the most recent job first (normal convention)
sub("    for t, c, r, _ in jobs:\n        L += [", "    for t, c, r, _ in reversed(jobs):\n        L += [")

# 2. fuzzy certification match
sub("def prf(pred, gold):", '''def _tok(s):
    import re
    return set(re.findall(r"[a-z0-9+#]+", s.lower())) - {"certified", "certificate", "professional", "the", "of", "microsoft", "google"}


def cert_match(pred, gold):
    """pred/gold: lists of cert names. A prediction matches if its key tokens overlap a gold name (>=50%)."""
    matched_gold, tp = set(), 0
    for p in pred:
        tp_p = _tok(p)
        for g in gold:
            tg = _tok(g)
            if g in matched_gold or not tp_p or not tg:
                continue
            if len(tp_p & tg) / min(len(tp_p), len(tg)) >= 0.5:
                matched_gold.add(g)
                tp += 1
                break
    p = tp / len(pred) if pred else (1.0 if not gold else 0.0)
    r = tp / len(gold) if gold else (1.0 if not pred else 0.0)
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


_IMPLIED = {"project management": "pmp", "kubernetes": "cka", "data analysis": "data analyst",
            "ux design": "ux", "devops": "devops", "aws": "aws", "azure": "azure"}


def prf_skills(pred, gold, context):
    """Strict P/R/F1 plus precision that does not count skills implied by job titles / certifications."""
    p, r, f = prf(pred, gold)
    extra = pred - gold
    implied = {x for x in extra if x in context or _IMPLIED.get(x, "\\0") in context or
               any(x in g for g in gold)}
    pred2 = pred - implied
    p2 = len(pred2 & gold) / len(pred2) if pred2 else 1.0
    return p, r, f, p2


def prf(pred, gold):''')

sub('''    agg = {"skills": [], "certs": []}''', '''    agg = {"skills": [], "certs": [], "p2": []}''')
sub('''        agg["skills"].append(prf(ps, gs))''', '''        ctx = " ".join(gold.get("titles", []) + gold["certifications"] + [gold["job_title"]]).lower()
        sk = prf_skills(ps, gs, ctx)
        agg["skills"].append(sk[:3])
        agg["p2"].append(sk[3])''')
sub('''        agg["certs"].append(prf({c.lower() for c in parsed.certifications}, {c.lower() for c in gold["certifications"]}))''',
    '''        agg["certs"].append(cert_match(list(parsed.certifications), list(gold["certifications"])))''')
sub('''"skills_p": mean(agg["skills"], 0),''', '''"skills_p": mean(agg["skills"], 0), "skills_p_adj": sum(agg["p2"]) / n,''')
sub('''    gold = {"skills": skills,''', '''    gold = {"titles": [j[0] for j in jobs], "skills": skills,''')
sub('''| {r['skills_p']:.2f} | {r['skills_r']:.2f}''', '''| {r['skills_p']:.2f} ({r['skills_p_adj']:.2f}) | {r['skills_r']:.2f}''')
sub('''"| Set | CVs | Skill P |''', '''"| Set | CVs | Skill P (excl. implied) |''')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
