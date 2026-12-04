"""Minimal pytest-free runner: python qa/run_tests.py <module path> [results.json]
Runs every top-level test_* function and records pass/fail (used where pytest is not installed)."""
import importlib.util
import json
import sys
import time
import traceback

import os
sys.path.insert(0, os.getcwd())  # run from the service directory so `import main` / `src.*` resolve
path = sys.argv[1]
spec = importlib.util.spec_from_file_location("qa_target", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

results = []
for name in sorted(n for n in dir(mod) if n.startswith("test_")):
    t = time.time()
    try:
        getattr(mod, name)()
        results.append({"test": name, "status": "PASS", "ms": round((time.time() - t) * 1000)})
    except Exception:
        results.append({"test": name, "status": "FAIL", "ms": round((time.time() - t) * 1000),
                        "error": traceback.format_exc(limit=3)})

for r in results:
    print(f"{r['status']}  {r['test']}  ({r['ms']} ms)")
    if r["status"] == "FAIL":
        print(r["error"])
passed = sum(r["status"] == "PASS" for r in results)
print(f"\n{passed}/{len(results)} passed")
if len(sys.argv) > 2:
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump({"file": path, "passed": passed, "total": len(results), "results": results}, f, indent=2)
sys.exit(0 if passed == len(results) else 1)
