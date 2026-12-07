"""
External standard skill taxonomy loader and mapper.

Purpose
-------
The hand-curated SKILL_TAXONOMY (skill_taxonomy.py) is the alias/matching layer.
This module links every canonical skill to an entry in a published standard so
each skill can be traced to a source, version and stable identifier.

Supported sources (pluggable, same output shape):
  * ESCO v1.x   (European Commission)  - CSV download, skills_en.csv
  * Lightcast Open Skills              - CSV/JSON export (id, name, category, subcategory)

Standard entry shape:
  { "id": str, "label": str, "alt_labels": [str], "type": str,
    "category": str, "source": str, "version": str }

Nothing here is required at runtime: if no dataset is present the service
works exactly as before and every skill is reported as "unmapped".
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Iterable

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
PROVENANCE_FILE = DATA_DIR / "taxonomy_provenance.json"


def _norm(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^\w\s.#+/-]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def load_esco(folder: Path, version: str = "v1.2.1") -> list[dict]:
    """Parse ESCO skills CSV (skills_en.csv) found anywhere under `folder`."""
    files = sorted(folder.rglob("skills_en.csv"))
    if not files:
        return []
    entries: list[dict] = []
    with files[0].open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            label = (row.get("preferredLabel") or "").strip()
            uri = (row.get("conceptUri") or "").strip()
            if not label or not uri:
                continue
            alts = [a.strip() for a in (row.get("altLabels") or "").split("\n") if a.strip()]
            entries.append({
                "id": uri,
                "label": label,
                "alt_labels": alts,
                "type": (row.get("skillType") or "").strip(),   # skill/competence | knowledge
                "category": (row.get("reuseLevel") or "").strip(),
                "source": "ESCO",
                "version": version,
            })
    return entries


_VENDOR_PREFIXES = (
    "amazon web services", "amazon", "microsoft", "atlassian", "google", "apache", "adobe", "oracle",
    "ibm", "red hat", "redhat", "jetbrains", "vmware", "meta", "facebook", "docker", "hashicorp",
    "elastic", "mongodb", "sap", "salesforce", "github", "gitlab", "cisco", "autodesk", "sas institute",
)


def _onet_variants(name: str) -> list[str]:
    """"Atlassian JIRA" -> ["JIRA"]; "Microsoft Azure software" -> ["Azure"]. Explicit vendor list only."""
    out: list[str] = []
    low = name.lower()
    for v in _VENDOR_PREFIXES:
        if low.startswith(v + " "):
            rest = name[len(v) + 1:].strip()
            out.append(rest)
            out.append(re.sub(r"\s+(software|platform|service|services)$", "", rest, flags=re.I))
            break
    out.append(re.sub(r"\s+(software|platform)$", "", name, flags=re.I))
    return [o for o in dict.fromkeys(out) if o and o.lower() != low]


def load_onet(folder: Path, version: str = "31.0") -> list[dict]:
    """
    O*NET Database technology/software examples (file `software_skills.csv`, formerly
    "Technology Skills"). One entry per distinct product name ("Workplace Example").
    O*NET has no per-product ID, so the id is "onet:<Element ID>:<product>" (stable within a release).
    """
    files = sorted(folder.rglob("software_skills.csv")) or sorted(folder.rglob("Technology Skills.*"))
    if not files:
        return []
    entries: dict[str, dict] = {}
    with files[0].open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            name = (row.get("Workplace Example") or row.get("Example") or "").strip()
            if not name:
                continue
            key = _norm(name)
            e = entries.get(key)
            if e is None:
                entries[key] = {
                    "id": "onet:" + (row.get("Element ID") or "").strip() + ":" + key,
                    "label": name, "alt_labels": [], "variants": _onet_variants(name),
                    "type": "software/technology",
                    "category": (row.get("Element Name") or "").strip(),
                    "source": "O*NET", "version": version,
                    "hot_technology": (row.get("Hot Technology") or "").strip() == "Y",
                    "in_demand": (row.get("In Demand") or "").strip() == "Y",
                }
            else:
                e["hot_technology"] = e["hot_technology"] or (row.get("Hot Technology") or "").strip() == "Y"
                e["in_demand"] = e["in_demand"] or (row.get("In Demand") or "").strip() == "Y"
    return list(entries.values())


def load_lightcast(path: Path, version: str = "") -> list[dict]:
    """Parse a Lightcast Open Skills export (CSV or JSON)."""
    if not path.exists():
        return []
    rows: Iterable[dict]
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data.get("data", data) if isinstance(data, dict) else data
    else:
        with path.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
    entries: list[dict] = []
    for row in rows:
        sid = str(row.get("id") or row.get("skill_id") or "").strip()
        label = str(row.get("name") or row.get("skill_name") or "").strip()
        if not sid or not label:
            continue
        cat = row.get("category")
        if isinstance(cat, dict):
            cat = cat.get("name", "")
        entries.append({
            "id": sid,
            "label": label,
            "alt_labels": [],
            "type": str(row.get("type") or ""),
            "category": str(cat or row.get("subcategory") or ""),
            "source": "Lightcast Open Skills",
            "version": version,
        })
    return entries


def load_all() -> list[dict]:
    """Load every standard dataset that exists under backend/ats-service/data/."""
    entries: list[dict] = []
    entries += load_esco(DATA_DIR / "esco")
    entries += load_onet(DATA_DIR / "onet")
    lc_dir = DATA_DIR / "lightcast"
    if lc_dir.exists():
        for f in sorted(list(lc_dir.glob("*.csv")) + list(lc_dir.glob("*.json"))):
            entries += load_lightcast(f)
    return entries


def build_index(entries: list[dict], include_alt: bool = False) -> dict[str, dict]:
    """
    Normalised preferred label -> entry (alt labels only if include_alt).
    First source wins (ESCO before Lightcast). Alt labels are excluded for the
    primary mapping because standards list related tools/terms there
    (e.g. ESCO "computer vision" carries tool names), which would mis-map skills.
    """
    index: dict[str, dict] = {}
    for e in entries:
        labels = [e["label"], *e.get("variants", []), *(e["alt_labels"] if include_alt else [])]
        # "Python (computer programming)" is also reachable as "python"
        labels += [re.sub(r"\s*\([^)]*\)\s*$", "", l) for l in labels if "(" in l]
        for lab in labels:
            index.setdefault(_norm(lab), e)
    return index


def map_taxonomy(skill_taxonomy: dict[str, list[str]], entries: list[dict] | None = None) -> dict:
    """
    Map each canonical skill to a standard entry.
    Order tried: canonical name, then each hand alias. Exact normalised match only
    (no fuzzy matching, so every mapping is explainable and reviewable).
    """
    entries = load_all() if entries is None else entries
    index = build_index(entries)
    alt_index = build_index(entries, include_alt=True)
    mapping: dict[str, dict] = {}
    review: dict[str, dict] = {}
    unmapped: list[str] = []
    for canonical, aliases in skill_taxonomy.items():
        e = index.get(_norm(canonical))
        if e:
            mapping[canonical] = {
                "standard_id": e["id"], "standard_label": e["label"],
                "source": e["source"], "version": e["version"],
                "category": e["category"], "matched_by": "canonical",
            }
            continue
        # Alias-only hits are NOT accepted automatically: aliases are often broader
        # or narrower than the standard concept (e.g. "shell scripting" ~ "computer programming").
        cands = [canonical, *aliases]
        alias_hit = next(((a, alt_index[_norm(a)]) for a in cands if _norm(a) in alt_index), None)
        if alias_hit:
            review[canonical] = {"alias": alias_hit[0], "standard_id": alias_hit[1]["id"],
                                 "standard_label": alias_hit[1]["label"],
                                 "source": alias_hit[1]["source"]}
        unmapped.append(canonical)
    # Apply documented manual review decisions (data/alias_decisions.json)
    dec_file = DATA_DIR / "alias_decisions.json"
    if dec_file.exists():
        accepted = set(json.loads(dec_file.read_text(encoding="utf-8-sig")).get("accept", []))
        for skill in list(unmapped):
            if skill in accepted and skill in review:
                r = review[skill]
                ver = next((e["version"] for e in entries if e["id"] == r["standard_id"]), "")
                mapping[skill] = {"standard_id": r["standard_id"], "standard_label": r["standard_label"],
                                  "source": r["source"], "version": ver,
                                  "category": "", "matched_by": "alias-reviewed:" + r["alias"]}
                unmapped.remove(skill)
                review.pop(skill)
    total = len(skill_taxonomy)
    return {
        "total_skills": total,
        "mapped": len(mapping),
        "unmapped_count": len(unmapped),
        "coverage_pct": round(100 * len(mapping) / total, 1) if total else 0.0,
        "standard_entries_loaded": len(entries),
        "mapping": mapping,
        "needs_review_alias_only": review,
        "unmapped": sorted(unmapped),
    }


_CACHE: dict | None = None


def get_standard_ref(canonical: str) -> dict | None:
    """Return the standard reference for a canonical skill, or None if custom/unmapped."""
    global _CACHE
    if _CACHE is None:
        from src.taxonomy.skill_taxonomy import SKILL_TAXONOMY
        mapped_file = DATA_DIR / "skill_standard_map.json"
        if mapped_file.exists():
            _CACHE = json.loads(mapped_file.read_text(encoding="utf-8")).get("mapping", {})
        else:
            _CACHE = map_taxonomy(SKILL_TAXONOMY).get("mapping", {})
    ref = _CACHE.get(canonical)
    if ref:
        return ref
    from src.taxonomy.extended_skills import extended_skills   # full ESCO / O*NET layer
    return extended_skills.ref(canonical)
