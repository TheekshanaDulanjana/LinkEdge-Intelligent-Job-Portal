# Justification of the score weights (40 / 25 / 15 / 10 / 10)

Reference numbers match `REFERENCES_IEEE.md`. Evidence: `qa/experiments/weights_sensitivity.py`, results in `qa/results/experiment_weights_sensitivity.{md,json}`.

## 1. What the weights do and do not do

The overall score is a **ranking aid**. Pass/fail eligibility (policy `eligibility-1.0`) is decided only by the job's own requirements and does not use the weights. So the weights can change the order of candidates, but they cannot make someone eligible or ineligible.

| Component | Weight | Why this place in the order |
|---|---|---|
| Technical skills | 40 | The most direct, job-related evidence: the skills the job lists as required. |
| Experience | 25 | Years of relevant work; second most direct evidence of ability to do the job. |
| Education | 15 | A weaker signal than demonstrated skill; often a minimum requirement rather than a differentiator. |
| Certifications | 10 | Useful but optional; many strong candidates have none. |
| Keyword similarity (TF-IDF) | 10 | A noisy, wording-dependent signal; kept low on purpose. |

**Honest statement:** these numbers are a design judgement, not values fitted to hiring-outcome data. No such data exists for this project. The thesis therefore argues for them in three ways: (a) the literature says exact weights matter less than choosing valid, correctly oriented predictors; (b) the order of importance follows job-relatedness; (c) the experiment below shows the ranking is stable around these values.

## 2. Literature support

- Dawes [17] showed that linear models with non-optimal ("improper") weights, including equal weights, predict about as well as optimally fitted ones and clearly better than unaided expert judgement, as long as the predictors are relevant and point in the right direction. Wainer [18] reached the same conclusion for regression coefficients in general. This supports using simple, transparent weights instead of a fitted black box.
- Sackett et al. [1] revised downward the validity of many selection methods, and found structured interviews to be the strongest predictor. This is a reason **not** to over-tune CV-score weights (CV screening evidence is modest) and a reason the system pairs the CV score with a structured, rubric-scored interview ([2], [3]).
- Mazurek and Strzalka [19] describe drawing many random weight vectors (Monte Carlo) to test how stable a multi-criteria ranking is. The experiment here follows that approach.

## 3. Sensitivity and ablation results

Setup: 5 seeds x 200 synthetic candidates, one job (Python, SQL, Docker, Git; 3+ years; bachelor's degree), ground truth known by construction. Each candidate is scored once by the real engine; the overall score is then recomputed under other weights and compared with the baseline ranking. Top-k = top 10%.

| Change to the weights | Spearman | Kendall tau-b | Top-10% overlap | AUC (qualified vs not) |
|---|---|---|---|---|
| Baseline 40/25/15/10/10 | 1.000 | 1.000 | 1.00 | 1.000 |
| Any single weight +/-10% | >= 0.999 | >= 0.99 | 1.00 | 1.000 |
| Any single weight +/-25% (worst case: technical -25%) | 0.989 | 0.960 | 1.00 | 1.000 |
| Equal weights (20 each) | 0.980 | 0.947 | 1.00 | 1.000 |
| 2,000 random weight vectors around the baseline (Dirichlet, concentration 50) | mean 0.996 (5th pct 0.986) | mean 0.988 | mean 1.00 | min 0.998 |
| Without education | 0.897 | 0.816 | 0.96 | 0.859 |
| Without technical | 0.959 | 0.903 | 1.00 | 1.000 |
| Technical only | 0.746 | 0.630 | 0.14 | 0.741 |

(The +/-10% row is summarised from the full table in the results file.)

What this shows:
1. **The ranking is robust to the exact numbers.** Moving any weight by a quarter, or drawing 2,000 random nearby weight vectors, leaves the ranking almost unchanged and the top 10% identical.
2. **Using several components matters.** Scoring by technical skills alone drops the separation of qualified from not-qualified candidates to AUC 0.74, and removing education drops it to 0.86. The generator includes candidates who list every required skill but lack the experience or degree; a single signal cannot rank them correctly. This supports a multi-component score.

## 4. What the experiment does not show

- It is **synthetic data and one job**. It shows stability, not that these are the best weights for real recruiters.
- Baseline AUC is 1.000, a ceiling effect of easy synthetic separation, so AUC is informative only where it falls (ablations).
- Removing experience or certifications changed nothing on this data. That is **not** evidence they are useless: in the generator experience is correlated with the other signals, and the generated CVs contain no certifications, so that component is never exercised.
- The "without keyword" run shows a low top-10% overlap (0.20). Many candidates tie on score at the top, so the top-k set depends on tie-breaking. It is a tie artefact, not a real ranking change (Spearman 0.93, tau 0.84).
- Equal weights perform almost the same as the chosen weights here, which is consistent with [17] and [18]: the chosen weights are defensible, not uniquely optimal.

## 5. What would make this stronger (future work)

Collect recruiter-labelled rankings for real CV and job pairs (the labelling tool and agreement metrics are listed as recommendations). Then (a) report agreement of the score with human rankings (Spearman, Kendall, precision@k), (b) fit weights by pairwise ranking or regularised regression and compare them with 40/25/15/10/10, (c) repeat the sensitivity analysis on several jobs and fields.

## 6. Viva answers

- *"Why 40/25/15/10/10?"* Ordered by how directly each signal relates to doing the job; the exact values are a judgement, supported by [17], [18] (weights matter little for valid predictors) and tested by sensitivity analysis.
- *"What if the weights are wrong?"* Moving any weight by 25%, or 2,000 random nearby vectors, changes the ranking very little (tau 0.99 on average). And the weights never decide eligibility.
- *"Did you validate them on real data?"* No. They are not fitted to hiring outcomes. This is stated as a limitation and the recruiter-label study is the next step.
