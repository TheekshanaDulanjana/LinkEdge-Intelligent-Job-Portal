"""Standard-taxonomy mapping tests. Run: venv\Scripts\python.exe -m unittest tests.test_standard_taxonomy -v"""
import unittest

from src.taxonomy.skill_taxonomy import SKILL_TAXONOMY
from src.taxonomy import standard_skills as ss
from src.normalizers.skill_normalizer import skill_normalizer


import os as _os
_ESCO = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "data", "esco")


@unittest.skipUnless(_os.path.isdir(_ESCO) and _os.listdir(_ESCO),
                     "ESCO/O*NET raw data is licensed/large and not stored in git (see data/ATTRIBUTION.md)")
class StandardTaxonomyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = ss.load_all()
        cls.result = ss.map_taxonomy(SKILL_TAXONOMY, cls.entries)

    def test_datasets_loaded(self):
        sources = {e["source"] for e in self.entries}
        self.assertIn("ESCO", sources)
        self.assertIn("O*NET", sources)

    def test_known_skills_mapped_with_source_and_version(self):
        for skill in ("Python", "Docker", "Machine Learning"):
            ref = self.result["mapping"].get(skill)
            self.assertIsNotNone(ref, skill)
            self.assertTrue(ref["standard_id"])
            self.assertTrue(ref["source"])
            self.assertTrue(ref["version"])

    def test_no_alias_only_mapping_is_accepted_automatically(self):
        for ref in self.result["mapping"].values():
            self.assertTrue(ref["matched_by"] == "canonical" or ref["matched_by"].startswith("alias-reviewed:"))

    def test_known_bad_mappings_not_present(self):
        # ESCO "computer vision" lists tools in alt labels; they must not map to it.
        for skill in ("OpenCV", "Shell"):
            ref = self.result["mapping"].get(skill)
            if ref:
                self.assertNotEqual(ref["standard_label"].lower(), "computer vision")

    def test_every_skill_is_mapped_or_listed_custom(self):
        self.assertEqual(self.result["mapped"] + self.result["unmapped_count"],
                         self.result["total_skills"])

    def test_normalizer_exposes_standard_ref(self):
        self.assertIsNotNone(skill_normalizer.standard_ref("Python"))
        self.assertIsNone(skill_normalizer.standard_ref("Definitely Not A Skill"))


if __name__ == "__main__":
    unittest.main()