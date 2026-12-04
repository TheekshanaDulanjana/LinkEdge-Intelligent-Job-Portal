"""
Map the hand-curated skill taxonomy to the published standard(s) and report coverage.

Run from backend/ats-service:
    venv\Scripts\python.exe scripts\taxonomy_coverage.py

Reads  : data/esco/**/skills_en.csv   (ESCO)  and  data/lightcast/*.csv|json
Writes : data/skill_standard_map.json   (per-skill standard ID, source, version)
         data/taxonomy_coverage_report.md (mapped vs custom/unmapped, for the thesis)
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.taxonomy.skill_taxonomy import SKILL_TAXONOMY          # noqa: E402
from src.taxonomy import standard_skills as ss                   # noqa: E402


def main() -> None:
    entries = ss.load_all()
    if not entries:
        print("No standard dataset found. Put ESCO CSVs under data/esco/ "
              "or a Lightcast export under data/lightcast/ and re-run.")
        sys.exit(1)

    result = ss.map_taxonomy(SKILL_TAXONOMY, entries)
    sources = sorted({(e["source"], e["version"]) for e in entries})

    out_json = ss.DATA_DIR / "skill_standard_map.json"
    out_json.write_text(json.dumps({**result, "generated": str(date.today()),
                                    "sources": [list(s) for s in sources]},
                                   indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# Skill taxonomy coverage against published standards",
        "",
        f"Generated: {date.today()}",
        "Sources: " + ", ".join(f"{s} {v}".strip() for s, v in sources),
        f"Standard entries loaded: {result['standard_entries_loaded']}",
        "",
        f"- Project canonical skills: **{result['total_skills']}**",
        f"- Mapped to a standard entry (exact preferred-label match on canonical name): **{result['mapped']}** "
        f"({result['coverage_pct']}%)",
        f"- Custom / unmapped: **{result['unmapped_count']}**",
        "",
        "By source: " + ", ".join(f"{s} {c}" for s, c in sorted(__import__("collections").Counter(v["source"] for v in result["mapping"].values()).items())),
        "Alias-only matches awaiting manual review (not counted as mapped): " + str(len(result["needs_review_alias_only"])),
        "",
        "Matching is exact on normalised preferred labels (canonical name only; alias-only hits go to needs_review_alias_only); "
        "no fuzzy matching, so each mapping is reviewable in skill_standard_map.json.",
        "",
        "## Unmapped (custom) skills",
        "",
        *[f"- {s}" for s in result["unmapped"]],
    ]
    (ss.DATA_DIR / "taxonomy_coverage_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Mapped {result['mapped']}/{result['total_skills']} ({result['coverage_pct']}%). "
          f"Report: data/taxonomy_coverage_report.md")


if __name__ == "__main__":
    main()
