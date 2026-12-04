# AI risk register (NIST AI RMF 1.0 functions; ISO/IEC 42001 clause mapping)

Date: 2026-12-05. Scope: ATS eligibility engine, LLM ranking aid, practice-interview AI. Status values are what the code and tests show today.

| # | Risk | Likelihood / impact | Control in place | Evidence | Residual / next step | RMF | ISO 42001 |
|---|---|---|---|---|---|---|---|
| R1 | Unfair outcome for a protected group | Med / High | Protected attributes not used; counterfactual name test; impact-ratio check; human decides | `bias_check_report.md` (0.00 diff, ratios 0.98-1.00) | Synthetic only. Needs real-data adverse-impact review | Measure | 6.1, 9.1 |
| R2 | Wrong or false rejection reason | Med / High | Reasons validated against candidate data; non-merit reasons refused; deterministic message; audit hash | `test_truthful_decisions.py` (14 tests) | Skill-name mismatches can still cause a wrong "missing skill": human confirms | Manage | 8.1 |
| R3 | Solely automated rejection | Was High | Auto-reject removed; failing candidates flagged `needsHumanReview` | `screening.service.ts`; GDPR Art.22 / PDPA s.18 | Frontend flag display for recruiters still basic | Govern | 5.2, 8.1 |
| R4 | Prompt injection in CV or answers | High / Med | Isolation tags, detection and flag, no LLM in decisions, no tools | `test_injection.py` (6 tests) | Pattern list not exhaustive; live red-team against Gemini not run | Manage | 8.2 |
| R5 | LLM score inflated or inconsistent | Med / Med | Score derived from BARS rating; clamped; advisory only | `test_rubric.py`, `test_injection.py` | No human-rater reliability study yet | Measure | 9.1 |
| R6 | Weights not validated | High / Med | Score not used for decisions; documented | Model card | Validate with 3-5 human raters (Spearman / nDCG) | Measure | 9.1 |
| R7 | Candidate unaware of AI use | Med / Med | Notice shown on apply; acceptance time stored | `ApplicationModal.tsx`, `aiNoticeAcceptedAt` | Wording to be reviewed against PDPA notice requirements | Govern | 7.4 |
| R8 | No way to contest a decision | Med / High | "Ask a person to review" button; company notified; logged | `request-review` endpoint | Company-side review screen is basic | Manage | 8.1 |
| R9 | Personal data kept too long / not erasable | Med / High | Account deletion exists; data export endpoint added | `DELETE /auth/account`, `GET /applications/me/data-export` | Retention periods not defined or enforced; audit rows keep pseudonymous IDs | Manage | 7.5, A.7 |
| R10 | Third-party LLM processes CV text | Med / High | Input length caps; no direct identifiers required in prompts (not verified for every prompt) | - | Confirm data-processing terms with the LLM provider; avoid sending contact details | Govern | A.10 |
| R11 | Model / library obsolescence | High / Low | Noted | `google-generativeai` is end of life | Migrate to `google-genai` | Manage | 8.1 |
| R12 | Taxonomy gaps (modern tools missing) | High / Med | 47% mapped to ESCO/O*NET; the rest labelled custom | `taxonomy_coverage_report.md` | Lightcast access pending | Map | 6.1 |
| R13 | Over-reliance on scores by recruiters | Med / Med | Score labelled "ranking aid"; evidence shown per criterion | `eligibility.score_role` | Recruiter guidance / training not written | Govern | 7.3 |

## Roles
Author = system owner and developer. A named reviewer (supervisor or HR practitioner) should sign this register before deployment: **not yet done**.

## Review cadence
Re-run `parsing_benchmark.py`, `bias_check.py` and the test suites on every change to the taxonomy, extractor, prompts or policy (CI does the tests).
