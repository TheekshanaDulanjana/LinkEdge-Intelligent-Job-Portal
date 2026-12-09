"""Run one unittest module and save per-test results as JSON.
Usage (from a service folder): python run_unittest_module.py tests.test_rubric out.json
"""
import importlib, json, sys, time, unittest, os
sys.path.insert(0, os.getcwd())
name, out = sys.argv[1], sys.argv[2]
suite = unittest.defaultTestLoader.loadTestsFromName(name)
results = []

class R(unittest.TextTestResult):
    def startTest(self, t):
        self._t = time.time(); super().startTest(t)
    def _add(self, t, status, err=None):
        results.append({"test": t.id().split(".")[-1], "class": t.id().split(".")[-2],
                        "status": status, "ms": round((time.time() - self._t) * 1000),
                        "error": (str(err[1])[:300] if err else "")})
    def addSuccess(self, t): super().addSuccess(t); self._add(t, "PASS")
    def addFailure(self, t, e): super().addFailure(t, e); self._add(t, "FAIL", e)
    def addError(self, t, e): super().addError(t, e); self._add(t, "FAIL", e)
    def addSkip(self, t, r): super().addSkip(t, r); self._add(t, "SKIP")

res = unittest.TextTestRunner(resultclass=R, verbosity=0, stream=open(os.devnull, "w")).run(suite)
passed = sum(r["status"] == "PASS" for r in results)
json.dump({"file": name, "passed": passed, "total": len(results), "results": results},
          open(out, "w", encoding="utf-8"), indent=2)
print(f"{name}: {passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
