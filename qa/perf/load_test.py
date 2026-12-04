"""HTTP load test for the ATS scoring endpoint (no DB, no external calls).

Usage: python qa/perf/load_test.py [base_url] [seconds_per_level]
Starts nothing itself: run the ATS service first (see qa/README.md). Reports p50/p95/p99 latency,
throughput and error rate at several concurrency levels and writes qa/results/perf_ats.json + .md.
"""
import json
import os
import statistics
import sys
import threading
import time

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:18003"
SECONDS = float(sys.argv[2]) if len(sys.argv) > 2 else 15
KEY = os.environ.get("INTERNAL_SERVICE_KEY", "qa-internal-key-0123456789-abcdefghijklmnop")
LEVELS = [1, 5, 10, 25]
SLO_P95_MS = 500      # target: 95% of scoring calls under 500 ms
SLO_ERR_PCT = 1.0     # target: under 1% errors

CV = (
    "Nimal Perera\nBackend Software Engineer\n\nSUMMARY\nBackend engineer with 4 years of experience building REST APIs.\n\n"
    "SKILLS\nPython, SQL, Docker, Git, PostgreSQL, FastAPI, Linux\n\nEXPERIENCE\nBackend Developer, Acme Software (2020 - 2024)\n"
    "- Built Python REST APIs and PostgreSQL data pipelines.\n- Containerised services with Docker and Git workflows.\n\n"
    "EDUCATION\nBSc (Hons) in Information Technology, 2020\n"
)
PAYLOAD = {
    "candidate_id": "perf", "job_id": "perf-job", "job_title": "Backend Developer",
    "job_description": "Build and maintain REST APIs and data pipelines.",
    "job_requirements": "Required skills: Python, SQL, Docker, Git. 3+ years backend experience. Bachelor's degree in IT.",
    "cv_text": CV,
}
URL = f"{BASE}/api/v1/ats/analyze-candidate"
HEAD = {"X-Service-Key": KEY}


def worker(stop_at, lat, errs):
    s = requests.Session()
    while time.time() < stop_at:
        t = time.perf_counter()
        try:
            r = s.post(URL, json=PAYLOAD, headers=HEAD, timeout=30)
            ok = r.status_code == 200 and r.json().get("has_resume") is True
        except Exception:
            ok = False
        lat.append((time.perf_counter() - t) * 1000)
        if not ok:
            errs.append(1)


def pct(data, p):
    d = sorted(data)
    return d[min(len(d) - 1, int(round(p / 100 * len(d) + 0.5)) - 1)]


def run_level(c):
    lat, errs = [], []
    stop = time.time() + SECONDS
    ts = [threading.Thread(target=worker, args=(stop, lat, errs)) for _ in range(c)]
    t0 = time.time()
    [t.start() for t in ts]
    [t.join() for t in ts]
    dur = time.time() - t0
    n = len(lat)
    return {
        "concurrency": c, "requests": n, "rps": round(n / dur, 1),
        "p50_ms": round(statistics.median(lat), 1), "p95_ms": round(pct(lat, 95), 1),
        "p99_ms": round(pct(lat, 99), 1), "max_ms": round(max(lat), 1),
        "error_pct": round(100 * len(errs) / n, 2),
    }


def main():
    requests.post(URL, json=PAYLOAD, headers=HEAD, timeout=30)  # warm-up
    rows = [run_level(c) for c in LEVELS]
    for r in rows:
        r["slo_met"] = r["p95_ms"] <= SLO_P95_MS and r["error_pct"] <= SLO_ERR_PCT
        print(r)
    out = {"endpoint": "POST /api/v1/ats/analyze-candidate", "seconds_per_level": SECONDS,
           "slo": {"p95_ms": SLO_P95_MS, "error_pct": SLO_ERR_PCT}, "levels": rows}
    here = os.path.dirname(os.path.abspath(__file__))
    res = os.path.join(here, "..", "results")
    os.makedirs(res, exist_ok=True)
    with open(os.path.join(res, "perf_ats.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    with open(os.path.join(res, "perf_ats.md"), "w", encoding="utf-8") as f:
        f.write(f"# ATS scoring load test\n\nEndpoint: `{out['endpoint']}` - {SECONDS:.0f} s per level. "
                f"SLO: p95 <= {SLO_P95_MS} ms, errors <= {SLO_ERR_PCT}%.\n\n"
                "| Concurrency | Requests | RPS | p50 ms | p95 ms | p99 ms | Max ms | Errors % | SLO |\n|---|---|---|---|---|---|---|---|---|\n")
        for r in rows:
            f.write(f"| {r['concurrency']} | {r['requests']} | {r['rps']} | {r['p50_ms']} | {r['p95_ms']} | "
                    f"{r['p99_ms']} | {r['max_ms']} | {r['error_pct']} | {'PASS' if r['slo_met'] else 'FAIL'} |\n")


if __name__ == "__main__":
    main()
