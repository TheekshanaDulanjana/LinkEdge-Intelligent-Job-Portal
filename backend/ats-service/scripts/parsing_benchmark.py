"""
CV parsing accuracy benchmark (precision / recall / F1 per field).

Standard practice for information extraction (CoNLL / SemEval style): compare extracted
fields with a gold annotation and report P/R/F1 per field.

Two data sources:
  1. SYNTHETIC gold set  - CVs generated from known facts in several layouts, date formats and
     heading styles (seeded, reproducible). Measures the extractor under layout variation.
  2. REAL gold set (optional) - put anonymised CV text as data/benchmark/real/<id>.txt and the
     labels as data/benchmark/real/<id>.json:
       {"skills": [...], "experience_years": 3.5, "education_level": "bachelor",
        "certifications": [...], "job_title": "..."}
     This is the evidence that counts for the viva; synthetic numbers are an upper bound.

Run from backend/ats-service:
    venv\\Scripts\\python.exe scripts\\parsing_benchmark.py
Writes data/parsing_benchmark_report.md
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.extractors.resume_extractor import extract_resume_data   # noqa: E402
from src.normalizers.skill_normalizer import skill_normalizer     # noqa: E402

DATA = ROOT / "data"
random.seed(7)

SKILL_POOL = ["Python", "JavaScript", "TypeScript", "React", "Node.js", "SQL", "PostgreSQL", "MongoDB", "Docker",
              "Kubernetes", "AWS", "Git", "Java", "C#", "Django", "Flask", "FastAPI", "Spring Boot", "Angular",
              "Vue.js", "Figma", "Tailwind CSS", "Redis", "GraphQL", "Linux", "Jenkins", "Terraform", "Pandas",
              "TensorFlow", "Selenium", "Jira", "REST API", "HTML", "CSS", "MySQL", "Azure", "Next.js", "PHP"]
CERT_POOL = ["AWS Certified Solutions Architect", "Certified Kubernetes Administrator (CKA)",
             "Microsoft Certified: Azure Fundamentals", "CompTIA Security+", "PMP", "Google Data Analytics Certificate"]
TITLES = ["Software Engineer", "Full Stack Developer", "Backend Developer", "Frontend Developer",
          "QA Engineer", "DevOps Engineer", "Data Analyst", "UI/UX Designer"]
COMPANIES = ["Nimbus Labs", "Orchid Software", "Lanka Digital", "Vertex Systems", "BlueWave Tech", "Sigma Apps"]
DEGREES = [("BSc (Hons) in Information Technology", "bachelor"), ("Bachelor of Science in Computer Science", "bachelor"),
           ("Master of Science in Software Engineering", "master"), ("Diploma in Information Technology", "diploma")]
SKILL_HEADS = ["SKILLS", "Technical Skills", "TECHNICAL SKILLS", "Core Competencies", "Skills & Tools"]
EXP_HEADS = ["EXPERIENCE", "Work Experience", "PROFESSIONAL EXPERIENCE", "Employment History"]
EDU_HEADS = ["EDUCATION", "Academic Background", "Education & Qualifications"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_range(s_y, s_m, e_y, e_m, style):
    if style == 0:
        return f"{MONTHS[s_m-1]} {s_y} - {MONTHS[e_m-1]} {e_y}"
    if style == 1:
        return f"{s_m:02d}/{s_y} - {e_m:02d}/{e_y}"
    if style == 2:
        return f"{s_y} - {e_y}"
    return f"{MONTHS[s_m-1]} {s_y} – {MONTHS[e_m-1]} {e_y}"


def gen_cv(i):
    skills = random.sample(SKILL_POOL, random.randint(6, 12))
    certs = random.sample(CERT_POOL, random.randint(0, 2))
    degree, level = random.choice(DEGREES)
    n_jobs = random.randint(1, 3)
    style = random.randint(0, 3)
    year = 2014 + random.randint(0, 2)
    jobs, months_total = [], 0
    for _ in range(n_jobs):
        dur = random.randint(1, 3) * 12 if style == 2 else random.randint(8, 36)
        s_m = 1 if style == 2 else random.randint(1, 12)
        total = (year * 12 + s_m - 1) + dur
        e_y, e_m = divmod(total, 12)
        e_m += 1
        if style == 2:
            e_y, e_m = year + dur // 12, 1
        jobs.append((random.choice(TITLES), random.choice(COMPANIES), fmt_range(year, s_m, e_y, e_m, style), dur))
        months_total += dur
        year = e_y + 1
    layout = random.randint(0, 2)
    bullet = random.choice(["• ", "- ", "* "])
    L = [f"Candidate {i}", f"candidate{i}@example.com | +94 77 123 {1000 + i}", ""]
    L += [random.choice(SKILL_HEADS), ", ".join(skills) if layout == 0 else "\n".join(bullet + s for s in skills), ""]
    L += [random.choice(EXP_HEADS)]
    for t, c, r, _ in reversed(jobs):
        L += [f"{t} | {c} | {r}", f"{bullet}Built and maintained services using {random.choice(skills)}.",
              f"{bullet}Collaborated with a team of {random.randint(3, 9)} engineers.", ""]
    L += [random.choice(EDU_HEADS), f"{degree}, Sample University, {2010 + random.randint(0, 4)}", ""]
    if certs:
        L += ["CERTIFICATIONS"] + [bullet + c for c in certs] + [""]
    gold = {"titles": [j[0] for j in jobs], "skills": skills, "experience_years": round(months_total / 12, 1), "education_level": level,
            "certifications": certs, "job_title": jobs[-1][0]}
    return "\n".join(L), gold


def canon(items):
    out = set()
    for s in items or []:
        c = skill_normalizer.normalize_skill(s)
        out.add((c or s).strip().lower())
    return out


def _tok(s):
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
    implied = {x for x in extra if x in context or _IMPLIED.get(x, "\0") in context or
               any(x in g for g in gold)}
    pred2 = pred - implied
    p2 = len(pred2 & gold) / len(pred2) if pred2 else 1.0
    return p, r, f, p2


def prf(pred, gold):
    tp = len(pred & gold)
    p = tp / len(pred) if pred else (1.0 if not gold else 0.0)
    r = tp / len(gold) if gold else (1.0 if not pred else 0.0)
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def level_of(parsed):
    txt = " ".join(str(e) for e in (parsed.education or [])).lower()
    for key, lvl in (("master", "master"), ("msc", "master"), ("bachelor", "bachelor"), ("bsc", "bachelor"),
                     ("diploma", "diploma")):
        if key in txt:
            return lvl
    return ""


def evaluate(cases):
    agg = {"skills": [], "certs": [], "p2": []}
    exp_err, exp_ok1, edu_ok, title_ok, n = [], 0, 0, 0, 0
    misses = {}
    for text, gold in cases:
        parsed = extract_resume_data(text)
        n += 1
        ps, gs = canon(parsed.skills + parsed.technologies), canon(gold["skills"])
        ctx = " ".join(gold.get("titles", []) + gold["certifications"] + [gold["job_title"]]).lower()
        sk = prf_skills(ps, gs, ctx)
        agg["skills"].append(sk[:3])
        agg["p2"].append(sk[3])
        for m in gs - ps:
            misses[m] = misses.get(m, 0) + 1
        agg["certs"].append(cert_match(list(parsed.certifications), list(gold["certifications"])))
        err = abs((parsed.experience_years or 0) - gold["experience_years"])
        exp_err.append(err)
        exp_ok1 += err <= 1.0
        edu_ok += level_of(parsed) == gold["education_level"]
        title_ok += bool(gold["job_title"].lower() in (parsed.job_title or "").lower() or
                         (parsed.job_title or "").lower() in gold["job_title"].lower() and parsed.job_title)
    mean = lambda xs, k: sum(x[k] for x in xs) / len(xs) if xs else 0.0
    return {
        "n": n,
        "skills_p": mean(agg["skills"], 0), "skills_p_adj": sum(agg["p2"]) / n, "skills_r": mean(agg["skills"], 1), "skills_f1": mean(agg["skills"], 2),
        "certs_p": mean(agg["certs"], 0), "certs_r": mean(agg["certs"], 1), "certs_f1": mean(agg["certs"], 2),
        "exp_mae": sum(exp_err) / n, "exp_within1": exp_ok1 / n,
        "edu_acc": edu_ok / n, "title_acc": title_ok / n,
        "top_missed_skills": sorted(misses.items(), key=lambda x: -x[1])[:10],
    }


def load_real():
    d = DATA / "benchmark" / "real"
    cases = []
    if d.exists():
        for t in sorted(d.glob("*.txt")):
            j = t.with_suffix(".json")
            if j.exists():
                cases.append((t.read_text(encoding="utf-8"), json.loads(j.read_text(encoding="utf-8"))))
    return cases


def row(name, r):
    return (f"| {name} | {r['n']} | {r['skills_p']:.2f} ({r['skills_p_adj']:.2f}) | {r['skills_r']:.2f} | {r['skills_f1']:.2f} | "
            f"{r['certs_f1']:.2f} | {r['exp_mae']:.2f} | {r['exp_within1']:.0%} | {r['edu_acc']:.0%} | {r['title_acc']:.0%} |")


def main():
    synth = evaluate([gen_cv(i) for i in range(200)])
    real_cases = load_real()
    real = evaluate(real_cases) if real_cases else None
    lines = ["# CV parsing accuracy benchmark", "",
             "Method: field-level precision / recall / F1 against gold annotations (information-extraction practice).",
             "Skills are compared after normalisation to the project's canonical names. "
             "Experience: mean absolute error in years and share within +/-1 year.", "",
             "| Set | CVs | Skill P (excl. implied) | Skill R | Skill F1 | Cert F1 | Exp MAE (y) | Exp within 1y | Education level acc | Job title acc |",
             "|---|---|---|---|---|---|---|---|---|---|", row("Synthetic (200, seed 7)", synth)]
    if real:
        lines.append(row("Real labelled", real))
    else:
        lines += ["", "> No real labelled CVs found in data/benchmark/real/. Add anonymised CVs (.txt + .json label) "
                      "and re-run: real-data numbers are the ones that count."]
    lines += ["", "Most-missed skills (synthetic): " + ", ".join(f"{k} ({v})" for k, v in synth["top_missed_skills"]), "",
              "Limits: synthetic CVs are cleaner than real ones (no tables, columns, scans, typos, non-English text), "
              "so these numbers are an upper bound for real-world accuracy."]
    (DATA / "parsing_benchmark_report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
