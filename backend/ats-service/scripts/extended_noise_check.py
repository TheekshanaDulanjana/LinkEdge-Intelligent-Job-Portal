"""Show which skills the extended ESCO/O*NET layer adds to the synthetic benchmark CVs.
Used to review noise: python scripts/extended_noise_check.py"""
import os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
os.environ.setdefault("GEMINI_API_KEY", "x")
import parsing_benchmark as pb
from src.taxonomy.extended_skills import extended_skills
from src.extractors.resume_extractor import extract_resume_data

cnt = collections.Counter()
n = 60
for i in range(n):
    text = pb.gen_cv(i)[0]
    if isinstance(text, dict):
        text = text.get("text") or text.get("raw_text") or str(text)
    parsed = extract_resume_data(text)
    for s in parsed.skills:
        if s in extended_skills.entries:
            cnt[s] += 1
print("distinct extended skills found:", len(cnt))
for s, c in cnt.most_common(60):
    e = extended_skills.entries[s]
    print(f"{c:3d}  {s}  [{e['source']}]")

