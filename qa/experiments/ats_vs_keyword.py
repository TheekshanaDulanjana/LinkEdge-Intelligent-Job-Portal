"""Experiment: SkillSync ATS eligibility vs a naive keyword-matching baseline (synthetic ground truth).

Ground truth is known by construction: each synthetic candidate is generated as QUALIFIED or NOT
for a fixed job (required skills, years, degree). CV wording is deliberately varied and includes
traps that fool plain keyword search: skill aliases, negations ("No professional experience with
Docker"), "currently learning" lines, and layout changes.

Run from backend/ats-service:
    venv\\Scripts\\python.exe ..\\..\\qa\\experiments\\ats_vs_keyword.py
Writes qa/results/experiment_ats_vs_keyword.{json,md}. Limits: synthetic only; says nothing about
real CV populations, only how the engine handles these controlled variations versus keywords.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.getcwd())
from src.extractors.job_extractor import extract_job_requirements   # noqa: E402
from src.extractors.resume_extractor import extract_resume_data     # noqa: E402
from src.matching.ats_engine import ats_engine                       # noqa: E402
from src.normalizers.skill_normalizer import skill_normalizer        # noqa: E402

random.seed(2026)
N = 300

JOB_TITLE = "Backend Developer"
# Description names no extra tools: the job extractor also infers skills from description text
# (e.g. "REST APIs"), and ground truth here is defined only by the explicit requirement line.
JOB_DESC = "Join our engineering team and help us build and maintain our platform."
JOB_REQ = ("Required skills: Python, SQL, Docker, Git. 3+ years of backend development experience. "
           "Bachelor's degree in IT or a related field.")
REQUIRED = ["Python", "SQL", "Docker", "Git"]
NAIVE_KEYWORDS = ["python", "sql", "docker", "git"]
NAIVE_THRESHOLD = 0.75          # a typical "75% of keywords present" rule

# Spelling/case variants of the SAME skill. Broader inference (PostgreSQL => SQL, GitHub => Git)
# is NOT assumed: the engine treats those as different skills (see defect log, limitation L-1).
ALIASES = {"Python": ["Python", "Python 3", "python3"], "SQL": ["SQL", "sql"],
           "Docker": ["Docker", "docker"], "Git": ["Git", "git"]}
FILLER = ["React", "TypeScript", "Node.js", "Linux", "Figma", "Photoshop", "Excel", "Customer service", "JavaScript", "Java"]
DEGREES_OK = ["BSc (Hons) in Information Technology", "Bachelor of Science in Computer Science", "BEng in Software Engineering"]
DEGREES_BAD = ["Diploma in Hospitality Management", "Certificate in Retail Management", "GCE Advanced Level"]


def make_candidate(i):
    qualified = i % 2 == 0
    has = set(REQUIRED) if qualified else set(random.sample(REQUIRED, random.randint(0, 2)))
    years = random.randint(3, 8) if qualified else random.randint(0, 2)
    degree = random.choice(DEGREES_OK if qualified else DEGREES_BAD)
    if not qualified and random.random() < 0.3:      # skills present but experience/degree not
        has, years, degree = set(REQUIRED), random.randint(0, 1), random.choice(DEGREES_BAD)
    skills = [random.choice(ALIASES[s]) for s in has] + random.sample(FILLER, random.randint(2, 4))
    random.shuffle(skills)
    traps = []
    for s in [s for s in REQUIRED if s not in has]:
        r = random.random()
        if r < 0.35:
            traps.append(f"Currently learning {s} and planning to take a course.")
        elif r < 0.55:
            traps.append(f"No professional experience with {s}.")
        elif r < 0.7:
            traps.append(f"Our team used {s} but I did not work on it.")
    head = random.choice(["SKILLS", "Technical Skills", "Core Competencies"])
    start = 2024 - years
    exp = (f"Software Developer, Orchid Labs ({start} - 2024)\n- Built and maintained services and internal tools.\n"
           if years > 0 else "Intern, Local Shop (2023 - 2024)\n- Helped customers and stocked shelves.\n")
    cv = (f"Candidate {i}\nSoftware Professional\n\nSUMMARY\nMotivated professional. {' '.join(traps)}\n\n"
          f"{head}\n{', '.join(skills)}\n\nEXPERIENCE\n{exp}\nEDUCATION\n{degree}, 2019\n")
    return {"id": i, "cv": cv, "qualified": qualified}


def naive_decision(cv):
    text = cv.lower()
    return sum(1 for k in NAIVE_KEYWORDS if k in text) / len(NAIVE_KEYWORDS) >= NAIVE_THRESHOLD


def ats_decision(cv, job_reqs):
    parsed = extract_resume_data(skill_normalizer.clean_text(cv))
    res = ats_engine.calculate(parsed, job_reqs)
    return res.breakdown.dict()["eligibility"]["outcome"] == "ELIGIBLE"


def metrics(pairs):
    tp = sum(1 for t, p in pairs if t and p)
    fp = sum(1 for t, p in pairs if not t and p)
    fn = sum(1 for t, p in pairs if t and not p)
    tn = sum(1 for t, p in pairs if not t and not p)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(prec, 3), "recall": round(rec, 3),
            "f1": round(f1, 3), "accuracy": round((tp + tn) / len(pairs), 3)}


def main():
    job_reqs = extract_job_requirements(JOB_TITLE, JOB_DESC, JOB_REQ)
    cands = [make_candidate(i) for i in range(N)]
    naive = [(c["qualified"], naive_decision(c["cv"])) for c in cands]
    ats = [(c["qualified"], ats_decision(c["cv"], job_reqs)) for c in cands]
    out = {"n": N, "qualified_share": 0.5, "job_required_skills_parsed": job_reqs.required_skills,
           "naive_keyword": metrics(naive), "skillsync_ats": metrics(ats)}
    print(json.dumps(out, indent=2))
    res = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
    os.makedirs(res, exist_ok=True)
    with open(os.path.join(res, "experiment_ats_vs_keyword.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    n, a = out["naive_keyword"], out["skillsync_ats"]
    with open(os.path.join(res, "experiment_ats_vs_keyword.md"), "w", encoding="utf-8") as f:
        f.write("# Experiment: SkillSync ATS vs naive keyword matching\n\n"
                f"{N} synthetic CVs (50% qualified by construction) for one job: {', '.join(REQUIRED)}, 3+ years, bachelor's degree. "
                "CVs include aliases, negations, 'learning' lines and layout variation. "
                f"Baseline: qualified if >= {int(NAIVE_THRESHOLD*100)}% of the keywords appear anywhere in the CV text.\n\n"
                "| Method | Precision | Recall | F1 | Accuracy | False positives | False negatives |\n|---|---|---|---|---|---|---|\n"
                f"| Naive keyword | {n['precision']} | {n['recall']} | {n['f1']} | {n['accuracy']} | {n['fp']} | {n['fn']} |\n"
                f"| SkillSync ATS | {a['precision']} | {a['recall']} | {a['f1']} | {a['accuracy']} | {a['fp']} | {a['fn']} |\n\n"
                "Limits: synthetic data generated by us; shows behaviour on controlled variations only, not real-world accuracy. "
                "Ground truth treats a skill mentioned only as negated/learning as absent.\n")


if __name__ == "__main__":
    main()
