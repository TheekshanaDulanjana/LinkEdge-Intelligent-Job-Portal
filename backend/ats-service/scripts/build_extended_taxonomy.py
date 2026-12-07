"""
Build data/extended_skills.json: the FULL ESCO + O*NET skill vocabulary as an
extension layer on top of the curated SKILL_TAXONOMY.

Why: the curated taxonomy (~415 skills) is the precise matching layer, but it
covers mainly IT roles. ESCO (about 14,000 skills across all fields) and O*NET
(named software/tools) let the engine recognise skills in any field.

Rules (precision first, every rule is reviewable):
  * Curated skills always win: an extended entry is skipped if its label or any
    alias already exists in SKILL_TAXONOMY.
  * ESCO: skills only; language skills and transversal (soft) skills are left
    out (soft skills have their own list; languages appear in every CV).
  * Labels longer than 6 words are skipped.
  * One-word aliases are flagged "single": they only count inside a SKILLS
    section of a CV and never in a job description (same idea as CONTEXT_SENSITIVE).
  * An alt label that belongs to more than one concept is dropped (ambiguous).

Run:  python scripts/build_extended_taxonomy.py
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.taxonomy.skill_taxonomy import SKILL_TAXONOMY  # noqa: E402
from src.extractors.resume_extractor import _normalize_text  # noqa: E402

DATA = ROOT / "data"
OUT = DATA / "extended_skills.json"
MAX_WORDS = 6
SO_MIN_COUNT = 3000   # only tags with at least this many questions (the API gives the top 2,500)

# Linguist names that are ordinary English words or generic formats: never treated as skills.
LINGUIST_STOP = {
    "self", "pure", "slash", "logos", "processing", "batch", "shell", "text", "mercury", "chapel", "crystal",
    "hack", "red", "turing", "squirrel", "wisp", "pony", "unity", "forth", "ampl", "gap", "nit", "nu", "pawn",
    "plain text", "raw", "diff", "patch", "ignore list", "gettext catalog", "json", "markdown", "xml", "yaml",
    "csv", "tsv", "ini", "toml", "rich text format", "restructuredtext", "javascript", "typescript", "python",
}
# Stack Overflow tags that name general programming ideas or everyday words, not a hireable skill by themselves.
SO_STOP = {
    "arrays", "array", "string", "strings", "list", "lists", "function", "functions", "class", "classes", "loops",
    "loop", "object", "objects", "variables", "variable", "regex", "sorting", "sort", "performance", "optimization",
    "database", "validation", "security", "testing", "debugging", "date", "time", "image", "images", "file", "files",
    "forms", "form", "button", "events", "event", "email", "windows", "web", "http", "json", "xml", "api", "dictionary",
    "recursion", "algorithm", "algorithms", "math", "numbers", "number", "input", "output", "methods", "method",
    "inheritance", "pointers", "pointer", "types", "type", "memory", "threading", "thread", "multithreading",
    "parsing", "encoding", "unicode", "datetime", "timer", "session", "cookies", "cookie", "login", "authentication",
    "authorization", "search", "filter", "mapping", "iterator", "generics", "exception", "exceptions", "error handling",
    "syntax", "compilation", "compiler", "linux", "unix", "macos", "android", "ios", "browser", "layout", "styles",
    "animation", "canvas", "audio", "video", "networking", "network", "socket", "sockets", "server", "client",
    "installation", "configuration", "deployment", "build", "scope", "closures", "callback", "lambda", "operators",
    "for loop", "while loop", "if statement", "switch statement", "string formatting", "type conversion", "code formatting",
    "data structures", "design patterns", "oop", "unit testing", "web services", "web scraping", "ajax", "cors",
    "dom", "svg", "pdf", "excel", "word", "outlook", "chart", "charts", "graph", "graphs", "tree", "trees",
    "matrix", "vector", "vectors", "hash", "hashmap", "queue", "stack", "heap", "binary", "bit manipulation",
    "spring", "summer", "winter", "autumn", "swing", "window", "windows forms", "service", "services", "component",
    "components", "module", "modules", "package", "packages", "plugin", "plugins", "script", "scripts", "template",
    "templates", "model", "models", "view", "views", "controller", "state", "action", "actions", "context", "cache",
}


def norm(label: str) -> str:
    return _normalize_text(label).strip()


def read_uris(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return {(r.get("conceptUri") or "").strip() for r in csv.DictReader(fh)}


def main() -> None:
    curated = {norm(k) for k in SKILL_TAXONOMY}
    for aliases in SKILL_TAXONOMY.values():
        curated |= {norm(a) for a in aliases}
    # Names of degree fields ("computer science") appear in every education section; they say
    # what a person studied, not that they have a skill, so they are never extended skills.
    from src.matching.ats_engine import _FIELD_GROUPS
    curated |= {norm(k) for k in _FIELD_GROUPS}
    curated |= {"computer technology", "computer engineering", "information systems", "computer studies",
                "science and technology", "business studies", "information and communication technology"}

    esco_dir = DATA / "esco"
    skip_uris = read_uris(esco_dir / "languageSkillsCollection_en.csv") | read_uris(
        esco_dir / "transversalSkillsCollection_en.csv"
    )

    entries: dict[str, dict] = {}          # canonical display -> entry
    owner: dict[str, set[str]] = defaultdict(set)   # normalised alias -> canonicals

    def add(canonical: str, aliases: list[str], source: str, sid: str, version: str, kind: str) -> None:
        canon_key = canonical.lower()
        if canon_key in {k.lower() for k in SKILL_TAXONOMY}:
            return
        clean: list[str] = []
        for a in aliases:
            n = norm(a)
            if not n or n in curated:
                continue
            words = n.split()
            if len(words) > MAX_WORDS:
                continue
            if len(words) == 1 and len(n) < 5:      # too short to trust
                continue
            clean.append(n)
        clean = list(dict.fromkeys(clean))
        if not clean:
            return
        e = entries.get(canonical)
        if e is None:
            entries[canonical] = {"id": sid, "source": source, "version": version, "type": kind, "aliases": clean}
        else:
            e["aliases"] = list(dict.fromkeys(e["aliases"] + clean))
        for n in clean:
            owner[n].add(canonical)

    # ---- ESCO v1.2.1 ----
    esco_file = esco_dir / "skills_en.csv"
    n_esco = 0
    if esco_file.exists():
        with esco_file.open(encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                uri = (row.get("conceptUri") or "").strip()
                label = (row.get("preferredLabel") or "").strip()
                if not uri or not label or uri in skip_uris:
                    continue
                alts = [a.strip() for a in (row.get("altLabels") or "").split("\n") if a.strip()]
                pref = re.sub(r"\s*\([^)]*\)\s*$", "", label)
                before = len(entries)
                add(label[0].upper() + label[1:], [label, pref, *alts], "ESCO", uri, "v1.2.1",
                    (row.get("skillType") or "").strip())
                n_esco += len(entries) - before

    # ---- O*NET 31.0 software / technology ----
    onet_file = next(iter(sorted((DATA / "onet").rglob("software_skills.csv"))), None)
    n_onet = 0
    if onet_file:
        from src.taxonomy.standard_skills import _onet_variants
        seen: set[str] = set()
        with onet_file.open(encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                name = (row.get("Workplace Example") or row.get("Example") or "").strip()
                if not name or name.lower() in seen:
                    continue
                seen.add(name.lower())
                before = len(entries)
                add(name, [name, *_onet_variants(name)], "O*NET",
                    "onet:" + (row.get("Element ID") or "").strip() + ":" + norm(name), "31.0", "software/technology")
                n_onet += len(entries) - before

    # ---- free ICT sources: GitHub Linguist, Stack Overflow tags, Lightcast Open Skills (if downloaded) ----
    def add_free(name: str, extra: list[str], source: str, sid: str, version: str, kind: str) -> int:
        n = norm(name)
        if not n or n in owner or n in curated:        # already covered by curated / ESCO / O*NET
            return 0
        extra = [a for a in extra if norm(a) not in owner]
        before = len(entries)
        add(name, [name, *extra], source, sid, version, kind)
        return len(entries) - before

    def pretty(tag: str) -> str:
        return " ".join(w.upper() if len(w) <= 3 and w.isalpha() else w[:1].upper() + w[1:] for w in tag.replace("-", " ").split())

    def downloaded(folder: str) -> str:
        f = DATA / folder / "SOURCE.txt"
        m = re.search(r"Downloaded (\d{4}-\d{2}-\d{2})", f.read_text(encoding="utf-8")) if f.exists() else None
        return m.group(1) if m else "unknown"

    n_ling = n_so = n_lc = 0
    ling = DATA / "linguist" / "languages.yml"
    if ling.exists():                                   # dependency-free parse of the top-level keys
        ver, cur = "main@" + downloaded("linguist"), None
        blocks: dict[str, dict] = {}
        for line in ling.read_text(encoding="utf-8").splitlines():
            if line and not line[0] in " -#" and line.rstrip().endswith(":"):
                cur = line.rstrip()[:-1].strip("'\"")
                blocks[cur] = {"type": "", "aliases": []}
            elif cur and line.startswith("  type:"):
                blocks[cur]["type"] = line.split(":", 1)[1].strip()
            elif cur and line.startswith("- ") and blocks[cur].get("in_alias"):
                blocks[cur]["aliases"].append(line[2:].strip().strip("'\""))
            elif cur and line.startswith("  - ") and blocks[cur].get("in_alias"):
                blocks[cur]["aliases"].append(line[4:].strip().strip("'\""))
            elif cur and line.startswith("  aliases:"):
                blocks[cur]["in_alias"] = True
            elif cur and line.startswith("  ") and not line.startswith("  -") and ":" in line:
                blocks[cur]["in_alias"] = False
        for name, b in blocks.items():
            if b["type"] not in ("programming", "markup", "data") or norm(name) in LINGUIST_STOP:
                continue
            n_ling += add_free(name, [a for a in b["aliases"] if norm(a) not in LINGUIST_STOP], "GitHub Linguist",
                               "linguist:" + name, ver, b["type"] + " language")

    so_file = DATA / "stackoverflow" / "tags.json"
    if so_file.exists():
        so = json.loads(so_file.read_text(encoding="utf-8"))
        for t in so["tags"]:
            tag = t["name"]
            if t["count"] < SO_MIN_COUNT or re.search(r"\d\.\d|^\d", tag) or norm(tag.replace("-", " ")) in SO_STOP:
                continue
            words = tag.replace("-", " ").split()
            if len(words) > 1 and all(w in SO_STOP for w in words):
                continue
            n_so += add_free(pretty(tag), [tag.replace("-", " ")], "Stack Overflow tags",
                             "stackoverflow:" + tag, so.get("downloaded", "unknown"), "technology tag")

    lc_dir = DATA / "lightcast"
    for f in sorted(lc_dir.glob("*.csv")) if lc_dir.exists() else []:
        with f.open(encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                name = (row.get("name") or row.get("Name") or "").strip()
                sid = (row.get("id") or row.get("Id") or row.get("ID") or norm(name)).strip()
                if name:
                    n_lc += add_free(name, [], "Lightcast Open Skills", "lightcast:" + sid, "export", "skill")

    # drop ambiguous ALT aliases (shared by several concepts); keep the first owner for preferred labels
    ambiguous = {a for a, cs in owner.items() if len(cs) > 1}
    for canonical, e in entries.items():
        e["aliases"] = [a for a in e["aliases"] if a not in ambiguous or norm(canonical) == a]
    entries = {k: v for k, v in entries.items() if v["aliases"]}
    # flag aliases that are a single word
    for e in entries.values():
        e["single"] = [a for a in e["aliases"] if " " not in a]
        e["aliases"] = [a for a in e["aliases"] if " " in a]

    out = {
        "note": "Generated by scripts/build_extended_taxonomy.py from data/esco and data/onet. Do not edit by hand.",
        "esco_version": "v1.2.1", "onet_version": "31.0",
        "counts": {"entries": len(entries), "esco": sum(1 for e in entries.values() if e["source"] == "ESCO"),
                   "onet": sum(1 for e in entries.values() if e["source"] == "O*NET"),
                   "github_linguist": sum(1 for e in entries.values() if e["source"] == "GitHub Linguist"),
                   "stackoverflow_tags": sum(1 for e in entries.values() if e["source"] == "Stack Overflow tags"),
                   "lightcast": sum(1 for e in entries.values() if e["source"] == "Lightcast Open Skills"),
                   "ambiguous_aliases_dropped": len(ambiguous)},
        "entries": entries,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(out["counts"], indent=2), "->", OUT, f"({OUT.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
