"""
Reference grounding for interview questions.

Questions are generated FROM published standards instead of free invention:
  * O*NET 31.0 (USDOL/ETA, CC BY 4.0): core task statements of the matching occupation.
  * ESCO v1.2.1 (European Commission): definitions of the job's required skills.
Every generated question must cite one of the reference IDs supplied here, so each question can be
traced to its source. Questions whose cited ID is not in the supplied set are marked UNVERIFIED.

Question-format references (how questions are worded, not content):
  * Situational Interview - Latham, Saari, Pursell & Campion (1980), J. Applied Psychology.
  * Behaviour Description Interview - Janz, Hellervik & Gilmore (1986).
  * Interview structure - Campion, Palmer & Campion (1997), Personnel Psychology 50(3).
"""
import json
import re
from pathlib import Path

INDEX_FILE = Path(__file__).resolve().parents[2] / "data" / "reference_index.json"
_INDEX: dict | None = None

FRAMEWORK_CORE = "FRAMEWORK:BDI+Campion1997"
FRAMEWORK_SITUATIONAL = "FRAMEWORK:SI-Latham1980"


def _index() -> dict:
    global _INDEX
    if _INDEX is None:
        _INDEX = (json.loads(INDEX_FILE.read_text(encoding="utf-8"))
                  if INDEX_FILE.exists() else {"occupations": [], "esco_skills": {}})
    return _INDEX


_SENIORITY = {"senior", "junior", "lead", "principal", "associate", "sr", "jr", "intern", "trainee",
              "staff", "head", "entry", "level", "i", "ii", "iii"}
_SPELLING = {"backend": "back end", "frontend": "front end", "fullstack": "full stack",
             "dev": "developer", "swe": "software engineer", "qa": "quality assurance",
             "ui": "web digital interface", "ux": "web digital interface"}


def _norm(t: str) -> str:
    t = re.sub(r"[^a-z0-9 ]", " ", t.lower())
    words = []
    for w in t.split():
        if w in _SENIORITY:
            continue
        for x in _SPELLING.get(w, w).split():
            words.append(x[:-1] if len(x) > 3 and x.endswith("s") and not x.endswith("ss") else x)
    return " ".join(words)


def match_occupation(job_title: str, min_score: float = 0.6) -> dict | None:
    """
    Best O*NET occupation for a job title using token overlap with the occupation title and its
    alternate titles. score = 0.7 * (share of the job's words found in the title) + 0.3 * Jaccard.
    Returns None when nothing is close enough (no reference is better than a wrong one).
    """
    q = set(_norm(job_title).split())
    if not q:
        return None
    best, best_s = None, 0.0
    for occ in _index()["occupations"]:
        for t in [occ["title"], *occ["alt_titles"]]:
            tt = set(_norm(t).split())
            if not tt:
                continue
            inter = len(q & tt)
            s = 0.7 * inter / len(q) + 0.3 * inter / len(q | tt)
            if s > best_s:
                best, best_s = occ, s
    return best if best_s >= min_score else None


def build_references(job_title: str, job_skills: list[str]) -> dict:
    """Reference material + the set of IDs a question may cite."""
    refs: dict[str, str] = {}      # id -> text shown to the model
    occ = match_occupation(job_title)
    if occ:
        for t in occ["tasks"]:
            refs[f"ONET:{occ['code']}:task:{t['id']}"] = t["text"]
    esco = _index()["esco_skills"]
    for s in job_skills or []:
        e = esco.get(s)
        if e and e.get("description"):
            refs[f"ESCO:{e['label']}"] = e["description"]
    return {
        "occupation": ({"code": occ["code"], "title": occ["title"]} if occ else None),
        "refs": refs,
    }


def reference_block(ref: dict) -> str:
    if not ref["refs"]:
        return "(no standard reference material matched this job)"
    head = ""
    if ref["occupation"]:
        head = (f"O*NET occupation: {ref['occupation']['title']} ({ref['occupation']['code']}). "
                "Task statements below are from the O*NET database.\n")
    return head + "\n".join(f"[{rid}] {text}" for rid, text in ref["refs"].items())


def verify_source(source: str, allowed: set[str]) -> str:
    """Keep a cited source only if it was actually supplied; otherwise mark UNVERIFIED."""
    s = (source or "").strip()
    if s in allowed:
        return s
    return "UNVERIFIED"


def attribution() -> list[str]:
    return _index().get("attribution", [])
