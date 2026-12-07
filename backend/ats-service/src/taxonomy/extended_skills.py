"""
Extended standard skill layer (full ESCO v1.2.1 + O*NET 31.0 vocabulary).

The curated SKILL_TAXONOMY stays the precise, reviewed matching layer. This layer
adds the rest of the published standards so the engine can recognise skills in
any field, not only IT. Data comes from data/extended_skills.json, which is built
by scripts/build_extended_taxonomy.py. If the file is missing the engine works
exactly as before.

Matching rules (precision first):
  * multi-word aliases match anywhere in a CV or a job description;
  * one-word aliases match only inside a SKILLS section of a CV, never in a job text;
  * curated skills always win, so nothing in this layer can change a curated match.
"""
from __future__ import annotations

import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "extended_skills.json"
MAX_N = 6


class ExtendedSkills:
    def __init__(self) -> None:
        self._loaded = False
        self.multi: dict[str, str] = {}
        self.single: dict[str, str] = {}
        self.entries: dict[str, dict] = {}

    def _load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        if not DATA_FILE.exists():
            return
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        self.entries = data.get("entries", {})
        for canonical, e in self.entries.items():
            for a in e.get("aliases", []):
                self.multi.setdefault(a, canonical)
            for a in e.get("single", []):
                self.single.setdefault(a, canonical)

    @property
    def available(self) -> bool:
        self._load()
        return bool(self.entries)

    def ngrams(self, text: str) -> set[str]:
        from src.extractors.resume_extractor import _build_ngrams, _normalize_text
        return _build_ngrams(_normalize_text(text), max_n=MAX_N)

    def match_cv(self, full_ngrams: set[str], skills_ngrams: set[str]) -> set[str]:
        """Skills found in a CV. `*_ngrams` must be built with this layer's ngrams()."""
        self._load()
        found: set[str] = set()
        if not self.entries:
            return found
        for ng in full_ngrams | skills_ngrams:
            c = self.multi.get(ng)
            if c:
                found.add(c)
        for ng in skills_ngrams:
            c = self.single.get(ng)
            if c:
                found.add(c)
        return found

    def match_jd(self, required_ngrams: set[str], all_ngrams: set[str]) -> tuple[list[str], list[str]]:
        """(required, preferred) skills in a job text. One-word aliases are ignored."""
        self._load()
        req: list[str] = []
        pref: list[str] = []
        if not self.entries:
            return req, pref
        seen: set[str] = set()
        for ng in sorted(required_ngrams):
            c = self.multi.get(ng)
            if c and c not in seen:
                req.append(c)
                seen.add(c)
        for ng in sorted(all_ngrams):
            c = self.multi.get(ng)
            if c and c not in seen:
                pref.append(c)
                seen.add(c)
        return req, pref

    def canonical_for(self, raw: str) -> str | None:
        """Canonical extended skill for a typed skill name, or None."""
        self._load()
        key = " ".join(raw.lower().split())
        return self.multi.get(key) or self.single.get(key) or (
            next((c for c in (raw.strip(), raw.strip().capitalize()) if c in self.entries), None)
        )

    def ref(self, canonical: str) -> dict | None:
        self._load()
        e = self.entries.get(canonical)
        if not e:
            return None
        return {"standard_id": e["id"], "standard_label": canonical, "source": e["source"],
                "version": e["version"], "category": e.get("type", ""), "matched_by": "extended-layer"}


extended_skills = ExtendedSkills()
