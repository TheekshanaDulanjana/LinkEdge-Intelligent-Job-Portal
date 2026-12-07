"""
Text cleaning and skill name normalization utilities.
Uses the skill taxonomy for canonical name resolution.
"""

import re
from src.taxonomy.skill_taxonomy import _ALIAS_TO_CANONICAL


class SkillNormalizer:

    def normalize_skill(self, raw: str) -> str:
        """Map a raw skill string to its canonical name via the taxonomy."""
        cleaned = raw.strip().lower()
        cleaned = re.sub(r"[^\w\s.#+\-/]", "", cleaned).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        if cleaned in _ALIAS_TO_CANONICAL:
            return _ALIAS_TO_CANONICAL[cleaned]
        # not in the curated taxonomy: try the full ESCO / O*NET layer, else keep the typed name
        from src.taxonomy.extended_skills import extended_skills
        return extended_skills.canonical_for(cleaned) or raw.strip().title()

    def standard_ref(self, canonical: str) -> dict | None:
        """Published-standard reference (ESCO / O*NET / Lightcast) for a canonical skill, or None if custom."""
        from src.taxonomy.standard_skills import get_standard_ref
        return get_standard_ref(canonical)

    def normalize_skills_list(self, skills: list[str]) -> list[str]:
        """Normalize a list and remove duplicates while preserving order."""
        normalized = [self.normalize_skill(s) for s in skills if s.strip()]
        seen:   set[str]  = set()
        result: list[str] = []
        for skill in normalized:
            key = skill.lower()
            if key not in seen:
                seen.add(key)
                result.append(skill)
        return result

    def clean_text(self, text: str) -> str:
        """Sanitize raw extracted document text."""
        text = re.sub(r"\r\n", "\n", text)
        text = re.sub(r"\r",   "\n", text)
        # Remove non-printable control characters (keep \n \t)
        text = re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]", "", text)
        # Collapse multiple blank lines to one
        text = re.sub(r"\n{3,}", "\n\n", text)
        # Collapse horizontal whitespace
        text = re.sub(r"[ \t]{2,}", " ", text)
        # Normalize common CV bullet symbols to a dash
        text = re.sub(r"[•·■□▪▸►◆✓✔×▶]", "-", text)
        return text.strip()


skill_normalizer = SkillNormalizer()