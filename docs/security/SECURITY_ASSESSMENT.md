# Security assessment (SkillSync / LinkEdge)

Assessed: 2026-12-05. Scope: backend services, frontend dependencies, LLM prompt handling.
Method: automated tooling + code review of the paths named below. This is **not** a penetration test.

## 1. Automated results (re-run with the commands shown)

| Check | Tool / command | Result 2026-12-05 |
|---|---|---|
| Python dependency CVEs | `pip-audit -r backend/<svc>/requirements.txt` (ats, ai, interview) | 0 vulnerable packages in all three |
| Node dependency CVEs | `npm audit --omit=dev` | job, application, notification: 0. auth-service: 0 high, 7 moderate. frontend: 4 high |
| Python static analysis | `bandit -r backend/*/src -ll` | no medium/high findings |
| Secrets in git | `git ls-files` filtered for `.env`, `secrets`, keys | none tracked; `.env` and `deploy/secrets*.env` are git-ignored |
| Prompt-injection tests | `interview-service/tests/test_injection.py` | 6 tests pass |
| CI | `.github/workflows/ci.yml` | runs tests, tsc, pip-audit, bandit, npm audit, gitleaks on every push/PR (not yet run on GitHub) |

`npm audit fix` (non-breaking) was applied to auth-service and frontend (removed a high `websocket-driver` advisory).

### Accepted / open risks
- **Firebase SDK advisories** (auth-service moderate x7, frontend high x4, all transitive via `firebase` / `firebase-admin` / `@grpc/grpc-js` / `@firebase/firestore`). The fix is a major upgrade. Mitigation to verify: the code uses Firebase Auth only, not Firestore, so the vulnerable Firestore path may not be reachable. **Not verified.** Action: upgrade in a separate, tested change.
- **`google-generativeai` is end-of-life** (the library prints "All support ... has ended"). Action: migrate to `google-genai`.
- Prisma 4.16 is old (current is newer major). Action: schedule an upgrade.

## 2. OWASP Top 10 for LLM Applications (2025) - mapping

| ID | Risk | Control in this project | Status |
|---|---|---|---|
| LLM01 | Prompt injection | CV and interview answers are wrapped in `<untrusted_*>` tags with an explicit "data, not instructions" rule; injection patterns and hidden Unicode are detected and **flagged** (not silently edited); decisions never rely on an LLM number (see LLM06/LLM09); tests in `test_injection.py` | Implemented; pattern list is not exhaustive |
| LLM02 | Sensitive information disclosure | Prompts instruct not to quote private details; candidate data limited to job-relevant fields | Partial |
| LLM05 | Improper output handling | LLM output is parsed as JSON, scores clamped to 0-100 and derived from a 1-5 BARS rating; no model text is executed | Implemented |
| LLM06 | Excessive agency | LLMs have no tools and cannot change application status | Implemented |
| LLM09 | Misinformation / over-reliance | Eligibility is deterministic; rejection reasons must be supported by candidate data; no solely-automated rejection; human review can be requested | Implemented |
| LLM10 | Unbounded consumption | Input length caps on CV/job text, rate limiters on apply and heavy actions | Partial (LLM spend budget not capped) |
| LLM03, 04, 07, 08 | Supply chain, data poisoning, prompt leakage, vector weaknesses | Not assessed | Open |

## 3. Web / API controls observed in code (OWASP ASVS themes)

Verified by reading the application-service code: `helmet` headers, CORS allow-list, `express-rate-limit` on apply and heavy actions, file upload limited by extension allow-list + magic-byte check + random file names + size cap, request validation with `zod`, authenticated + role-checked routes, company ownership check before acting on an application.
Not assessed: session/token lifetime, password policy, CSRF, logging/monitoring, TLS config, backup/restore. A full ASVS Level 2 review is future work.

## 4. How to reproduce

```
cd backend/ats-service && venv\Scripts\python -m pip_audit -r requirements.txt
bandit -r backend/ats-service/src backend/ai-service/src backend/interview-service/src -ll
cd backend/<node-service> && npm audit --omit=dev
cd backend/interview-service && python -m pytest tests/test_injection.py
```
