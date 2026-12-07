"""Runs the full QA run against the isolated QA stack and writes qa/results/full_qa_run.json
Usage (from repo root): QA_DB_URL=<jobportal_qa url> python qa/full_qa/run_all.py qa/full_qa/seed.out.json"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
import suite_auth, suite_jobs_apps, suite_ai, suite_misc, suite_extra  # noqa: registers cases
from manual_cases import register_manual  # noqa
register_manual()

seed = json.load(open(sys.argv[1]))
suite_auth.S.update(seed)
# The job service allows 50 new jobs per company per 24 h; age leftovers from earlier runs (QA database only) so every run starts clean.
harness.sql("UPDATE \"JobPosting\" SET \"createdAt\" = now() - interval '3 days' WHERE id NOT IN (%s, %s)", (seed["jobId"], seed["job2Id"]))
t0 = time.time()
harness.RESTART_BEFORE = {'REG-001','REG-013','VER-001','LOG-001','PWD-001','PRF-001','ADM-001','PRV-001'}
harness.RESTART_JOB_BEFORE = {'JOB-029', 'JOB-035', 'JOB-040'}
harness.run_all()
meta = [{k: v for k, v in c.items() if k != "fn"} for c in harness.CASES]
out = os.path.join(harness.HERE, "..", "results", "full_qa_run.json")
json.dump({"ran_at": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds": round(time.time() - t0), "cases": meta, "results": harness.RESULTS}, open(out, "w"), indent=1)
from collections import Counter
print(Counter(r["status"] for r in harness.RESULTS.values()))
