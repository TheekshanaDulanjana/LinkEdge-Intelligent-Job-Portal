"""Experiment: are the ATS score weights (40/25/15/10/10) a fragile choice?

The overall score is a ranking aid; pass/fail eligibility does not use the weights (policy eligibility-1.0).
So the question is: how much does the RANKING of candidates change if the weights change?

Method (all offline, deterministic seeds):
  1. Score synthetic candidates once with the real engine (same generator as ats_vs_keyword.py) and keep the five
     component scores. Ground truth (qualified or not) is known by construction.
  2. Re-compute the overall score under other weights and compare rankings with the baseline:
       - Spearman rho and Kendall tau between baseline ranking and the new ranking
       - overlap of the top-k (k = 10% of candidates)
       - AUC of the score for separating qualified from not qualified (ground truth)
  3. Perturbations: each weight +/-10% and +/-25% (relative, then renormalised); ablation (one component removed,
     rest renormalised); equal weights; two alternative schemes; 2,000 random weight vectors drawn from a
     Dirichlet distribution centred on the baseline (concentration 50).
Run from backend/ats-service:
    venv\\Scripts\\python.exe ..\\..\\qa\\experiments\\weights_sensitivity.py
Writes qa/results/experiment_weights_sensitivity.{json,md}.  Limit: synthetic candidates, one job.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.getcwd())
import ats_vs_keyword as base                                   # noqa: E402  (also seeds + imports the engine)
from src.extractors.job_extractor import extract_job_requirements   # noqa: E402
from src.extractors.resume_extractor import extract_resume_data     # noqa: E402
from src.matching.ats_engine import ats_engine                       # noqa: E402
from src.normalizers.skill_normalizer import skill_normalizer        # noqa: E402
import random                                                        # noqa: E402

COMPONENTS = ["technical", "experience", "education", "certification", "keyword"]
W0 = np.array([ats_engine.WEIGHTS[c] for c in COMPONENTS])
SEEDS = [11, 22, 33, 44, 55]
N_PER_SEED = 200
TOPK = 0.10


def collect(seed):
    random.seed(seed)
    job = extract_job_requirements(base.JOB_TITLE, base.JOB_DESC, base.JOB_REQ)
    rows, truth = [], []
    for i in range(N_PER_SEED):
        c = base.make_candidate(i)
        res = ats_engine.calculate(extract_resume_data(skill_normalizer.clean_text(c["cv"])), job)
        b = res.breakdown
        rows.append([b.technical_score, b.experience_score, b.education_score, b.certification_score, b.keyword_score])
        truth.append(c["qualified"])
    return np.array(rows, dtype=float), np.array(truth, dtype=bool)


def ranks(x):
    order = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    r[order] = np.arange(len(x))
    # average ties
    _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    sums = np.bincount(inv, weights=r)
    return (sums / cnt)[inv]


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    if ra.std() == 0 or rb.std() == 0:
        return 1.0
    return float(np.corrcoef(ra, rb)[0, 1])


def kendall(a, b):
    n = len(a)
    da = np.sign(a[:, None] - a[None, :])
    db = np.sign(b[:, None] - b[None, :])
    iu = np.triu_indices(n, 1)
    x, y = da[iu], db[iu]
    conc = float((x * y > 0).sum())
    disc = float((x * y < 0).sum())
    denom = np.sqrt(float((x != 0).sum()) * float((y != 0).sum()))      # tau-b: pairs not tied in each ranking
    return 1.0 if denom == 0 else (conc - disc) / denom


def topk_overlap(a, b, k):
    ta, tb = set(np.argsort(-a, kind="mergesort")[:k]), set(np.argsort(-b, kind="mergesort")[:k])
    return len(ta & tb) / k


def auc(score, truth):
    r = ranks(score)
    n1, n0 = truth.sum(), (~truth).sum()
    return float((r[truth].sum() - n1 * (n1 - 1) / 2) / (n1 * n0))


def norm(w):
    w = np.clip(np.array(w, dtype=float), 0, None)
    return w / w.sum()


def evaluate(S, truth, w, base_score):
    s = S @ norm(w)
    k = max(1, int(len(s) * TOPK))
    return {"spearman": spearman(base_score, s), "kendall": kendall(base_score, s),
            "topk_overlap": topk_overlap(base_score, s, k), "auc": auc(s, truth)}


def mean_dicts(ds):
    return {k: float(np.mean([d[k] for d in ds])) for k in ds[0]}


def main():
    data = [collect(s) for s in SEEDS]
    schemes = {"Baseline 40/25/15/10/10": W0}
    for i, c in enumerate(COMPONENTS):
        for pct in (10, 25):
            for sign in (+1, -1):
                w = W0.copy()
                w[i] *= 1 + sign * pct / 100
                schemes[f"{c} {'+' if sign > 0 else '-'}{pct}%"] = w
    for i, c in enumerate(COMPONENTS):                     # ablation
        w = W0.copy()
        w[i] = 0
        schemes[f"Ablation: without {c}"] = w
    schemes["Equal weights 20 each"] = np.ones(5)
    schemes["Technical-heavy 60/15/10/5/10"] = np.array([60, 15, 10, 5, 10])
    schemes["Experience-heavy 30/40/10/10/10"] = np.array([30, 40, 10, 10, 10])
    schemes["Technical only"] = np.array([1, 0, 0, 0, 0])

    results = {}
    for name, w in schemes.items():
        per = []
        for S, truth in data:
            per.append(evaluate(S, truth, w, S @ norm(W0)))
        results[name] = mean_dicts(per)

    rng = np.random.default_rng(2026)
    draws = rng.dirichlet(W0 * 50, size=2000)
    mc = {"spearman": [], "kendall": [], "topk_overlap": [], "auc": []}
    for S, truth in data:
        bs = S @ norm(W0)
        sub = draws[:400]                                      # Kendall is O(n^2): use 400 draws per seed
        for w in sub:
            e = evaluate(S, truth, w, bs)
            for k in mc:
                mc[k].append(e[k])
    mc_summary = {k: {"mean": float(np.mean(v)), "min": float(np.min(v)), "p5": float(np.percentile(v, 5))}
                  for k, v in mc.items()}
    mc_summary["draws"] = len(mc["auc"])
    base_auc = results["Baseline 40/25/15/10/10"]["auc"]

    out = {"seeds": SEEDS, "candidates_per_seed": N_PER_SEED, "topk_fraction": TOPK,
           "baseline_weights": dict(zip(COMPONENTS, W0.tolist())), "schemes": results,
           "monte_carlo_dirichlet": mc_summary, "baseline_auc": base_auc}
    res = os.path.join(HERE, "..", "results")
    os.makedirs(res, exist_ok=True)
    with open(os.path.join(res, "experiment_weights_sensitivity.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    lines = ["# Experiment: sensitivity of the score weights\n",
             f"{len(SEEDS)} seeds x {N_PER_SEED} synthetic candidates (one job, ground truth known by construction). "
             "Rankings under other weights are compared with the baseline 40/25/15/10/10 ranking. "
             f"Top-k = top {int(TOPK*100)}%. AUC = how well the score separates qualified from not qualified.\n",
             "Eligibility (pass/fail) does not use these weights; they affect the ranking only.\n",
             "| Weights | Spearman | Kendall | Top-10% overlap | AUC |", "|---|---|---|---|---|"]
    for n, r in results.items():
        lines.append(f"| {n} | {r['spearman']:.3f} | {r['kendall']:.3f} | {r['topk_overlap']:.2f} | {r['auc']:.3f} |")
    m = mc_summary
    lines += ["", f"Random weights (Dirichlet around the baseline, {m['draws']} draws): "
              f"Spearman mean {m['spearman']['mean']:.3f} (5th percentile {m['spearman']['p5']:.3f}); "
              f"Kendall mean {m['kendall']['mean']:.3f}; top-10% overlap mean {m['topk_overlap']['mean']:.2f} "
              f"(5th percentile {m['topk_overlap']['p5']:.2f}); AUC mean {m['auc']['mean']:.3f} "
              f"(min {m['auc']['min']:.3f}, baseline {base_auc:.3f}).",
              "", "Limits: synthetic candidates and one job; shows how stable the ranking is, not that these weights "
              "are the best for real recruiters (that needs human-labelled data)."]
    with open(os.path.join(res, "experiment_weights_sensitivity.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
