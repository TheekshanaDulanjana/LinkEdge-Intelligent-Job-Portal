# SkillSync (LinkEdge) - Full Project Overview for the External Supervisor

## 1. What the project is
SkillSync is a web-based job portal that connects job seekers and companies and uses AI to help with CV analysis, candidate screening, skill-gap advice and interview practice.

**Type of AI:** a hybrid system, not a single trained ML model.
| Layer | Technique | Where | Trained by us? |
|---|---|---|---|
| Deterministic rules | Regex + skill taxonomy matching, weighted scoring, pass/fail eligibility | ATS service | No (no training needed) |
| Classic ML (statistical) | TF-IDF vectors + cosine similarity (scikit-learn) | ATS keyword score | No (fitted per comparison, no training set) |
| Generative AI (LLM) | Google Gemini (flash family) via LangChain / LangGraph agents | AI service, Interview service | No (pre-trained, used through API with prompts) |
We did not train or fine-tune any model. The contribution is the system design, the safety controls around the AI, and the evaluation.

## 2. Architecture
Microservices behind one Next.js frontend, one shared PostgreSQL database.
| Service | Tech | Job |
|---|---|---|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind 4, Firebase (auth helper) | Seeker, company and admin UIs |
| auth-service | Node.js, Express, Prisma 4.16, JWT, bcrypt (12 rounds), zod, rate limiting | Accounts, roles, admin, audit log, owns the DB schema |
| job-service | Node/Express | Job postings |
| application-service | Node/Express | Applications, applicant review, rejection gate, data export |
| notification-service | Node/Express | Notifications, calendar events |
| ats-service | Python FastAPI | CV parsing, scoring, eligibility, rejection validation, audit seal |
| ai-service | Python FastAPI, LangGraph, Gemini | CV analysis agents, job recommendations, candidate ranking |
| interview-service | Python FastAPI, LangGraph, Gemini | Mock interview questions and answer evaluation |
Database: PostgreSQL 16 (users, job seekers, companies, job postings, applications, CV text, ATS scores, notifications, audit log, decision audit). Redis 7 for caching/rate limiting support.
Data flow: Browser -> Node services (JWT checked against auth-service) -> ATS / AI services over HTTP with an internal service key -> results saved to PostgreSQL.

## 3. ATS (Applicant Tracking System) full workflow
1. Seeker uploads CV (PDF, DOCX or TXT). File type and path are validated; ATS only reads files from allowed folders.
2. **Text extraction:** pdfplumber for PDF, python-docx for DOCX (AI service uses PyMuPDF). No OCR: scanned image-only CVs are not supported.
3. **Section detection and extraction** (rule-based): skills, experience date ranges (-> years), education level and field, certifications, job title, using regular expressions plus a skill taxonomy with alias normalisation (e.g. "JS" = "JavaScript"). Negations and "learning" lines are not counted as skills.
4. **Job requirements** are extracted the same way from the job posting (required vs preferred skills, years, degree).
5. **Eligibility check (policy eligibility-1.0):** pass/fail against the job's own stated requirements. This is the screening decision aid.
6. **Weighted score (ranking aid only):** Technical skills 40%, Experience 25%, Education 15%, Certifications 10%, TF-IDF keyword similarity 10%. Fully deterministic: same input gives same score.
7. **Company view:** applicants sorted with score, eligibility flag and the evidence (matched / missing skills).
8. **Rejection (human decision):** the system never rejects on its own. A recruiter picks a reason; the ATS validates it against the evidence (only three merit reasons allowed: insufficient experience, missing required technical skills, qualification mismatch). If the candidate actually meets the requirement the reject is refused (HTTP 422). The rejection message is a fixed template, not free LLM text.
9. **Audit:** each decision is sealed with a sha256 hash (JSONL file + DecisionAudit table) and can be verified later.
10. **Candidate rights:** request human review, export own data.

## 4. AI agents (LangGraph + Gemini)
| Agent | Service | Does |
|---|---|---|
| Parsing agent | ai-service | Structured data from the CV |
| Gap analysis agent | ai-service | Missing skills vs target role, learning links built from known patterns (model URLs never trusted) |
| Recommendation agent | ai-service | Matching jobs from the real job table (model only picks id, score, reasons) |
| Ranking agent | ai-service | Ranks applicants for a job |
| Question generator and Evaluator | interview-service | Role-specific mock interview questions, rubric-based answer scoring, fallback question bank if the model fails |
Workflow: parsing -> (router: stop if nothing extracted) -> gap analysis -> recommendation, as a LangGraph state machine.

## 5. Models and data
- **LLM:** Gemini flash family through the Gemini API (default gemini-2.0-flash, configurable). Pre-trained by Google; we only write prompts and validate outputs.
- **No training dataset.** Reference data used instead:
  - ESCO v1.2.1 (European Commission) and O*NET 31.0 (US Dept. of Labor) as published skill standards behind the taxonomy.
  - Certification reference list and alias decisions (data folder in ATS service).
  - Synthetic labelled CVs generated by us for testing (200 for parsing, 300 for the ATS-vs-keyword experiment, 500 per group for the fairness check).
- No real candidate CVs were used for evaluation.

## 6. Security and responsible AI
- JWT auth, bcrypt, role checks, zod input validation, rate limiting, internal service key between services, secure file path allow-list.
- **Prompt-injection defence:** CV and job text is wrapped as untrusted data before it reaches the LLM; injection patterns are scanned; tested (interview injection test).
- **No solely-automated rejection** (aligned with GDPR Art. 22, Sri Lanka PDPA, EU AI Act human oversight). AI notice, human review request, data export.
- Counterfactual fairness check (names), reasons restricted to merit criteria, tamper-evident audit trail.
- CI: secret scan (gitleaks), pip-audit, bandit, npm audit, tests with Gemini mocked.
- Known gaps: token stored in localStorage (DEF-013), some dependency advisories, deprecated google-generativeai package, Prisma 4.16 is old.

## 7. Deployment
- Docker: each service has a Dockerfile (Node, Python, ATS, frontend); docker-compose runs PostgreSQL, Redis and services locally.
- "Live" setup: docker-compose.live.yml with a Caddy reverse proxy and a public tunnel (10 containers running).
- GitHub Actions CI on push (tests, build, security scans).

## 8. Proof of accuracy (all on synthetic data, stated honestly)
| Evidence | Result |
|---|---|
| CV parsing, 200 synthetic CVs | Skill F1 0.93 (recall 1.00, precision 0.87, 0.99 excluding implied skills); certification F1 0.96; education level 100%; job title 100%; experience MAE 0.52 y, 88% within 1 year |
| ATS vs naive keyword matching, 300 synthetic CVs | Naive: precision 0.55, accuracy 0.59, 124 false positives. SkillSync: precision 1.0, recall 1.0, 0 errors |
| Fairness, 6 name groups x 500 | Max score difference 0.00 for identical CVs; all impact ratios 0.98-1.00 (four-fifths rule passed) |
| Performance, 25 concurrent clients | p95 244 ms, 0% errors, about 100 req/s (target p95 <= 500 ms) |
| Tests | 59 automated checks, 58 pass, 1 skipped; 233-case manual QA workbook; defect log DEF-001 to DEF-042 (see DEFECT_LOG.md for fixed vs open; 3 critical ones fixed) |
| End-to-end (real DB + HTTP) | 14 of 15 checks pass; found a rejection-gate bypass that unit tests missed (fixed) |
**Limits:** synthetic data is cleaner than real CVs, so these are upper bounds. The 100% on the experiment reflects a controlled test, not real-world accuracy. Real labelled CVs, a usability study and weight validation are future work.

## 9. One-paragraph answer to "is it AI or ML?"
It is an AI-assisted decision-support system, mainly rule-based and statistical (deterministic ATS with TF-IDF similarity) combined with a pre-trained generative LLM (Gemini) used through agents for analysis, recommendations and interview practice. We did not train a custom ML model; the research value is the evidence-gated, human-in-the-loop design and its evaluation.

## 10. Database connection
Node services use Prisma ORM to PostgreSQL 16; Python services use psycopg2 / SQLAlchemy on the same database. auth-service owns the schema (13 models). Agents read real jobs from the DB so recommendations are not invented.