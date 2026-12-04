"""Regression gate: parsing accuracy on the synthetic gold set must not drop (CI)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
os.environ.setdefault("GEMINI_API_KEY", "x")

import parsing_benchmark as pb


def test_parsing_accuracy_floor():
    r = pb.evaluate([pb.gen_cv(i) for i in range(60)])
    assert r["skills_r"] >= 0.95
    assert r["skills_f1"] >= 0.90
    assert r["certs_f1"] >= 0.90
    assert r["edu_acc"] >= 0.95
    assert r["exp_within1"] >= 0.80
