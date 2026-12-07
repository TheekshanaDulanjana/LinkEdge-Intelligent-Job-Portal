# Viva Demo Script and Pass/Fail Checklist (10 minutes)

Do one full dry run the day before and record Pass/Fail in the last column. A demo item is only claimed as working if it passed in the dry run.

## 0. Before you start (5 minutes, not in the 10)

- Restart Docker Desktop; confirm PostgreSQL is up. Start services as in README section 6 (ports 3001, 3002, 3003, 3004, 8001-8003, front end 3000).
- Prepare two accounts and data: company with an active job needing Python, SQL, Docker, Git, 3+ years, bachelor's degree; seeker A uses `qa/fixtures/cv_strong.pdf`, seeker B uses `qa/fixtures/cv_weak.pdf`.
- Open in tabs: the app, `docs/qa/QA_TEST_PLAN.md`, `qa/results/experiment_ats_vs_keyword.md`, `qa/results/perf_ats.md`.
- Have a terminal ready: `venv\Scripts\python.exe ..\..\qa\run_tests.py tests\test_api_flow.py` (7 tests, about 1 s).

## 1. Timeline

| Min | Segment | What to do and say | Evidence to show |
|---|---|---|---|
| 0:00-1:00 | Problem and objectives | Slow, opaque, risky CV screening; rejected applicants get no true reason. Three promises: rank, don't reject; every reason true; every decision auditable | Objectives table in `OUTCOMES_AND_CONCLUSIONS.md` |
| 1:00-2:00 | Architecture | 4 Node services, 3 FastAPI services, Next.js; ATS is deterministic, LLM only for interview and ranking text | README section 3 diagram |
| 2:00-3:30 | Seeker flow | Seeker A: profile with CV, job list with ATS score, apply (AI notice must be ticked) | App |
| 3:30-5:30 | Recruiter flow and the gate | Applicants page shows ranked list and the human-review flag (nothing auto-rejected). Try rejecting seeker A for "Missing required technical skills" -> blocked (422, reason not supported). Reject seeker B for the same reason -> accepted; show the message and the audit hash | App; then `GET /api/v1/ats/decision-audit/verify?audit_hash=` showing `intact: true` |
| 5:30-6:30 | Seeker rights | Seeker B requests human review; export own data | App / data-export JSON |
| 6:30-7:30 | Mock interview | Questions with source tags (O*NET/ESCO or UNVERIFIED), rubric-based scoring | App; `MODEL_CARD_INTERVIEW.md` |
| 7:30-9:00 | Testing evidence | Run the 7 API tests live; show results table (58/59 automated (1 skipped)), p95 244 ms at 25 clients, ATS vs keywords (precision 1.00 vs 0.55) | Terminal, `qa/results/` |
| 9:00-10:00 | Limits and conclusions | Synthetic data, unvalidated weights, no user study yet, live-LLM not evaluated; next steps | `OUTCOMES_AND_CONCLUSIONS.md` section 4 |

## 2. Feature checklist (fill Pass/Fail in the dry run)

| # | Feature / check | Expected | Pass/Fail | Notes |
|---|---|---|---|---|
| 1 | Register and verify company and seeker accounts | Both log in | | |
| 2 | Company posts job with required skills/years/degree | Job visible on `/jobs` | | |
| 3 | Seeker uploads CV | Parsed profile shown | | |
| 4 | Job card shows ATS score for seeker | Strong CV clearly higher than weak | | |
| 5 | Apply requires AI-use notice | Cannot submit unticked | | |
| 6 | Application is not auto-rejected | Status stays PENDING; flag shown for weak CV | | |
| 7 | Reject with unsupported reason | Blocked with explanation, no message sent | | |
| 8 | Reject with supported reason | Accepted; deterministic message; audit hash | | |
| 9 | Non-merit reason (salary, culture fit) | Not offered / refused | | |
| 10 | Audit verify endpoint | `found: true, intact: true` | | |
| 11 | Seeker requests human review | Request recorded; recruiter sees it | | |
| 12 | Seeker data export | JSON with own data only | | |
| 13 | Mock interview runs and scores | Scores + provenance tags | | |
| 14 | Prompt-injection text in CV | Score not raised; flag recorded | | |
| 15 | Job page JSON-LD | Valid JobPosting (script `check-jobposting.cjs`) | | |
| 16 | Admin console loads | Dashboard visible | | |
| 17 | 7 API tests | 7/7 pass | | |
| 18 | Load test report | Shown from `qa/results/perf_ats.md` | | |

## 3. If something fails live

- Services down: show the recorded results in `qa/results/` and the API tests (they need no database).
- ATS down: expected behaviour is 503 and no rejection - say so; it is a safety feature.
- Never claim a number that is not in a file you can open.
