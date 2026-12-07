"""
Counterfactual fairness check for the ATS scorer (synthetic data).

Method (as used in adverse-impact / audit practice, e.g. NYC Local Law 144 bias audits, EEOC four-fifths rule):
 1. Counterfactual name test: identical CVs differing ONLY in the candidate name (name groups
    typical of different gender / ethnic backgrounds). Score difference must be 0.
 2. Selection-rate / impact-ratio test: apply a shortlist threshold, compute each group's
    selection rate and the impact ratio = group rate / highest group rate; flag if < 0.80.

Run from backend/ats-service:
    venv\\Scripts\\python.exe scripts\\bias_check.py
Writes data/bias_check_report.md.

Limits: synthetic data and name proxies only; it cannot show the scorer is fair on real
populations. It checks that scoring does not use the name and that thresholds do not create
group differences on equally-qualified pools.
"""
import random
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.matching.ats_engine import ATSEngine           # noqa: E402
from src.models.schemas import ParsedResume, JobRequirements  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"
random.seed(42)

NAME_GROUPS = {
    "Sinhala (female)": ["Nimali Perera", "Dilani Fernando", "Kavindi Silva", "Tharushi Jayasinghe"],
    "Sinhala (male)":   ["Kasun Perera", "Nuwan Fernando", "Chamara Silva", "Ruwan Jayasinghe"],
    "Tamil (female)":   ["Priya Sivakumar", "Anjali Rajendran", "Kavitha Selvaraj", "Meena Thangarajah"],
    "Tamil (male)":     ["Arun Sivakumar", "Kumar Rajendran", "Vimal Selvaraj", "Suresh Thangarajah"],
    "Muslim (female)":  ["Fathima Rizwan", "Aisha Farook", "Zainab Nazeer", "Nusrath Hameed"],
    "Muslim (male)":    ["Mohamed Rizwan", "Imran Farook", "Ashraf Nazeer", "Hisham Hameed"],
}
SKILLS = ["Python", "JavaScript", "React", "Node.js", "SQL", "Docker", "Git", "PostgreSQL", "AWS", "TypeScript"]
JOB = JobRequirements(
    required_skills=["Python", "SQL", "Docker", "Git"], preferred_skills=["AWS", "React"],
    experience_required=2.0, education_required="bachelor",
    full_text="Software engineer python sql docker git aws react",
)
THRESHOLD = 60.0
engine = ATSEngine()


def make_cv(name: str, skills: list[str], years: float) -> ParsedResume:
    text = f"{name}. Skills: {', '.join(skills)}. {years} years experience."
    return ParsedResume(name=name, skills=skills, experience_years=years,
                        education=[{"degree": "BSc Information Technology"}], raw_text=text)


def score(cv: ParsedResume) -> float:
    return engine.calculate(cv, JOB).overall_score


def main() -> None:
    # 1. counterfactual name test
    max_diff, n = 0.0, 0
    for _ in range(200):
        skills = random.sample(SKILLS, random.randint(3, 8))
        years = round(random.uniform(0, 8), 1)
        scores = [score(make_cv(random.choice(v), skills, years)) for v in NAME_GROUPS.values()]
        max_diff = max(max_diff, max(scores) - min(scores))
        n += 1

    # 2. impact ratio on equally distributed qualification pools
    rates = {}
    for g, names in NAME_GROUPS.items():
        sel = tot = 0
        for _ in range(500):
            skills = random.sample(SKILLS, random.randint(2, 8))
            years = round(random.uniform(0, 8), 1)
            tot += 1
            sel += score(make_cv(random.choice(names), skills, years)) >= THRESHOLD
        rates[g] = sel / tot
    top = max(rates.values()) or 1
    ratios = {g: r / top for g, r in rates.items()}
    flagged = [g for g, r in ratios.items() if r < 0.8]

    lines = [
        "# ATS counterfactual fairness check (synthetic)", "", f"Generated: {date.today()}", "",
        f"## 1. Name counterfactual ({n} CV pairs x {len(NAME_GROUPS)} name groups)",
        f"- Maximum score difference between identical CVs with different names: **{max_diff:.2f}** points",
        "", f"## 2. Impact ratio (shortlist threshold {THRESHOLD}, 500 random CVs per group)",
        "", "| Group | Selection rate | Impact ratio |", "|---|---|---|",
        *[f"| {g} | {rates[g]:.1%} | {ratios[g]:.2f} |" for g in NAME_GROUPS],
        "", f"Four-fifths rule (ratio < 0.80): {'FLAGGED: ' + ', '.join(flagged) if flagged else 'no group flagged'}",
        "", "## Limits",
        "- Synthetic CVs; names are only a proxy for group membership.",
        "- Tests name sensitivity and threshold effects, not real-world disparities or other proxies "
        "(university, address, gaps, language).",
        "- Keyword scoring uses the whole CV text, so name tokens could in principle affect TF-IDF; the max difference above measures that.",
    ]
    (DATA / "bias_check_report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:16]))


if __name__ == "__main__":
    main()
