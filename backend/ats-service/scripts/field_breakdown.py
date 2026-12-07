"""Break the extended vocabulary down by field (ESCO top groups, O*NET software categories).
Run: python scripts/field_breakdown.py"""
import csv, json, collections, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
ext = json.loads((D / "extended_skills.json").read_text(encoding="utf-8"))["entries"]
rd = lambda p: csv.DictReader(open(p, encoding="utf-8-sig", newline=""))
code = {r["conceptUri"]: r.get("code", "") for r in rd(D / "esco/skillGroups_en.csv")}
label = {r["conceptUri"]: r["preferredLabel"] for r in rd(D / "esco/skillGroups_en.csv")}
par = collections.defaultdict(list)
for r in rd(D / "esco/broaderRelationsSkillPillar_en.csv"):
    par[r["conceptUri"]].append(r["broaderUri"])

def top(uri, depth=0, seen=None):
    """first ancestor whose code is a top-level group: S1..S8 or a 2-digit ISCED-F field (knowledge)"""
    seen = seen or set()
    if uri in seen or depth > 12: return None
    seen.add(uri)
    c = code.get(uri, "")
    if c and (len(c) == 2 and c[0] == "S" or (c.isdigit() and len(c) == 2)):
        return uri
    for p in par.get(uri, []):
        t = top(p, depth + 1, seen)
        if t: return t
    return None

cnt = collections.Counter()
for v in ext.values():
    if v["source"] == "ESCO":
        t = top(v["id"])
        cnt[(code.get(t, "?") + " " + label.get(t, "other")) if t else "other / unclassified"] += 1
print("ESCO extended by top group:")
for k, n in cnt.most_common(30): print(f"  {n:5d}  {k}")

first = {}
for r in rd(next((D / "onet").rglob("software_skills.csv"))):
    first.setdefault(r["Workplace Example"].strip(), collections.Counter())[r["Element Name"]] += 1
oc = collections.Counter(first[k].most_common(1)[0][0] for k, v in ext.items() if v["source"] == "O*NET" and k in first)
print("O*NET extended by software category (top 15):")
for k, n in oc.most_common(15): print(f"  {n:5d}  {k}")
