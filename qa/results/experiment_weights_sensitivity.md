# Experiment: sensitivity of the score weights

5 seeds x 200 synthetic candidates (one job, ground truth known by construction). Rankings under other weights are compared with the baseline 40/25/15/10/10 ranking. Top-k = top 10%. AUC = how well the score separates qualified from not qualified.

Eligibility (pass/fail) does not use these weights; they affect the ranking only.

| Weights | Spearman | Kendall | Top-10% overlap | AUC |
|---|---|---|---|---|
| Baseline 40/25/15/10/10 | 1.000 | 1.000 | 1.00 | 1.000 |
| technical +10% | 1.000 | 1.000 | 1.00 | 1.000 |
| technical -10% | 1.000 | 1.000 | 1.00 | 1.000 |
| technical +25% | 1.000 | 1.000 | 1.00 | 1.000 |
| technical -25% | 0.989 | 0.960 | 1.00 | 1.000 |
| experience +10% | 1.000 | 1.000 | 1.00 | 1.000 |
| experience -10% | 1.000 | 1.000 | 1.00 | 1.000 |
| experience +25% | 1.000 | 1.000 | 1.00 | 1.000 |
| experience -25% | 1.000 | 1.000 | 1.00 | 1.000 |
| education +10% | 1.000 | 1.000 | 1.00 | 1.000 |
| education -10% | 1.000 | 1.000 | 1.00 | 1.000 |
| education +25% | 0.994 | 0.971 | 1.00 | 1.000 |
| education -25% | 1.000 | 1.000 | 1.00 | 1.000 |
| certification +10% | 1.000 | 1.000 | 1.00 | 1.000 |
| certification -10% | 1.000 | 1.000 | 1.00 | 1.000 |
| certification +25% | 1.000 | 1.000 | 1.00 | 1.000 |
| certification -25% | 1.000 | 1.000 | 1.00 | 1.000 |
| keyword +10% | 1.000 | 1.000 | 1.00 | 1.000 |
| keyword -10% | 1.000 | 1.000 | 1.00 | 1.000 |
| keyword +25% | 1.000 | 1.000 | 1.00 | 1.000 |
| keyword -25% | 1.000 | 1.000 | 1.00 | 1.000 |
| Ablation: without technical | 0.959 | 0.903 | 1.00 | 1.000 |
| Ablation: without experience | 1.000 | 1.000 | 1.00 | 1.000 |
| Ablation: without education | 0.897 | 0.816 | 0.96 | 0.859 |
| Ablation: without certification | 1.000 | 1.000 | 1.00 | 1.000 |
| Ablation: without keyword | 0.932 | 0.838 | 0.20 | 1.000 |
| Equal weights 20 each | 0.980 | 0.947 | 1.00 | 1.000 |
| Technical-heavy 60/15/10/5/10 | 1.000 | 1.000 | 1.00 | 1.000 |
| Experience-heavy 30/40/10/10/10 | 1.000 | 1.000 | 1.00 | 1.000 |
| Technical only | 0.746 | 0.630 | 0.14 | 0.741 |

Random weights (Dirichlet around the baseline, 2000 draws): Spearman mean 0.996 (5th percentile 0.986); Kendall mean 0.988; top-10% overlap mean 1.00 (5th percentile 1.00); AUC mean 1.000 (min 0.998, baseline 1.000).

Limits: synthetic candidates and one job; shows how stable the ranking is, not that these weights are the best for real recruiters (that needs human-labelled data).
