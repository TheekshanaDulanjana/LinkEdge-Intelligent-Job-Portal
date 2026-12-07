"""
Build the compact reference index used to ground interview questions in published standards.

Sources (downloaded datasets, not committed; see backend/ats-service/data/taxonomy_provenance.json):
  * O*NET Database 31.0 (U.S. Dept of Labor, CC BY 4.0): occupation titles + alternate titles,
    task statements, work styles.
  * ESCO v1.2.1 (European Commission): skill descriptions for skills the ATS maps to ESCO.

Output: backend/interview-service/data/reference_index.json (small, committed).

Run:  python scripts/build_reference_index.py
"""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # backend/
ONET = ROOT / "ats-service" / "data" / "onet" / "db_31_0_csv"
ESCO = ROOT / "ats-service" / "data" / "esco"
SKILL_MAP = ROOT / "ats-service" / "data" / "skill_standard_map.json"
OUT = Path(__file__).resolve().parents[1] / "data" / "reference_index.json"

# IT-focused scope plus adjacent roles the platform lists.
CODE_PREFIXES = ("15-", "11-3021", "11-2021", "27-1024", "13-1111", "13-1161")
MAX_TASKS = 10
MAX_ALT_TITLES = 40


def rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        yield from csv.DictReader(fh)


def in_scope(code: str) -> bool:
    return code.startswith(CODE_PREFIXES)


def main() -> None:
    if not ONET.exists():
        sys.exit(f"O*NET data not found at {ONET}")

    occ: dict[str, dict] = {}
    for r in rows(ONET / "occupation_data.csv"):
        code = r["O*NET-SOC Code"]
        if in_scope(code):
            occ[code] = {"code": code, "title": r["Title"], "description": r["Description"],
                         "alt_titles": [], "tasks": [], "work_styles": []}

    for r in rows(ONET / "job_titles.csv"):
        o = occ.get(r["O*NET-SOC Code"])
        if o and r["Job Title"] not in o["alt_titles"] and len(o["alt_titles"]) < MAX_ALT_TITLES:
            o["alt_titles"].append(r["Job Title"])

    tasks = defaultdict(list)
    for r in rows(ONET / "task_statements.csv"):
        if r["O*NET-SOC Code"] in occ and r["Task Type"] == "Core":
            tasks[r["O*NET-SOC Code"]].append(
                {"id": r["Task ID"], "text": r["Task"],
                 "n": int(r["Incumbents Responding"] or 0)})
    for code, ts in tasks.items():
        ts.sort(key=lambda t: -t["n"])
        occ[code]["tasks"] = [{"id": t["id"], "text": t["text"]} for t in ts[:MAX_TASKS]]

    styles = defaultdict(list)
    for r in rows(ONET / "work_styles.csv"):
        if r["O*NET-SOC Code"] in occ and r["Scale ID"] == "IM":
            styles[r["O*NET-SOC Code"]].append((float(r["Data Value"]), r["Element Name"]))
    for code, ss in styles.items():
        occ[code]["work_styles"] = [n for _, n in sorted(ss, reverse=True)[:4]]

    # ESCO skill descriptions for skills the ATS mapped to ESCO
    skills: dict[str, dict] = {}
    if SKILL_MAP.exists() and ESCO.exists():
        mapped = json.loads(SKILL_MAP.read_text(encoding="utf-8"))["mapping"]
        want = {v["standard_id"]: k for k, v in mapped.items() if v["source"] == "ESCO"}
        f = next(ESCO.rglob("skills_en.csv"), None)
        if f:
            for r in rows(f):
                uri = r["conceptUri"]
                if uri in want:
                    desc = re.sub(r"\s+", " ", (r.get("description") or "")).strip()
                    skills[want[uri]] = {"source": "ESCO v1.2.1", "id": uri,
                                         "label": r["preferredLabel"], "description": desc}

    out = {
        "attribution": [
            "This service uses the ESCO classification of the European Commission.",
            "Contains O*NET data from the O*NET Database 31.0 by the U.S. Department of Labor, "
            "Employment and Training Administration (USDOL/ETA), used under the CC BY 4.0 license.",
        ],
        "occupations": list(occ.values()),
        "esco_skills": skills,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"occupations={len(occ)} tasks={sum(len(o['tasks']) for o in occ.values())} "
          f"esco_skills={len(skills)} -> {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
