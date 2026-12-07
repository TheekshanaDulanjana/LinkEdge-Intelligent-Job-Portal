# SkillSync / LinkEdge - Outcomes, Insights, Conclusions and Recommendations

2026-12-05 - O.P.T. Dulanjana (D/BIT/23/0026), BSc (Hons) IT, KDU. Evidence is in `qa/results/`, `docs/qa/`, `docs/governance/`, `docs/security/`, `docs/accessibility/`. Numbers cite [n] in `REFERENCES_IEEE.md`.

## 1. Problem and objectives

Problem: recruiters in a small market screen large CV piles by hand or by crude keyword filters, and applicants receive no usable reason when rejected. Automated screening in this setting also carries legal and fairness risk [9]-[12].

| # | Objective | Outcome (evidence) | Met? |
|---|---|---|---|
| O1 | Match CVs to jobs on the job's own requirements, not only keywords | Eligibility policy (skills, years, degree) + ranking score. On 300 labelled synthetic CVs: keyword baseline precision 0.55 (124 false accepts), ATS precision 1.00 / recall 1.00 | Met on synthetic data; real-data accuracy unknown |
| O2 | Give rejected applicants a true reason | Reasons accepted only when the CV data supports them; non-merit reasons refused: 3 API tests + 14 unit tests pass, 0 unsupported reasons accepted | Met (unit + API + E2E tests) |
| O3 | Keep a human in every adverse decision | Auto-reject removed; low score only flags; REJECTED only via gated endpoint (DEF-023, -025) | Met (E2E: 0 auto-rejections; weak-CV flag check skipped, DEF-040) |
| O4 | Make decisions auditable | sha256-sealed record per decision, verify endpoint, `DecisionAudit` table | Met (unit tests) |
| O5 | Ground skills and interview questions in published standards | ESCO v1.2.1 + O*NET 31.0 mapping of the curated skills (6 tests), plus an extension layer with the full ESCO and O*NET vocabulary plus GitHub Linguist languages and Stack Overflow tags (23,528 more skills: 13,161 ESCO + 8,320 O*NET + 546 Linguist + 1,501 Stack Overflow) so skills in non-IT fields and current developer tools are recognised (10 tests); experience, education and certification points are scaled down when few required skills match (an accountant CV now scores 20.5 "Low match" for a developer job, not "Fair"); questions carry source tags, unverifiable ones marked UNVERIFIED | Taxonomy met; question grounding mechanism met, live coverage not measured |
| O6 | Resist manipulation through CV/answer text | Untrusted-input isolation + detection; scorer unchanged by injected instructions (7 tests) | Met for tested attacks; adaptive attacks untested |
| O7 | Be fast enough to use interactively | p95 244 ms at 25 concurrent clients, 0% errors, about 100 req/s on one process | Met |
| O8 | Be accessible and discoverable | WCAG 2.2 AA axe audit of public pages; JobPosting JSON-LD | Met for public pages |
| O9 | Be usable | Usability test with real users not yet done | Not evaluated |

## 2. Experiments and insights

E1 - ATS vs naive keywords (`qa/results/experiment_ats_vs_keyword.md`). Setup: 300 generated CVs, 50% qualified by construction, wording traps (negation, "currently learning", layout). Keyword rule (>= 75% of keywords anywhere in text): precision 0.547, recall 1.0, F1 0.708, accuracy 0.587. SkillSync: 1.0 / 1.0 / 1.0 / 1.0. Insight: keyword search cannot tell having a skill from mentioning it, so it over-accepts. Caveat: the author wrote both the CVs and the engine's rules, so the perfect score is an upper bound; the first run exposed two real issues (DEF-035, DEF-036) that first gave recall 0.00 (extra inferred required skills) and then 0.10 (PostgreSQL/GitHub not counted as SQL/Git) until the test job and alias lists were made explicit.

E2 - Rejection-reason integrity. 14 unit + 3 API tests; strong candidate cannot be rejected for "Missing required technical skills"; salary/culture-fit/budget refused for everyone. Insight: constraining the reason to evidence removes the biggest legal risk without removing recruiter discretion about who to reject.

E3 - Counterfactual fairness (`data/bias_check_report.md`): identical CVs with different names (Sinhala, Tamil, Muslim; male/female) receive identical scores (maximum difference 0.00), and selection-rate impact ratios are 0.98-1.00 against the 0.80 four-fifths threshold on synthetic pools of 500 per group [13]. Insight: the scorer does not use names; this does not prove fairness on real populations.

E4 - Parsing benchmark (`data/parsing_benchmark_report.md`, 200 synthetic CVs): skill precision 0.87 (0.99 excluding implied skills), recall 1.00, F1 0.93; certification F1 0.96; experience error 0.52 years (88% within 1 year); education level 100%; job title 100%. Real CVs are messier, so these are upper bounds. Enforced by a test floor. Insight: the benchmark initially had faulty gold labels (DEF-031); evaluation data needs review as much as code.

E5 - Performance (`qa/results/perf_ats.md`): latency grows linearly with concurrency (CPU-bound single process); capacity about 100 scores/s. Insight: scaling needs multiple workers, not code changes; rare 2 s outliers (DEF-034) need profiling.

E6 - Time saved (estimate, not measured with users): scoring and ranking a 100-applicant pile takes about 1 s of compute versus an assumed 3-5 minutes of manual CV reading per applicant (5-8 hours). This is an assumption to be replaced by the usability study.

E7 - Interview question provenance: with a stubbed model 4 of 7 questions were UNVERIFIED and 1 grounded in an O*NET task, so the claim "all questions are standards-grounded" is NOT supported; only "ungrounded questions are detected and marked" is.

## 3. Conclusions

1. The project shows that an AI-assisted hiring workflow can be built so that automation ranks and flags while people decide, and so every adverse decision has a truthful, evidence-based reason and a tamper-evident record. This is the main contribution beyond a keyword matcher.
2. The measured advantages over keyword matching are demonstrated only on synthetic data; they establish correct behaviour on controlled cases, not real-world accuracy.
3. Governance, security and accessibility controls map to recognised frameworks [8]-[16], but compliance with a law or standard is not certified by this work.
4. Testing and review found and fixed 14 defects (3 critical) in this phase, the most serious (DEF-041, a rejection-gate bypass) only by the database-backed end-to-end run; 5 remain open and are listed with plans.

## 4. Recommendations (prioritised)

| Priority | Recommendation | Links to |
|---|---|---|
| 1 | Run the usability study (5-10 participants, SUS, task success) and replace the time-saved estimate with measured data | O9, E6 |
| 2 | Collect 50-100 real, consented, anonymised CVs with two human labels; re-measure parsing and eligibility; report inter-rater agreement | O1, E1, E4 |
| 3 | Validate scoring weights and interview scores with 3+ trained raters (correlation, kappa) before any weight is justified as predictive [1], [2] | Model cards |
| 4 | Add skill hierarchy (PostgreSQL implies SQL) and make inferred requirements recruiter-confirmable | DEF-035, DEF-036 |
| 5 | Measure live-LLM question provenance on 30 runs; migrate off the deprecated `google-generativeai` SDK | DEF-037 |
| 6 | Define data-retention periods, appoint a data-protection contact, sign off the DPIA and risk register [10]-[12] | Governance |
| 7 | Replace localStorage token with httpOnly cookies; upgrade Firebase and Prisma 4.16 | DEF-013, DEF-022 |
| 8 | Run CI on GitHub, add the DB-backed flow to CI, audit logged-in pages for WCAG | QA plan section 7 |
| 9 | Load test through the whole stack with several workers and a real database | DEF-034 |

## 5. Honest limitations

Synthetic data only; author-built test sets; unvalidated weights; no user study; no live-LLM evaluation; single-instance performance; end-to-end flow run on a 15-check script (14 pass, 1 skipped) rather than a browser-level test.
