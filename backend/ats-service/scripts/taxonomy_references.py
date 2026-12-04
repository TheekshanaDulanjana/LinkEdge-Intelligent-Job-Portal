"""
Reference the project's skill categories and certifications to published sources.

Run from backend/ats-service (after taxonomy_coverage.py):
    venv\Scripts\python.exe scripts\taxonomy_references.py

Writes (data/):
  category_standard_map.json  - project category vs ESCO skill hierarchy / O*NET software category per skill
  certification_references.json - certification -> issuer + official page
  alias_review.csv            - alias-only standard matches for manual accept/reject
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.taxonomy import standard_skills as ss                      # noqa: E402
from src.taxonomy.skill_categories import SKILL_CATEGORY             # noqa: E402
from src.taxonomy.certification_taxonomy import CERTIFICATION_PATTERNS  # noqa: E402
from src.taxonomy.cert_registry import cert_reference                # noqa: E402

DATA = ss.DATA_DIR
MAP = json.loads((DATA / "skill_standard_map.json").read_text(encoding="utf-8"))


def esco_broader() -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    f = next(DATA.joinpath("esco").rglob("broaderRelationsSkillPillar_en.csv"), None)
    if f is None:
        return out
    with f.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            out[row["conceptUri"]].append(row["broaderLabel"])
    return out


def categories() -> None:
    broader = esco_broader()
    per_skill = {}
    cat_counts: dict[str, Counter] = defaultdict(Counter)
    for skill, ref in MAP["mapping"].items():
        if ref["source"] == "ESCO":
            std_cats = broader.get(ref["standard_id"], [])
        else:
            std_cats = [ref.get("category", "")] if ref.get("category") else []
        proj = SKILL_CATEGORY.get(skill, "")
        per_skill[skill] = {"project_category": proj, "source": ref["source"],
                            "standard_categories": std_cats}
        for c in std_cats:
            cat_counts[proj][c] += 1
    out = {
        "note": "Project categories are hand-made. For each standard-mapped skill this lists the "
                "category/parent given by the standard (ESCO broader concepts; O*NET software category).",
        "skills": per_skill,
        "project_category_to_standard_categories": {
            p: dict(c.most_common(8)) for p, c in cat_counts.items()},
        "skills_without_standard_category": sorted(
            s for s, v in per_skill.items() if not v["standard_categories"]),
    }
    (DATA / "category_standard_map.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"categories: {len(per_skill)} mapped skills with standard categories")


def certifications() -> None:
    canon = sorted({c for _, c in CERTIFICATION_PATTERNS})
    rows, missing = {}, []
    for c in canon:
        ref = cert_reference(c)
        if ref:
            rows[c] = ref
        else:
            missing.append(c)
    (DATA / "certification_references.json").write_text(json.dumps({
        "note": "Issuer-level references (official certification pages). Not per-certificate permalinks.",
        "total": len(canon), "referenced": len(rows), "unreferenced": missing,
        "certifications": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"certifications: {len(rows)}/{len(canon)} referenced to an issuer; missing={missing}")


def alias_review() -> None:
    with (DATA / "alias_review.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["project_skill", "matched_alias_or_name", "standard_label", "source",
                    "standard_id", "decision(accept/reject)"])
        for skill, r in sorted(MAP.get("needs_review_alias_only", {}).items()):
            w.writerow([skill, r["alias"], r["standard_label"], r["source"], r["standard_id"], ""])
    print(f"alias review rows: {len(MAP.get('needs_review_alias_only', {}))}")


if __name__ == "__main__":
    categories()
    certifications()
    alias_review()
