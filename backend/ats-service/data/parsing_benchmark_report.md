# CV parsing accuracy benchmark

Method: field-level precision / recall / F1 against gold annotations (information-extraction practice).
Skills are compared after normalisation to the project's canonical names. Experience: mean absolute error in years and share within +/-1 year.

| Set | CVs | Skill P (excl. implied) | Skill R | Skill F1 | Cert F1 | Exp MAE (y) | Exp within 1y | Education level acc | Job title acc |
|---|---|---|---|---|---|---|---|---|---|
| Synthetic (200, seed 7) | 200 | 0.87 (0.99) | 1.00 | 0.93 | 0.96 | 0.52 | 88% | 100% | 100% |

> No real labelled CVs found in data/benchmark/real/. Add anonymised CVs (.txt + .json label) and re-run: real-data numbers are the ones that count.

Most-missed skills (synthetic): 

Limits: synthetic CVs are cleaner than real ones (no tables, columns, scans, typos, non-English text), so these numbers are an upper bound for real-world accuracy.