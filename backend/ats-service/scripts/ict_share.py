"""Estimate how much of the skill vocabulary is ICT (information and communication technology).
ESCO: skill is ICT if it sits under group ISCED-F 06 (ICTs) or S5 (working with computers), or is in the
ESCO digital skills collection. O*NET: software categories that are computing tools.
Run: python scripts/ict_share.py"""
import csv, json, collections, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
D = ROOT / "data"
ext = json.loads((D / "extended_skills.json").read_text(encoding="utf-8"))["entries"]

rd = lambda p: csv.DictReader(open(p, encoding="utf-8-sig", newline=""))
code_of = {r["conceptUri"]: r.get("code", "") for r in rd(D / "esco/skillGroups_en.csv")}
parents = collections.defaultdict(list)
for r in rd(D / "esco/broaderRelationsSkillPillar_en.csv"):
    parents[r["conceptUri"]].append(r["broaderUri"])
digital = {r["conceptUri"] for r in rd(D / "esco/digitalSkillsCollection_en.csv")}

def is_ict_group(uri):
    c = code_of.get(uri, "")
    return c == "S5" or c.startswith("S5.") or c == "06" or c.startswith("06") or "isced-f/06" in uri

def ict_esco(uri, seen=None):
    seen = seen or set()
    if uri in seen: return False
    seen.add(uri)
    if is_ict_group(uri): return True
    return any(ict_esco(p, seen) for p in parents.get(uri, []))

esco = [v for v in ext.values() if v["source"] == "ESCO"]
esco_ict = sum(1 for v in esco if v["id"] in digital or ict_esco(v["id"]))

IT_ELEMENTS = ("development environment", "data base", "object or component", "operating system", "web ",
               "program testing", "network", "transaction security", "business intelligence", "information retrieval",
               "expert system", "analytical or scientific", "graphics or photo", "computer aided design", "industrial control",
               "enterprise resource", "customer relationship", "document management", "project management",
               "word processing", "presentation", "calendar", "map creation", "geographic")
CORE = ("development environment", "data base", "object or component", "operating system", "web ", "program testing",
        "network", "transaction security", "business intelligence")
first = {}
for r in rd(next((D / "onet").rglob("software_skills.csv"))):
    first.setdefault(r["Workplace Example"].strip(), collections.Counter())[r["Element Name"]] += 1
onet = [k for k, v in ext.items() if v["source"] == "O*NET"]
core = sum(1 for k in onet if any(t in first.get(k, collections.Counter({"": 1})).most_common(1)[0][0].lower() for t in CORE))
print(json.dumps({"esco_extended": len(esco), "esco_ict": esco_ict, "onet_extended": len(onet), "onet_core_it": core}, indent=1))
