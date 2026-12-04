import sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import parsing_benchmark as pb
from src.extractors.resume_extractor import extract_resume_data

fp, fn, cert_fp, cert_fn, titles = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), []
for i in range(200):
    text, gold = pb.gen_cv(i)
    p = extract_resume_data(text)
    ps, gs = pb.canon(p.skills + p.technologies), pb.canon(gold["skills"])
    for x in ps - gs: fp[x] += 1
    for x in gs - ps: fn[x] += 1
    pc, gc = {c.lower() for c in p.certifications}, {c.lower() for c in gold["certifications"]}
    for x in pc - gc: cert_fp[x] += 1
    for x in gc - pc: cert_fn[x] += 1
    if len(titles) < 6: titles.append((gold["job_title"], p.job_title))
print("skill FP", fp.most_common(12))
print("skill FN", fn.most_common(8))
print("cert FP", cert_fp.most_common(6))
print("cert FN", cert_fn.most_common(6))
print("titles", titles)
