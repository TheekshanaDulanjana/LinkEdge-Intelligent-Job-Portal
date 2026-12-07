# SkillSync / LinkEdge - QA Test Plan, Traceability Matrix and Results

Version 1.0 - 2026-12-05 - Author: O.P.T. Dulanjana (D/BIT/23/0026)
Structure follows ISO/IEC/IEEE 29119-3 (test plan, test cases, test results) at a project-appropriate level.

## 1. Scope and objectives

In scope: the five back-end services (auth, job, application, notification: Node/Express; ATS, AI, interview: FastAPI) and the Next.js front end, with emphasis on the AI-assisted hiring decisions (screening, rejection, interview scoring), privacy controls, security and accessibility.
Out of scope: third-party services themselves (Firebase, Gemini), load beyond a single instance, mobile apps.

Quality objectives: (1) no applicant is rejected without human action and a data-supported reason; (2) every decision is auditable and tamper-evident; (3) AI input cannot be used to manipulate outcomes; (4) scoring endpoints meet p95 <= 500 ms with < 1% errors; (5) public pages meet WCAG 2.2 AA (automated checks).

## 2. Test levels and approach

| Level | What | Tool | Where |
|---|---|---|---|
| Unit | decision rules, reason validation, hashing, taxonomy, rubric, injection isolation | unittest / pytest-style functions | `backend/*/tests` |
| API integration | real HTTP calls into the ATS app: service auth, scoring, eligibility, reason gate, injection | FastAPI TestClient | `backend/ats-service/tests/test_api_flow.py` |
| Experiment | ATS vs naive keyword baseline on labelled synthetic CVs | Python | `qa/experiments/ats_vs_keyword.py` |
| Benchmark | CV parsing precision/recall/F1, counterfactual bias check | Python | `backend/ats-service/scripts` |
| Performance | latency percentiles and error rate under concurrency | Python threads + requests | `qa/perf/load_test.py` |
| Security | static analysis, dependency audit, prompt-injection tests, secrets scan, CI gate | bandit, npm audit, pip-audit, pytest, GitHub Actions | `.github/workflows/ci.yml` |
| Accessibility | WCAG 2.2 AA automated audit of public pages | axe-core + Playwright | `frontend/scripts/a11y-audit.cjs` |
| Structured data | JobPosting JSON-LD validity | script | `frontend/scripts/check-jobposting.cjs` |
| System / regression (manual + earlier automation) | 233 functional test cases | see `SkillSync_QA_Test_Report.xlsx` | project root |
| Service re-verification, 7 Dec 2026 (API/service, isolated QA stack) | 233 cases (209 automated, 24 manual/UI not run) | 196 pass / 5 fail / 8 blocked; see `Reference Documents/QA/SkillSync_Full_QA_Report.docx` and `.xlsx` | `qa/full_qa/`, `qa/results/full_qa_run.json` |
| Usability | task-based test with 5-10 users + SUS | human | see section 7 |

Entry criteria: build compiles, services start. Exit criteria: all critical/high requirements have at least one passing test; no open Critical defects; known limitations documented.

## 3. Test environment

Windows 11, Python 3.11 venvs per FastAPI service, Node 20, PostgreSQL 18 (Docker), Chromium (Playwright). Isolated QA stack: `qa/e2e/stack.ps1` (separate database `jobportal_qa`, ports 13001/13003/18003) so tests never touch development data. LLM calls are stubbed or run with a dummy key; no external network is required for the automated suites.

## 4. Requirements and traceability matrix (RTM)

Status legend: PASS = executed, result recorded; PENDING = test exists/planned, not yet executed in this run (reason given); MANUAL = needs a human.

| ID | Requirement | Test case(s) | Evidence | Status |
|---|---|---|---|---|
| R-01 | ATS endpoints accept only back-end services (service key) | `test_ats_routes_require_service_key` | `qa/results/ats_api_flow.json` | PASS |
| R-02 | Strong CV scores clearly higher than weak CV for the same job | `test_strong_cv_outranks_weak_cv` | same | PASS |
| R-03 | Eligibility is judged against the job's own stated requirements (skills, years, degree) | `test_eligibility_reflects_job_requirements`; experiment (300 CVs) | same + `experiment_ats_vs_keyword.md` | PASS |
| R-04 | A rejection reason is accepted only if the data supports it | `test_supported_reason_is_accepted_with_audit_hash`, `test_unsupported_reason_is_blocked`, 14 unit tests in `test_truthful_decisions.py` | `ats_test_truthful_decisions.json` | PASS |
| R-05 | Non-merit reasons (salary, culture fit, budget) are refused | `test_non_merit_reasons_are_refused_for_anyone` | `ats_api_flow.json` | PASS |
| R-06 | Every decision record is sealed (sha256) and verifiable | unit tests (seal/verify/tamper) | `ats_test_truthful_decisions.json` | PASS |
| R-07 | No applicant is auto-rejected; low score only flags for human review | `flow_test.py` + `screening.service.ts` | `flow_test.py`: no applicant rejected after apply | PASS (flag check SKIPPED: needs AI service, DEF-040) |
| R-08 | Recruiter reject action blocked with 422 when reason unsupported; 503 if ATS down | `flow_test.py`: 422 for unsupported reason, status route 400, 200 + audit hash for supported reason | `qa/results/e2e_flow.json` | PASS (found and fixed DEF-041) |
| R-09 | Applicant can request human review and export own data | `flow_test.py`: request review, export own data only, cross-user review refused (404) | `qa/results/e2e_flow.json` | PASS |
| R-10 | AI-use notice must be accepted before applying | `ApplicationModal.tsx`, `aiNoticeAccepted` validation; server check added 7 Dec 2026 | `full_qa` APP-002 (API) | PASS (API); modal UI still manual |
| R-11 | Candidate protected attributes do not influence scores (name counterfactual, selection-rate impact ratio) | `scripts/bias_check.py` | `data/bias_check_report.md` | PASS (synthetic) |
| R-12 | CV parsing accuracy above floor on labelled synthetic CVs | `test_parsing_accuracy_floor`; `parsing_benchmark.py` | `ats_test_parsing_benchmark.json`, `data/parsing_benchmark_report.md` | PASS (synthetic) |
| R-13 | Skills reference published standards (ESCO v1.2.1, O*NET 31.0) | 6 taxonomy tests | unittest run: 6/6 OK | PASS |
| R-14 | Prompt-injection text in CV/answers cannot change outcome; untrusted text isolated | `test_prompt_injection_in_cv_does_not_raise_score`; 6 injection tests | `ats_api_flow.json`, `interview_test_injection.json` | PASS |
| R-15 | Interview questions carry provenance; unverifiable sources are marked | 5 reference tests (mocked model) | unittest 10/10 OK | PASS (mechanism); live-model coverage NOT measured |
| R-16 | Interview scoring uses an explicit rubric | 5 rubric tests | unittest 10/10 OK | PASS |
| R-17 | Scoring endpoint latency p95 <= 500 ms, errors < 1% up to 25 concurrent clients | `qa/perf/load_test.py` | `perf_ats.md` | PASS |
| R-18 | Static security scan, dependency audit, secrets scan run in CI | `.github/workflows/ci.yml` | `docs/security/SECURITY_ASSESSMENT.md` | PASS locally; CI not yet run on GitHub |
| R-19 | Public pages meet WCAG 2.2 AA (automated) | `a11y-audit.cjs` | `docs/accessibility/WCAG_AUDIT.md` | PASS for audited public pages; login-protected pages not audited |
| R-20 | Job pages expose valid schema.org JobPosting JSON-LD | `check-jobposting.cjs` | script output | PASS |
| R-21 | Core user journeys (register, login, profile, apply, post job, admin) work end to end | 233 cases in `SkillSync_QA_Test_Report.xlsx` | that workbook | Earlier run; re-run before viva |
| R-22 | Usability: task success and SUS >= 68 | task script + SUS | `docs/evaluation/USABILITY_KIT.md` (to be prepared) | MANUAL |

## 5. Results summary (executed 2026-12-05)

| Suite | Tests | Passed | Failed |
|---|---|---|---|
| ATS API flow (HTTP) | 7 | 7 | 0 |
| ATS truthful decisions (unit) | 14 | 14 | 0 |
| ATS parsing benchmark gate | 1 | 1 | 0 |
| ATS standard taxonomy | 6 | 6 | 0 |
| Interview references + rubric | 10 | 10 | 0 |
| Interview injection isolation | 6 | 6 | 0 |
| DB-backed E2E flow (`qa/e2e/flow_test.py`) | 15 | 14 (1 skipped) | 0 |
| **Total automated** | **59** | **58** | **0** |

Performance (ATS `analyze-candidate`, 12 s per level, single uvicorn process): p95 11 ms at 1 client, 48 ms at 5, 109 ms at 10, 244 ms at 25; throughput about 100 requests/s; 0% errors; SLO met at all levels. Occasional single outliers of about 2 s (first request on each new connection burst) are visible in the max column and are tracked as DEF-034.

Experiment (300 synthetic CVs, 50% qualified): naive keyword baseline precision 0.55, recall 1.00, 124 false accepts; SkillSync ATS precision 1.00, recall 1.00, 0 errors. See `qa/results/experiment_ats_vs_keyword.md`.

## 6. Defects

See `docs/qa/DEFECT_LOG.md` (IDs, severity, status, fix reference).

## 7. Not yet executed / limitations (honest list)

1. The E2E flow ran against the isolated stack (`qa/e2e/stack.ps1`, `seed.js`, `flow_test.py`; database `jobportal_qa`) without the AI service, so the "weak CV flagged NOT_ELIGIBLE" check is skipped (DEF-040). UI-level (browser) flows are not automated.
2. Usability test with real users (5-10 participants, SUS) is human work and not done.
3. All accuracy and fairness figures use synthetic data created by the author; they show behaviour on controlled variations, not accuracy on real CVs.
4. Scoring weights (0.40/0.25/0.15/0.10/0.10) are not validated by human raters; they only rank candidates and do not decide eligibility.
5. Live-LLM behaviour (question quality, provenance coverage, resistance to adaptive injection) is not measured; tests use stubbed models.
6. CI workflow has not yet run on GitHub.
