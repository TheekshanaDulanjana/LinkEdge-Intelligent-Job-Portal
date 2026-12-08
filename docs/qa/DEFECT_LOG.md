# Defect Log

Continues the numbering of `SkillSync_QA_Test_Report.xlsx` (DEF-001 to DEF-022). Severity: Critical = wrong or unlawful outcome for an applicant or data exposure; High = major function or integrity at risk; Medium = degraded behaviour with workaround; Low = cosmetic/process.
Status: Fixed (verified by a test), Mitigated, Open, Environment (not a product defect).

## A. Defects found and fixed in this phase (2026-11 to 2026-12)

| ID | Title | Sev | How found | Root cause | Fix | Verification |
|---|---|---|---|---|---|---|
| DEF-023 | Applications were auto-rejected when the score fell below a threshold | Critical | Code review against GDPR Art.22 / PDPA s.18 / EU AI Act Art.14 | `screening.service.ts` set status REJECTED automatically | Screening now only flags (`needsHumanReview`, `screeningOutcome`); a human must act | Code path removed; E2E: no auto-reject (R-07) |
| DEF-024 | Rejection message could state a reason the CV data did not support | Critical | Review of rejection pipeline | LLM wrote free text from a recruiter-chosen reason | Deterministic templates; reason validated against the ATS breakdown; unsupported reasons return `rejection_blocked` | 14 unit tests + 3 API tests (R-04, R-05) |
| DEF-025 | Recruiter could reach REJECTED through the generic status endpoint, bypassing the evidence gate | High | Review of `application.controller.ts` | Status update accepted any status | REJECTED refused on that route (400); rejection only via gated endpoint (422 if unsupported, 503 if ATS down) | Code path; E2E: gate 422/200 (R-08), see DEF-041 |
| DEF-026 | No rule prevented non-merit rejection reasons (salary, cultural fit, budget) | High | Policy review | Reason handling not restricted to job-related merit grounds | `REJECTION_REASONS` limited to three merit reasons; rule list refuses non-merit text | `test_non_merit_reasons_are_refused_for_anyone` |
| DEF-027 | No audit trail for hiring decisions | High | Governance review | Decisions only stored as a status | sha256-sealed audit records (JSONL in ATS + `DecisionAudit` table) with verify endpoint | unit tests (seal/tamper), `/decision-audit/verify` |
| DEF-028 | CV and interview-answer text was concatenated into LLM prompts without isolation (prompt injection) | High | OWASP LLM01 review | No untrusted-input handling | `untrusted.py`: delimiting, tag neutralisation, rule text, injection detection flag; applied to interview, ranking and parsing agents | 6 injection tests; scorer ignores injected text (R-14) |
| DEF-029 | Applicants had no AI-use notice, review request or data export | Medium | Privacy review (DPIA) | Feature missing | Notice acceptance gate, `request-review`, `data-export`, migration `20261205090000_privacy_audit` | E2E: review/export pass (R-09); notice gate UI check pending (R-10) |
| DEF-030 | Public pages failed WCAG 2.2 AA colour contrast (axe) | Medium | `a11y-audit.cjs` | Text/background colour pairs below 4.5:1 | Colours darkened in login, register, jobs, feedback, hero, header | Re-audit (see WCAG_AUDIT.md); closes DEF-018 for public pages |
| DEF-031 | Parsing benchmark reported misleading failures | Low | First benchmark run | Gold labels wrong (job order, certification naming); script called a non-existent function | Benchmark corrected, not the extractor; disclosed in report | `test_parsing_accuracy_floor` |
| DEF-032 | Bidirectional-control characters written literally in source (bandit B613) | Low | bandit | Editor wrote Unicode escape sequences as literal control characters | Regex built from code points; `String.fromCharCode` in TS | bandit clean |
| DEF-033 | `npm audit fix --omit=dev` removed dev dependencies in frontend and auth-service (typescript, tailwind, nodemon) | Medium (process) | Frontend dev server stopped | Wrong audit-fix flags | Lockfiles restored with `git checkout`, `npm install`, targeted `npm update websocket-driver` | Dev server restarted; lesson: never use `--omit=dev` fixes |
| DEF-039 | README sections 10 and 13 still described automatic rejection below a threshold and LLM-written rejection text | Medium (documentation) | Reading README while preparing the viva | Documentation not updated after DEF-023/-024 fixes | README sections 10 and 13 and two feature-table rows rewritten to match the code | Manual comparison with code |
| DEF-041 | Rejection evidence gate was bypassed when the applicant had no CV stored on the profile: any reason (including "Not a cultural fit") was accepted and the strong candidate was rejected | Critical | DB-backed E2E flow run (`qa/e2e/flow_test.py`), 2026-12-05 | Gate condition was `has_resume && !reason_supported`; ATS looked up the profile CV by candidate id, not the CV submitted with the application | ATS endpoint accepts the application's CV text and checks that exact CV; controller now refuses (422 `NO_READABLE_CV`) when there is nothing to verify against | E2E: strong candidate 422 `REASON_NOT_SUPPORTED`, non-merit 422, weak candidate 200 with audit hash |
| DEF-042 | ATS could not read CVs uploaded with applications outside Docker (403 "outside the upload folder"), so no CV text snapshot was stored | Medium | Same E2E run (empty `cvTextSnapshot`) | `application-service/uploads` missing from the ATS allowed folders | Folder added to the default allow-list (`src/security/paths.py`) | E2E apply -> text extracted -> reasons verified |

## B. Open defects and limitations found in this phase

| ID | Title | Sev | Detail | Planned action |
|---|---|---|---|---|
| DEF-034 | Latency outliers about 2 s under load | Low | Max latency ~2 s appears in every load level while p99 is 12-130 ms (p99 2.2 s at 25 clients); likely first request on a new connection burst or process warm-up. Not investigated. | Profile with uvicorn workers > 1; add warm-up |
| DEF-035 | Skill hierarchy not inferred | Medium | PostgreSQL/MySQL do not satisfy a required "SQL"; GitHub does not satisfy "Git". Strict matching can wrongly mark a capable candidate NOT_ELIGIBLE (false negative); human review mitigates. | Add an `implies` relation (ESCO broader/narrower) and validate on labelled data |
| DEF-036 | Job extractor adds skills inferred from the description as required | Medium | A description mentioning "REST APIs" produced extra required skills (REST API, Data Warehousing), making eligibility stricter than the explicit requirement line. Found when the experiment's first run gave 0 eligible candidates. | Separate "required" (explicit) from "inferred"; show inferred to the recruiter for confirmation |
| DEF-037 | Interview question provenance coverage is model-dependent | Medium | With a stubbed model 4 of 7 questions were marked UNVERIFIED; the mechanism works but coverage with the live model is not measured | Measure on 30 live runs; tighten prompt and retrieval |
| DEF-038 | PostgreSQL/Docker engine unavailable on the test machine (HTTP 500 from Docker API) | Environment | Blocked the DB-backed flow run until Docker Desktop was restarted (resolved 2026-12-05) | None needed |
| DEF-040 | Screening depends on the AI service: with it down, no eligibility flag is recorded at all (application stays PENDING, `screeningOutcome` null) although eligibility is computed by the ATS alone | Medium | E2E run (AI service not in QA stack) | `scoreApplicationsDetailed` needs both AI and ATS scores | Compute and store eligibility from the ATS result even when the AI score is unavailable | Open; E2E check "weak CV flagged" is SKIPPED until fixed or the AI service is added to the QA stack |

## C. Earlier defects (workbook / README section 19-20): current status

Statuses below are the author's reading of the code after this phase; each must be re-verified in the demo before being presented as closed.

| ID | Summary | Current status |
|---|---|---|
| DEF-004 | Migrations missing JobSeeker columns | Re-check against `prisma migrate` on a clean DB (a new migration was added); verify |
| DEF-007 | Unrelated CV passes score threshold | Mitigated: the decision uses eligibility, not the threshold; weak CV is NOT_ELIGIBLE (R-03) |
| DEF-013 | Auth token kept in localStorage | Open (XSS exposure); recommend httpOnly cookies |
| DEF-018 | Contrast failures | Fixed for public pages (DEF-030); protected pages not audited |
| DEF-022 | npm audit advisories (Firebase chain) | Open: frontend 4 high, auth-service 7 moderate; needs Firebase major upgrade |
| Others | DEF-001..021 not listed above | See workbook; not re-tested in this phase |

## D. Defect metrics (this phase)

14 defects fixed (3 Critical, 4 High, 5 Medium, 2 Low); 5 open (4 Medium, 1 Low) plus 1 environment issue resolved. The two most serious (DEF-041 gate bypass, DEF-042) were found only by the database-backed end-to-end run, not by unit tests: the unit tests passed while the integrated flow was wrong. No defect was found by end users because user testing has not been done yet.

## E. December 2026 round (full QA suite, 9 December)

Found by the 209-case API suite, the Jest unit tests and the Playwright/axe frontend tests, and fixed in the same round.

| ID | Title | Sev | Fix | Verification |
|---|---|---|---|---|
| QD-01 | Logout did not invalidate tokens (LOG-012) | High | Token-id (jti) deny-list; `POST /auth/logout`; refresh tokens rotate once | API LOG-012 pass; 8 unit tests |
| QD-02 | Changing the password did not end old sessions (PWD-006) | High | `passwordChangedAt` compared with token `iat`; `POST /auth/change-password` | API PWD-006 pass; unit tests |
| QD-03 | Refresh token was not verified separately (AUTH-001) | Medium | `/refresh-token` accepts the refresh token and rotates it | API AUTH-001 pass |
| QD-04 | Wrong-length service key crashed the request (`timingSafeEqual`) | Medium | Lengths compared first; wrong key returns 403 | UT-SHR-005 |
| QD-05 | Colour contrast failures on Landing, Jobs, For Job Seekers, For Companies (axe `color-contrast`) | Medium | Header, labels and secondary text darkened; light-top pages use the dark-on-white header | Playwright/axe pass on all 9 public pages |
| QD-06 | Horizontal scroll on phones (375 px) on Login and Register (slide-in animation) | Low | `overflow-x-clip` on the page container | Playwright pass |
| QD-07 | CVs stored on the local disk and readable by file name | High (production) | Private R2 bucket, signed links; ATS parses file bytes; local files only in development | Unit tests UT-STO-001..005; manual R2 check pending real keys |
| QD-08 | E-mail depended on an SMTP account | Medium | Brevo transactional API; production refuses to start without a key | UT-NOT-006..010 |
| QD-09 | Missing profile photo showed initials or a broken image | Low | `UserAvatar` default user icon | tsc; visual check |

Still open after this round: DEF-035 / ATS-116 (skill hierarchy), DEF-013 / SEC-005 (token in `localStorage`; the front end does not call `/auth/logout` yet), ESLint (68 React-hooks and `any` findings).
