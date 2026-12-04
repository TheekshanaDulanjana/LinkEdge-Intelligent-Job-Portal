# ATS counterfactual fairness check (synthetic)

Generated: 2026-12-04

## 1. Name counterfactual (200 CV pairs x 6 name groups)
- Maximum score difference between identical CVs with different names: **0.00** points

## 2. Impact ratio (shortlist threshold 60.0, 500 random CVs per group)

| Group | Selection rate | Impact ratio |
|---|---|---|
| Sinhala (female) | 88.4% | 1.00 |
| Sinhala (male) | 86.4% | 0.98 |
| Tamil (female) | 86.6% | 0.98 |
| Tamil (male) | 88.2% | 1.00 |
| Muslim (female) | 87.2% | 0.99 |
| Muslim (male) | 86.4% | 0.98 |

Four-fifths rule (ratio < 0.80): no group flagged

## Limits
- Synthetic CVs; names are only a proxy for group membership.
- Tests name sensitivity and threshold effects, not real-world disparities or other proxies (university, address, gaps, language).
- Keyword scoring uses the whole CV text, so name tokens could in principle affect TF-IDF; the max difference above measures that.