# SkillSync (LinkEdge): Agentic Career Readiness Platform

SkillSync (branded **LinkEdge** in the code and the interface) is a two-sided recruitment web platform. It helps job seekers see how well their CV matches a job, close their skill gaps and practise interviews. It helps companies post jobs, screen and rank applicants and run the hiring process in one place.

The project is the final-year BSc (Hons) in Information Technology thesis of OPT Dulanjana (D/BIT/23/0026), General Sir John Kotelawala Defence University (KDU).

> **Design rule of the project:** every number that affects a person (ATS score, AI match score, screening score, ranking) is calculated by **code**, so it is repeatable and can be explained. The language model (Gemini) is used only where text must be written: skill-gap advice, course and job suggestions, rejection paragraphs and the mock interview.

---

## Table of contents

1. [What the platform does](#1-what-the-platform-does)
2. [Technology stack](#2-technology-stack)
3. [Architecture](#3-architecture)
4. [Repository structure](#4-repository-structure)
5. [Services and ports](#5-services-and-ports)
6. [Getting started](#6-getting-started)
7. [Environment variables](#7-environment-variables)
8. [Database](#8-database)
9. [How the scoring works](#9-how-the-scoring-works)
10. [Automatic screening](#10-automatic-screening)
11. [Smart Apply (skill-gap agent)](#11-smart-apply-skill-gap-agent)
12. [Mock interview](#12-mock-interview)
13. [Rejection messages](#13-rejection-messages)
14. [CV health check](#14-cv-health-check)
15. [Frontend pages](#15-frontend-pages)
16. [API reference](#16-api-reference)
17. [Security](#17-security)
18. [Image and file storage](#18-image-and-file-storage)
    - [Email (Brevo)](#18a-email-brevo)
    - [Starting with real data](#18b-starting-with-real-data)
19. [Testing and quality](#19-testing-and-quality)
20. [Known issues](#20-known-issues)
21. [Troubleshooting](#21-troubleshooting)
22. [Roadmap](#22-roadmap)
23. [Contributing notes](#23-contributing-notes)
24. [Credits and licence](#24-credits-and-licence)
25. [Admin back-office](#admin-back-office)
26. [Changelog](#changelog)
27. [Live demo with Docker and Cloudflare](#27-live-demo-with-docker-and-cloudflare)

---

## 1. What the platform does

### For job seekers

| Feature | Description |
|---|---|
| Registration and login | Email and password with email verification, Google sign-in, password reset |
| Profile and CV manager | Profile fields, photo, skills, links; upload a PDF or Word CV; see the skills, experience, education and certificates that were found in it |
| ATS score on every job | Each job card shows a score, a label, the matched skills and the missing skills for the logged-in seeker |
| Apply | Apply with the profile CV or a new file and an optional cover letter |
| Application tracking | Status of every application; the reason and explanation for a rejection; the interview date, time and venue |
| Smart Apply | Agent workflow that returns a match score, a gap summary, course suggestions and matching jobs |
| Mock interview | A seven-question spoken practice interview that opens only when the seeker is in the interview stage of a real application |
| Notifications | In-app notifications and emails |
| Logout confirmation | A dialog asks before the session is cleared |
| Account deletion | The seeker can delete the account |

### For companies

| Feature | Description |
|---|---|
| Registration and public profile | Company profile with logo, cover image and details; a public page for seekers |
| Job posting | Post, pause, close and delete jobs, with an **Auto-screening** switch and a minimum match slider |
| Dashboard | Counts, recent activity |
| Applicants page | List of applicants with ATS score, **AI match** score and a flag for applications that need human review |
| Smart Rank | Sort applicants by AI match score |
| Candidate panel | Overview tab with AI match (why it fits, watch-outs), ATS score and the CV quality check; CV download |
| Pipeline actions | Shortlist, schedule an interview, reject with an evidence-checked reason |
| Calendar | Calendar of interviews and own events; reschedule |
| Analytics | KPI cards, trend, funnel, job performance, status distribution and written insights |
| Notifications | In-app and email |

---

## 2. Technology stack

| Layer | Technology |
|---|---|
| Web front end | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS, shadcn/ui and Radix UI, Zustand, TanStack Query, React Hook Form and Zod, Recharts, Framer Motion, dnd-kit, Firebase (Google sign-in) |
| Node services | Node.js, Express, TypeScript, Prisma ORM, Zod, Helmet, express-rate-limit, JSON Web Tokens, bcryptjs, Multer, AWS SDK v3 (Cloudflare R2), firebase-admin |
| Python services | Python 3.11 or newer, FastAPI, Uvicorn, Pydantic, scikit-learn (TF-IDF), pdfplumber, python-docx, psycopg2, LangGraph, LangChain, Google Gemini (`gemini-2.5-flash`, fallback `gemini-3.5-flash-lite`) |
| Database | PostgreSQL 16 (one shared database) |
| Cache | Redis 7 (present in the Docker file, optional) |
| Storage and mail | Cloudflare R2 (images in a public bucket, CVs in a private bucket), Brevo (SMTP relay or transactional API) |
| Containers and live demo | Docker and Docker Compose, Caddy reverse proxy, Cloudflare quick tunnel (see section 27) |
| Testing | Playwright, axe-core, pytest-style API tests, TypeScript compiler, ESLint, `npm audit` |

---

## 3. Architecture

The system has one web client, seven back-end services and one PostgreSQL database.

```mermaid
flowchart LR
    U[Browser: Next.js app<br/>port 3000] -->|REST + JWT| AUTH[Auth service<br/>3001]
    U --> JOB[Job service<br/>3002]
    U --> APP[Application service<br/>3003]
    U --> ATS[ATS service<br/>8003]
    U --> INT[Interview service<br/>8002]

    JOB -->|batch score| ATS
    APP -->|analyze candidate| ATS
    APP -->|rejection paragraph| AI[AI service<br/>8001]
    APP -->|emails| NOTIF[Notification service<br/>3004]
    APP -->|contact details| AUTH
    AUTH -->|parse CV| ATS
    INT -->|context| DB[(PostgreSQL 16)]
    AI --> GEM[[Gemini API]]
    INT --> GEM

    AUTH --> DB
    JOB --> DB
    APP --> DB
    ATS --> DB
    NOTIF --> BREVO[[Brevo email API]]
    AUTH --> FB[[Firebase Auth]]
```

### Main flow: apply, score and screen

```mermaid
sequenceDiagram
    participant S as Seeker
    participant W as Web app
    participant A as Application service
    participant T as ATS service
    participant AI as AI service
    participant N as Notification service
    S->>W: Apply with CV
    W->>A: POST /applications (CV file)
    A->>A: Save application and CV text snapshot
    A-->>W: 201 Created (status PENDING)
    A->>T: analyze-candidate (CV text, job)
    T-->>A: ATS score, AI match, screening score
    alt auto-screening on and score below minimum
        A->>AI: generate-rejection-message
        AI-->>A: short paragraph (or fallback)
        A->>A: status REJECTED, autoRejected = true
        A->>N: send rejection email
    else passes or cannot be scored
        A->>A: keep PENDING for manual review
    end
```

### Application status flow

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> REVIEWING: company opens the application
    PENDING --> REJECTED: auto-screening
    REVIEWING --> SHORTLISTED
    SHORTLISTED --> INTERVIEW: interview scheduled
    PENDING --> REJECTED: company rejects
    REVIEWING --> REJECTED
    SHORTLISTED --> REJECTED
    INTERVIEW --> REJECTED
    REJECTED --> SHORTLISTED: company override
    REJECTED --> INTERVIEW: company override
```

> The status values are `PENDING`, `REVIEWING`, `SHORTLISTED`, `INTERVIEW` and `REJECTED` (`ApplicationStatus` in `backend/auth-service/prisma/schema.prisma`). The diagram shows the usual paths.

---

## 4. Repository structure

```text
LinkEdge/
├── README.md
├── docker-compose.yml            # PostgreSQL, Redis, ATS service
├── deploy/                       # Docker live demo (Caddy, Cloudflare tunnel scripts)
├── docs/                         # accessibility, governance, evaluation, QA and security documents
├── qa/                           # isolated QA stack, API test cases and seed data
├── testing/                      # test runner (run_all.bat), results and Excel/HTML reports
├── backend/
│   ├── shared/                   # code shared by the Node services
│   │   ├── config/envValidator.ts
│   │   ├── logger/logger.ts
│   │   ├── middleware/           # errorHandler, securityHeaders, serviceAuth
│   │   └── security/rateLimiter.ts
│   ├── auth-service/             # Express + Prisma, port 3001 (owns the migrations)
│   │   ├── prisma/               # schema.prisma and migrations/
│   │   └── src/                  # app.ts, routes/, services/, storage, admin/ (back-office), lib/internalAuth.ts
│   ├── job-service/              # Express + Prisma, port 3002 (src/lib/internalAuth.ts)
│   ├── application-service/      # Express + Prisma, port 3003 (src/lib/internalAuth.ts)
│   ├── notification-service/     # Express + Brevo API, port 3004
│   ├── ai-service/               # FastAPI, port 8001
│   │   └── src/{agents,models,routers,security,tools}   # security/auth.py = token / service-key guard
│   ├── interview-service/        # FastAPI, port 8002
│   │   └── src/{agents,database,models,routers,security,services_context.py}
│   ├── ats-service/              # FastAPI, port 8003
│   │   └── src/{database,extractors,matching,models,normalizers,parsers,routers,security,taxonomy}
│   └── uploads/                  # development only (local storage driver)
└── frontend/                     # Next.js app, port 3000
    ├── src/app/                  # pages (App Router)
    ├── src/components/
    └── public/
```

---

## 5. Services and ports

| Service | Port | Language | Responsibility |
|---|---|---|---|
| Frontend | 3000 | Next.js | User interface |
| Auth service | 3001 | Node / Express | Accounts, tokens, profiles, CV upload, images, candidate profile data |
| Job service | 3002 | Node / Express | Jobs, public job board with ATS scores, screening settings |
| Application service | 3003 | Node / Express | Applications, screening, ranking, pipeline, calendar, analytics, in-app notifications |
| Notification service | 3004 | Node / Express | Emails (verification, reset, application received, shortlisted, interview, rejection) |
| AI service | 8001 | Python / FastAPI | Smart Apply workflow, language-model ranking, rejection paragraph |
| Interview service | 8002 | Python / FastAPI | Mock interview: questions, evaluation, history |
| ATS service | 8003 | Python / FastAPI | CV parsing, skill taxonomy, ATS score, AI match score, screening score |
| PostgreSQL | 5432 | | Shared database |
| Redis | 6379 | | Optional cache |

---

## 6. Getting started

### 6.1 Requirements

- Node.js 20 or newer and npm
- Python 3.11 or newer
- PostgreSQL 16 (or Docker)
- A Google Gemini API key (for Smart Apply, the mock interview and rejection paragraphs)
- A Firebase project (only for Google sign-in)
- A Brevo account and API key (only to really send emails; in development, emails are printed to the console)
- A Cloudflare R2 account (only for production file storage; development uses the local `uploads` folders)

### 6.2 Get the code

```bash
git clone <your-repository-url> LinkEdge
cd LinkEdge
```

### 6.3 Start the database

With Docker:

```bash
docker compose up -d postgres redis
```

Default database values in `docker-compose.yml` are for local development only. Change them with `DB_USER`, `DB_PASSWORD` and `DB_NAME` before you use the file anywhere else.

### 6.4 Create the environment files

Create a `.env` file in each service folder and `frontend/.env.local` for the front end. The variable names are listed in [section 7](#7-environment-variables). **Never commit these files.**

### 6.5 Apply the database migrations

The migrations live in the **auth service** (the other Node services share the same database).

```bash
cd backend/auth-service
npm install
npx prisma migrate deploy
npx prisma generate

cd ../job-service && npm install && npx prisma generate
cd ../application-service && npm install && npx prisma generate
cd ../notification-service && npm install
```

> **Do not** run `prisma migrate reset` or `prisma db push --force-reset` on a database that holds data. They delete everything.

### 6.6 Install and start the Python services

Use one virtual environment per service (or one shared one).

```bash
# ATS service
cd backend/ats-service
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8003 --reload

# AI service (new terminal)
cd backend/ai-service
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8001 --reload

# Interview service (new terminal)
cd backend/interview-service
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8002 --reload
```

The interview service creates its own tables (interview sessions and questions) when it starts.

The ATS service can also run in Docker: `docker compose up -d ats-service`.

### 6.7 Start the Node services

Open one terminal for each service:

```bash
cd backend/auth-service && npm run dev            # 3001
cd backend/job-service && npm run dev             # 3002
cd backend/application-service && npm run dev     # 3003
cd backend/notification-service && npm run dev    # 3004
```

For production use `npm run build` and then `npm start`.

### 6.8 Start the front end

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000
```

### 6.9 Check that everything is running

| Check | URL |
|---|---|
| Web app | http://localhost:3000 |
| Auth service health | http://localhost:3001/health |
| Application service health | http://localhost:3003/health |
| Notification service health | http://localhost:3004/health |
| ATS service health and docs | http://localhost:8003/health , http://localhost:8003/docs |
| AI service health and docs | http://localhost:8001/health , http://localhost:8001/docs |
| Interview service health and docs | http://localhost:8002/health , http://localhost:8002/docs |

### 6.10 Quick tour

1. Register a **company** account, verify the email and post a job.
2. Register a **job seeker** account, upload a CV on the profile page and open the job list to see the ATS score on the cards.
3. Apply for the job. As the company, open the applicants page and look at the AI match and ATS scores.
4. Shortlist the applicant and schedule an interview. As the seeker, open the application and start the mock interview.

---

## 7. Environment variables

Only the **names** are given here. Put real values in your own `.env` files and keep them out of Git.

### Auth service

| Variable | Purpose |
|---|---|
| `PORT` | Port of the service (3001) |
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET`, `JWT_REFRESH_SECRET` | Secrets for the access and refresh tokens |
| `BCRYPT_ROUNDS` | Password hashing cost (12 in the project) |
| `FRONTEND_URL` | Web app address (links in emails, CORS) |
| `ALLOWED_ORIGINS` | Allowed browser origins |
| `INTERNAL_SERVICE_KEY` | Key for calls between services |
| `ATS_SERVICE_URL`, `AI_SERVICE_URL`, `NOTIFICATION_SERVICE_URL` | Addresses of other services |
| `ADMIN_BOOTSTRAP_EMAIL`, `ADMIN_BOOTSTRAP_PASSWORD` | Optional: owner account of the admin back-office (see [Admin back-office](#admin-back-office)) |
| `SUPPORT_EMAIL` | Address that users can reply to when the admin team hides or deletes their account or job (falls back to `EMAIL_FROM`) |
| `FIREBASE_PROJECT_ID`, `FIREBASE_CLIENT_EMAIL`, `FIREBASE_PRIVATE_KEY` | Firebase Admin credentials for Google sign-in |
| `STORAGE_DRIVER` | `local` (default, development) or `r2` (production). `s3` also works for any S3-compatible bucket |
| `PUBLIC_BASE_URL` | Public address used to build full image URLs (local driver) |
| `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | Cloudflare R2 credentials (driver `r2`) |
| `R2_BUCKET_PUBLIC`, `R2_PUBLIC_URL` | Public bucket for profile photos, logos and covers, and the address it is served from |
| `R2_BUCKET_PRIVATE` | Private bucket for CVs (public access must stay off) |
| `S3_*` | Same settings for the generic `s3` driver (`S3_ENDPOINT`, `S3_REGION`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_PUBLIC_URL`) |
| `TRUST_PROXY` | Set to `1` when the service runs behind a proxy |

### Job service

`PORT` (3002), `DATABASE_URL`, `ATS_SERVICE_URL`, `AUTH_SERVICE_URL`, `INTERNAL_SERVICE_KEY`, `ALLOWED_ORIGINS`, `TRUST_PROXY`, `JWT_SECRET`

### Application service

`PORT` (3003), `DATABASE_URL`, `JWT_SECRET`, `ATS_SERVICE_URL`, `AI_SERVICE_URL`, `AUTH_SERVICE_URL`, `JOB_SERVICE_URL`, `NOTIFICATION_SERVICE_URL`, `INTERNAL_SERVICE_KEY`, `ALLOWED_ORIGINS`, `TRUST_PROXY`, and for CV storage `STORAGE_DRIVER`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_PRIVATE`

### Notification service

| Variable | Purpose |
|---|---|
| `PORT` | 3004 |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS` | Brevo SMTP relay (`smtp-relay.brevo.com`, 587). `SMTP_PASS` is the SMTP key (`xsmtpsib-...`) |
| `BREVO_API_KEY` | Alternative to SMTP: Brevo API key, which starts with `xkeysib-` (it is a different key from the SMTP key; an SMTP key here gives HTTP 401). If both are set, the API is used |
| `EMAIL_FROM` | Sender, for example `LinkEdge <no-reply@your-domain>`. The sender must be verified in Brevo |
| `FRONTEND_URL` | Links in emails |
| `INTERNAL_SERVICE_KEY` | Only calls that send this key are accepted |

### ATS, AI and interview services (Python)

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `GEMINI_API_KEY` | Google Gemini key (AI and interview services) |
| `GEMINI_MODEL` | `gemini-2.0-flash` |
| `ALLOWED_ORIGINS` | Allowed browser origins |
| `INTERNAL_SERVICE_KEY` | **Required in all three Python services**, same value as in the Node services. ATS: every route; AI: rejection and ranking routes |
| `AUTH_SERVICE_URL` | AI and interview services use it to verify user tokens (default `http://localhost:3001`) |
| `ATS_ALLOWED_DIRS` | ATS service only, optional: comma-separated folders the parsers may read (default: the auth-service `uploads` folder) |
| `JOB_SERVICE_URL` | Used by the AI service to find matching jobs |
| `MAX_CV_SIZE_MB` | CV size limit in the ATS service |
| `NODE_ENV` | Environment name |

### Frontend (`frontend/.env.local`)

| Variable | Purpose |
|---|---|
| `NEXT_PUBLIC_AUTH_SERVICE_URL` | Auth service address |
| `NEXT_PUBLIC_JOB_SERVICE_URL` | Job service address |
| `NEXT_PUBLIC_APPLICATION_SERVICE_URL` | Application service address |
| `NEXT_PUBLIC_ATS_SERVICE_URL` | ATS service address |
| `NEXT_PUBLIC_AI_SERVICE_URL` | AI service address (Smart Apply), default `http://localhost:8001/api/v1` |
| `NEXT_PUBLIC_INTERVIEW_SERVICE_URL` | Interview service address, default `http://localhost:8002/api/v1` |
| `NEXT_PUBLIC_ASSET_BASE_URL` | Base address for uploaded images |
| `NEXT_PUBLIC_FIREBASE_API_KEY`, `..._AUTH_DOMAIN`, `..._PROJECT_ID`, `..._STORAGE_BUCKET`, `..._MESSAGING_SENDER_ID`, `..._APP_ID` | Firebase web configuration |

> Variables that start with `NEXT_PUBLIC_` are visible in the browser. Never put secrets in them.

---

## 8. Database

One PostgreSQL database is shared by the services. The Prisma schema is repeated in the auth, job and application services, and the **auth service owns the migrations**.

### Main tables

| Table (model) | Purpose |
|---|---|
| `User` | Login account, role (seeker or company), provider (email or Google), verification and reset tokens |
| `JobSeeker` | Seeker profile: name, headline, summary, skills, work status, interests, links, photo |
| `Company` | Company profile: name, description, industry, size, website, logo, cover |
| `JobPosting` | Job: title, description, requirements, responsibilities, skills, type, location, status, `autoScreen`, `minMatchScore` |
| `Application` | Application: status, CV text snapshot, scores, `autoRejected`, `companyOverride`, `screenedAt`, rejection reason and message, interview details |
| `CandidateResume` | Parsed CV: skills, experience years, education, certificates, parse confidence, `parse_error` |
| `ATSScore` | Stored ATS scores and breakdown |
| `CalendarEvent` | Interviews and company events |
| `Notification` | In-app notifications |
| Interview tables | Mock interview sessions and questions (created by the interview service when it starts) |

### Migrations

```bash
cd backend/auth-service
npx prisma migrate deploy        # apply committed migrations
npx prisma generate              # regenerate the client
```

In the other Node services run only `npx prisma generate`. The latest migration, `auto_screening`, adds `autoScreen`, `minMatchScore`, `autoRejected`, `companyOverride` and `screenedAt`.

---

## 9. How the scoring works

### 9.1 ATS score

The ATS service parses the CV with rules (no language model) and compares it with the job:

```text
S = 0.40 T + 0.25 E + 0.15 D + 0.10 C + 0.10 K
```

| Symbol | Meaning | Weight |
|---|---|---|
| T | Technical skills: CV skills against the required and preferred skills of the job | 40% |
| E | Experience: years of experience against the requirement | 25% |
| D | Education: degree level against the requirement | 15% |
| C | Certificates | 10% |
| K | Keyword score: TF-IDF cosine similarity of the CV and the job text, multiplied by 250 and capped at 100 | 10% |

Labels: **80 and above** Excellent match, **60 to 79.9** Good match, **40 to 59.9** Fair match, **below 40** Low match.

Skills are found with a taxonomy that has aliases (for example JS and JavaScript) and n-grams of one to four words.

### 9.2 AI match score

Despite its name, the AI match score is **rule-based**, not a language model:

```text
M = 0.40 S' + 0.25 R + 0.20 X + 0.15 P
```

| Signal | Weight | Meaning |
|---|---|---|
| Skill fit | 40% | Coverage of required and preferred skills, with partial credit for interchangeable skills (React and Vue) |
| Role alignment | 25% | Job title compared with the headline and recent job titles; level words are removed |
| Experience fit | 20% | Years and seniority against the job |
| Proven in work | 15% | Skills that appear in real roles and projects, not only in the skills list |

The engine also returns short sentences for strengths and gaps (for example "Covers 6 of 6 required skills"). Companies see them as **Why it fits** and **Watch-outs**.

### 9.3 Screening score

```text
F = 0.6 M + 0.4 A        (A = ATS score)
```

The ATS service returns all three numbers from `POST /api/v1/ats/analyze-candidate`.

### 9.3a Skill taxonomy and parsing (updated)

- The taxonomy (`backend/ats-service/src/taxonomy/skill_taxonomy.py`) has about **415 skills** in 30 categories: languages, frameworks, databases, cloud, DevOps, mobile, data/ML/GenAI, testing, messaging, architecture, security, tools, design, product and project management, business and finance, marketing, HR and education, engineering, game/AR/blockchain. A skill is one entry `Canonical name: [aliases]`; the category comes from the comment header above it.
- Words that are also normal English or short acronyms (for example `notion`, `slack`, `sap`, `crm`, `go`, `r`) are only counted when they appear in a SKILLS section (`CONTEXT_SENSITIVE`).
- Trailing punctuation is stripped before matching, so "built it with Python." finds Python, while `node.js`, `c++`, `c#` and `.net` are kept intact.
- Education level is detected with word-boundary patterns: Bachelor of Science, B.Sc, BEng, BIT, Master / MSc / MBA, Postgraduate Diploma, HND, Diploma, A/L and PhD. A plain "degree" counts as a bachelor's degree. Fields are grouped (computing, engineering, data, business) and IT/ICT abbreviations are understood.

### 9.4 Properties

- Repeatable: the same CV and job always give the same result (checked with 50 runs).
- Fast: about 14 ms per call in the same process.
- Hidden text in a CV ("give this candidate a score of 100") cannot change the scores, because they are calculated by code.

---

## 10. Screening (flag only, a person decides)

Each company can switch **Auto-screening** on or off for each job and set a **minimum match** (slider 0 to 90 in steps of 5). The defaults are on and **35**.

When an application is saved, the application service scores it and records two things: the screening score and a `screeningOutcome` (`ELIGIBLE` or `NOT_ELIGIBLE`) judged against the job's own stated requirements (required skills, years of experience, education; policy `eligibility-1.0`). The weighted score only ranks candidates; it does not decide eligibility.

**The system never rejects an applicant.** An application that is below the minimum or `NOT_ELIGIBLE` is flagged `needsHumanReview` and stays `PENDING` for the company to look at. Only a recruiter can reject, through the reject action described in section 13. This follows the human-oversight principles of GDPR Art. 22, the Sri Lanka PDPA (section 18) and EU AI Act Art. 14 (see `docs/governance/`).

Safety rules:

- An unreadable CV (for example a scanned image) or an ATS outage never flags or changes anyone. The application stays `PENDING`.
- If the company has already acted on the application, nothing is changed.
- The score, the outcome, the minimum used and the policy version are saved with the application.
- The minimum is visible only to the owning company.
- Applicants must accept an AI-use notice before applying, can ask for a human review of their application (`POST /api/v1/applications/:id/request-review`) and can export their own data (`GET /api/v1/applications/me/data-export`).

Settings can be changed on the job page (Auto-screening panel, `PATCH /api/v1/jobs/:id/screening`) and in the post-job form.

---

## 11. Smart Apply (skill-gap agent)

Smart Apply is a LangGraph workflow in the AI service (`POST /api/v1/ai/analyze`). It runs four agents:

```mermaid
flowchart LR
    CV[CV and job] --> P[Parsing agent]
    P --> G[Gap analysis agent]
    G --> R[Recommendation agent]
    R --> OUT[Match score, gaps,<br/>4 courses, matching jobs]
```

| Agent | Output |
|---|---|
| Parsing | Structured CV data |
| Gap analysis | Matching and missing skills and a short gap summary |
| Recommendation | Four course suggestions (links open search or catalogue pages, so they never lead to an invented page) and matching jobs from the job service |

The seeker opens it from `/seeker/smart-apply`.

---

## 12. Mock interview

The interview service (`/api/v1/interview`) creates a spoken practice interview for a real application.

- **When it opens:** only when the application is in the interview stage and the practice window is open (checked with the server clock).
- **Level:** years of experience under 2 is junior, 2 to under 5 is mid, 5 or more is senior. If the CV has no data, the job level is used.
- **Context sent to the model:** job description, requirements, responsibilities, skills, the CV, the seeker's interest area and work style, and the previous questions.
- **Seven questions:** 2 technical, 2 scenario, 2 behavioural and 1 motivation.
- **Variety:** a question too similar to an earlier one (similarity above 0.62) is replaced. A built-in question bank is used if the model is not available.
- **Evaluation:** each answer gets a score and a model answer. The total is the mean of the question scores. An unanswered question gets at most 10. A session cannot be submitted twice.
- **Browser support:** it uses the Web Speech API. The page warns when the browser does not support speech recognition.
- **Results:** shown on the results page; past sessions are listed per seeker.

---

## 13. Rejection messages

A rejection happens only when a recruiter chooses one of three reasons: *Insufficient experience*, *Missing required technical skills* or *Qualification mismatch*. The status endpoint refuses `REJECTED`; the reject action goes through the ATS evidence gate:

1. The ATS service checks the chosen reason against the candidate's scored breakdown for that job. If the data does not support it, the request fails with `422 REASON_NOT_SUPPORTED` and nothing is sent. If the ATS is down the request fails with `503`; it never rejects without checking.
2. The message the seeker receives is a deterministic template filled from the same breakdown. No language model writes it, so it cannot state something the data does not show.
3. A sha256-sealed decision record (inputs, reason code, evidence, policy version, inputs deliberately excluded such as name and gender) is stored in the ATS audit log and the `DecisionAudit` table. `GET /api/v1/ats/decision-audit/verify?audit_hash=...` confirms a record has not been altered.

---

## 14. CV health check

The ATS service scores the quality of the CV text with 13 checks (weights add up to 100), for example contact details, summary, skills section, dates, length and layout. The result is shown **to the company** in the candidate panel as the "CV quality check". It is not shown to the seeker.

---

## 15. Frontend pages

| Route | Who | Page |
|---|---|---|
| `/` , `/overview` | Everyone | Landing page |
| `/jobs`, `/jobs/[id]` | Everyone | Job board and job details |
| `/companies`, `/company/[companyId]/profile` | Everyone | Companies and public company profile |
| `/login`, `/register`, `/verify-email`, `/forgot-password`, `/reset-password` | Visitors | Account pages |
| `/seeker`, `/seeker/dashboard` | Seeker | Home and applications |
| `/seeker/profile` | Seeker | Profile, photo and CV manager |
| `/seeker/smart-apply` | Seeker | Smart Apply |
| `/seeker/interview/[applicationId]` | Seeker | Mock interview |
| `/company/dashboard` | Company | Dashboard |
| `/company/jobs`, `/company/jobs/[id]` | Company | Job list and job page with the auto-screening panel |
| `/company/jobs/[id]/applicants` | Company | Applicants, AI match, Smart Rank |
| `/company/post-job` | Company | New job form |
| `/company/candidates` | Company | Candidate pipeline and candidate panel |
| `/company/calendar` | Company | Calendar |
| `/company/analytics` | Company | Analytics |
| `/company/profile` | Company | Company profile settings |
| `/settings/delete-account` | Logged in | Account deletion |
| `/privacy-policy`, `/terms-of-use` | Everyone | Legal pages |
| `/admin/login`, `/admin/forgot-password`, `/admin/reset-password` | Admin | Admin sign-in and password recovery |
| `/admin`, `/admin/users`, `/admin/users/[id]`, `/admin/jobs`, `/admin/content`, `/admin/analytics`, `/admin/admins`, `/admin/audit`, `/admin/account` | Admin | Back-office (see [Admin back-office](#admin-back-office)) |

---

## 16. API reference

All services use JSON over REST and a version prefix `/api/v1`. Protected routes need `Authorization: Bearer <access token>`. Routes marked **Service key** accept only calls from other services that send the internal service key header.

### Auth service (3001), prefix `/api/v1/auth`

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/register/seeker` | Public | Register a seeker |
| POST | `/register/company` | Public | Register a company |
| POST | `/verify-email` | Public | Verify email with the code |
| POST | `/resend-verification` | Public | Send a new code |
| POST | `/login` | Public | Log in |
| POST | `/google` | Public | Google sign-in |
| POST | `/forgot-password` | Public | Request a reset email |
| POST | `/reset-password` | Public | Set a new password |
| GET | `/me` | Logged in | Current user |
| POST | `/refresh-token` | Logged in | Renew the 15-minute access token while the user is active |
| DELETE | `/account` | Logged in | Delete the account |
| PATCH | `/seeker/profile` | Seeker | Update profile and photo |
| PATCH | `/company/profile` | Company | Update profile, logo and cover |
| GET | `/company/:companyId/public` | Public | Public company profile |
| GET | `/seeker/:seekerId/public` | Logged in | Public seeker profile |
| POST | `/resume/upload` | Seeker | Upload and parse a CV |
| GET | `/resume/me` | Seeker | Parsed CV data |
| GET | `/resume/me/file` | Seeker | Download own CV |
| DELETE | `/resume/me` | Seeker | Delete own CV |
| POST | `/candidate/skills-distribution` | Company | Skills of a group of candidates |
| GET | `/candidate/:seekerId/profile` | Company | Candidate profile |
| GET | `/candidate/:seekerId/resume/file` | Company | Download a candidate CV |
| GET | `/candidate/:seekerId/contact` | Service key | Contact details |

### Job service (3002), prefix `/api/v1/jobs`

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/portal-stats` | Public | Landing page counts |
| GET | `/` | Public | Job board (with ATS score for a logged-in seeker) |
| GET | `/:id` | Public | Job details |
| GET | `/company/summary` | Company | KPI cards |
| GET | `/company/all` | Company | All jobs of the company |
| GET | `/company/my-jobs` | Company | Job list |
| POST | `/` | Company | Create a job (with screening settings) |
| PATCH | `/:id/status` | Company | Open, pause or close |
| PATCH | `/:id/screening` | Company | Auto-screening switch and minimum match |
| DELETE | `/:id` | Company | Delete a job |

### Application service (3003)

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/api/v1/applications` | Seeker | Apply (multipart with CV); runs auto-screening |
| GET | `/api/v1/applications/my-applications` | Seeker | Own applications |
| GET | `/api/v1/applications/rejection-reasons` | Company | Reasons list |
| GET | `/api/v1/applications/job/:jobId` | Company | Applications of a job |
| PATCH | `/api/v1/applications/:id/status` | Company | Change status |
| GET | `/api/v1/applications/:id/download-cv` | Company | Download CV |
| GET | `/api/v1/applications/jobs/:jobId/applicants` | Company | Applicants with scores |
| POST | `/api/v1/applications/jobs/:jobId/smart-rank` | Company | Rank by AI match |
| PATCH | `/api/v1/applications/:id/shortlist` | Company | Shortlist |
| PATCH | `/api/v1/applications/:id/schedule-interview` | Company | Schedule an interview |
| PATCH | `/api/v1/applications/:id/reject` | Company | Reject with reason and message |
| GET | `/api/v1/applications/company/candidates` | Company | Candidates |
| GET | `/api/v1/applications/company/candidates/summary` | Company | Counts by stage |
| GET | `/api/v1/applications/company/candidates/:id/analysis` | Company | AI match, ATS and CV quality |
| PATCH | `/api/v1/applications/company/candidates/:id/stage` | Company | Move stage |
| GET | `/api/v1/applications/company/dashboard-stats` | Company | Dashboard figures |
| GET | `/api/v1/applications/company/recent-activity` | Company | Recent activity |
| GET | `/api/v1/applications/company/analytics/{kpis, applications-trend, funnel, job-performance, status-distribution, insights}` | Company | Analytics data |
| GET, POST | `/api/v1/applications/company/calendar/events` | Company | List and create events |
| PATCH, DELETE | `/api/v1/applications/company/calendar/events/:id` | Company | Update and delete events |
| PATCH | `/api/v1/applications/company/calendar/interview/:applicationId/reschedule` | Company | Reschedule |
| GET | `/api/v1/notifications` | Logged in | List |
| GET | `/api/v1/notifications/unread-count` | Logged in | Unread count |
| PATCH | `/api/v1/notifications/mark-all-read` | Logged in | Mark all read |
| PATCH | `/api/v1/notifications/:id/read` | Logged in | Mark one read |

### Notification service (3004)

`POST /send/{verification, password-reset, application-received, shortlisted, interview-invite, rejection}` (Service key)

### ATS service (8003), prefix `/api/v1/ats`

All ATS routes are **Service key** only (internal). The front end never calls them; the Node services send the key automatically. `file_path` values must be inside the upload folders.

| Method | Path | Purpose |
|---|---|---|
| POST | `/parse-resume` | Parse a CV into a structured profile |
| GET | `/resume/{candidate_id}/skills` | Skills of a stored CV |
| POST | `/reparse-all` | Parse all stored CVs again |
| POST | `/analyze-job` | Extract requirements from a job |
| POST | `/score` | ATS score of one CV for one job |
| POST | `/batch-score` | Scores for a list of jobs |
| POST | `/scores-batch` | Scores for a list of applicants |
| POST | `/rank-applicants` | Rank applicants of a job |
| POST | `/analyze-candidate` | ATS score, AI match and screening score |
| POST | `/rejection-explanation` | Template explanation for a rejection |
| POST | `/extract-text` | Read text from a CV file |

### AI service (8001), prefix `/api/v1/ai`

`/analyze` needs a user token. `/rank-candidates` and `/generate-rejection-message` are **Service key** only.

| Method | Path | Purpose |
|---|---|---|
| POST | `/analyze` | Smart Apply workflow |
| POST | `/rank-candidates` | Candidate ranking by language model |
| POST | `/generate-rejection-message` | Rejection paragraph |

### Interview service (8002), prefix `/api/v1/interview`

Every route needs a user token (`Authorization: Bearer ...`). The seeker id always comes from the token; a seeker can only read or submit their own applications and sessions (other ids return 404/403).

| Method | Path | Purpose |
|---|---|---|
| GET | `/can-practice/{application_id}` | Is practice allowed |
| POST | `/start` | Start a session with seven questions |
| POST | `/submit` | Submit answers and get the evaluation |
| GET | `/session/{session_id}` | Results of a session |
| GET | `/my-sessions/{seeker_id}` | Past sessions |

Each Python service also serves interactive documentation at `/docs` (Swagger UI).

---

## 17. Security

| Area | What the project does |
|---|---|
| Passwords | Hashed with bcrypt (12 rounds); strong password rules; maximum length respects the 72-byte bcrypt limit |
| Tokens | JWT access tokens (15 minutes); forged, expired and `alg=none` tokens are refused |
| Sessions | The token is renewed every few minutes while the user is active, and a signed-in user (seeker or company) is logged out automatically after **10 minutes of inactivity** (see below) |
| Roles | Role checks (seeker, company) on every protected route; a company cannot act on another company's jobs |
| Input | Zod validation on all Node routes; Pydantic models in Python; script and SQL-like text is handled safely |
| Limits | Rate limits (100 requests per 15 minutes in general, 10 per 15 minutes on login routes); JSON body limit of 10 KB |
| Headers | Helmet on the Node services; CORS allows only configured origins. The front end sends `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Strict-Transport-Security`, `Referrer-Policy`, `Permissions-Policy` and a CSP with `frame-ancestors`, `object-src`, `base-uri` and `form-action` rules |
| Dependencies | `npm audit` and `pip-audit` were run in November 2026; Node services have no critical or high advisories left in production dependencies, and the Python services report none (see the changelog for the few that remain) |
| Files | Type filters and size limits on uploads; CV files are not public; path traversal on `/uploads` is blocked |
| Images | Checked by file signature (JPEG, PNG, WebP), 5 MB, random file names |
| Service calls | Internal routes need the service key header. The ATS service accepts only the service key; the AI and interview services verify user tokens with the auth service (cached for 30 s) or accept the service key. Comparison is timing-safe |
| File reads | ATS parsers read only files inside the upload folders (symlinks and `..` resolved first) |
| One-time codes | Generated with `crypto.randomInt` |
| Prompt injection | Scores are calculated by code; model prompts mark CV and job text as data |
| Privacy | Candidate threshold values are visible only to the owning company; accounts can be deleted |

See [Known issues](#20-known-issues) for the security gaps that are still open.

---

### Sessions and automatic logout

- The `SessionManager` component (frontend) watches mouse, keyboard, scroll and touch activity. The time of the last activity is kept in `localStorage`, so all open tabs share it.
- After **10 minutes without activity** the session is cleared and the user is sent to `/login?reason=timeout`, where a message explains what happened. This applies to both job seekers and companies.
- The access token lives for 15 minutes. While the user is active, the front end calls `POST /api/v1/auth/refresh-token` when the token is older than 5 minutes, so working for a long time never ends in a sudden logout.
- Pages that must stay open without input, such as the mock interview, set `document.body.dataset.keepSession = 'true'` and are not timed out while they are busy.
- `AuthGuard` waits until the saved session has been read (`isHydrated` in the auth store) before it decides that a user is signed out. Refreshing a protected page keeps the user signed in. All company pages are wrapped in the guard with the `COMPANY` role.
- A 401 response ends the session only when the request carried a token, and the user is sent to the login page only from pages that need a login. Public pages such as the job board stay open.
- The footer is hidden on the login, register, verify-email, forgot-password and reset-password pages.

## 18. Image and file storage

| What | Where it is stored | Who can read it |
|---|---|---|
| Profile photos, company logos, cover images | Public R2 bucket. The database keeps the full URL | Anyone (they are shown on public pages) |
| CVs (profile CV and the CV sent with an application) | **Private** R2 bucket. The database keeps an `r2:<key>` reference | The owner, and the company that received the application (short-lived signed link or streamed through the service) |

- Images are uploaded as soon as they are chosen. The server checks the real file type (magic bytes: JPEG, PNG or WebP) and the size (5 MB), gives the file a random name and never reuses it, so a URL can be cached for a year.
- CVs are checked by content as well (PDF, DOCX, DOC or TXT, up to 10 MB). The ATS service receives the file bytes in the request, so it does not need access to the storage and the services can run on different machines.
- `STORAGE_DRIVER=local` (default) keeps everything in each service's `uploads` folder. Use it only for development; files are lost when a container is replaced.
- `STORAGE_DRIVER=r2` uses Cloudflare R2. The services refuse to start if a required variable is missing. See `.env.example` in the auth and application services.
- When a profile image is missing or cannot be loaded, the interface shows a default user icon (`UserAvatar` component).

### Cloudflare R2 set-up

1. Create two buckets: one public (images) and one private (CVs). For the public one, enable the `r2.dev` URL or attach a custom domain, and set `R2_PUBLIC_URL` to that address.
2. Create an R2 API token with *Object Read & Write* on both buckets.
3. Put the values in the `.env` files of the auth service and the application service (the application service only needs the private bucket).

---

## 18a. Email (Brevo)

All emails (verification codes, password reset, interview invitations, shortlisting, rejection notices, job alerts, admin notices) are sent by the notification service through Brevo, either the SMTP relay or the HTTP API.

1. Create a Brevo account and verify your sender address or domain (Senders & IP).
2. Option A: set `SMTP_HOST=smtp-relay.brevo.com`, `SMTP_PORT=587`, `SMTP_USER`, `SMTP_PASS` (SMTP key) and `EMAIL_FROM`. Option B: set `BREVO_API_KEY` (an `xkeysib-` key) and `EMAIL_FROM`.
3. With neither set (development only) the notification service prints each email to its log instead of sending it.

---

## 18b. Starting with real data

`auth-service` has a reset script that removes every job-seeker and company account together with everything they own (profile, CV files, images, job postings, applications, notifications). Admin accounts are kept.

```bash
cd backend/auth-service
npm run data:reset              # dry run: only shows the numbers
npm run data:reset -- --yes     # deletes
```

Take a database backup first (`pg_dump -F c jobportal > backup.dump`). The script cannot be undone.

---

## 19. Testing and quality

The test suite lives in `testing/` and one command runs everything and rebuilds the reports:

```bat
testing\scripts\run_all.bat              :: everything
testing\scripts\run_all.bat unit         :: unit | api | integration | frontend
```

Reports: `testing/reports/SkillSync_Test_Results.xlsx` and `.html` (a copy is kept in `Reference Documents/QA`). A partial run keeps the last saved results of the other categories. The API and integration tests run on an isolated QA stack and database (`jobportal_qa`) and never touch the development database. See `testing/README.md`.

Latest results (9 December 2026):

| Category | Tool | Total | Passed | Failed | Blocked / skipped |
|---|---|---|---|---|---|
| Unit | Python (ATS, AI, interview) + Jest (auth, job, application, notification) | 140 | 140 | 0 | 0 |
| Backend API | HTTP client against the QA stack | 209 | 199 | 2 | 8 |
| Integration | End-to-end flow with a real database | 15 | 14 | 0 | 1 |
| Frontend | tsc, ESLint, Playwright (Chrome), axe-core WCAG 2.1 A/AA, 375 px layout | 34 | 33 | 1 | 0 |
| Manual and UI cases | Checklist in the workbook | 24 | not run | | |

Open test failures: ATS-116 (skill hierarchy, DEF-035), SEC-005 (token in `localStorage`, DEF-013) and ESLint (68 React-hooks and `any` findings; no runtime impact). Defects and root causes are in `docs/qa/DEFECT_LOG.md`.

Not covered by the automated tests: live Gemini output, Firebase sign-in, real email delivery, real devices, other browsers and a load test of the Node services.

---

## 20. Known issues

These were found by the tests and are **not fixed yet**. DEF-002, DEF-003, DEF-006 and DEF-008 were fixed in the October 2026 audit, DEF-010, DEF-012 and DEF-020 in the November 2026 review, and DEF-018 (colour contrast) and the logout / refresh-token revocation gaps in the December 2026 round (see the [Changelog](#changelog)). Fix the High items before you use the platform with real users.

| ID | Severity | Issue |
|---|---|---|
| DEF-004 | High | Four `JobSeeker` columns (`workStyle`, `websiteUrl`, `githubUrl`, `behanceUrl`) are in the schema but no migration creates them |
| DEF-005 | Medium | Built-in question bank repeats after about two sessions when the AI is not available |
| AUD-01 | Medium | Job service accepts a `seekerId` query parameter, so anyone can see the match score of another seeker for a public job |
| AUD-02 | Low | Interview submit has no lock against double submission; profile images are checked by extension only on the profile route |
| DEF-007 | Medium | An unrelated CV can pass the default minimum of 35 |
| DEF-009 | Medium | Login limiter counts every failed request on all auth routes |
| DEF-013 | Medium | Access token is kept in `localStorage` |
| DEF-022 | Low | `npm audit`: `firebase-admin` (auth service, 7 moderate advisories) needs a major upgrade that changes its API; the front end `firebase` package reports 4 advisories in Firestore/gRPC code that the project does not use |
| DEF-011, 014, 015, 016, 017, 019, 021 | Low | ESLint errors, forgot-password sends an invalid email, a 404 link, identical page titles, stale header avatar, no message when the job list API fails |

Limits of the scoring engine:

- Experience and education are not checked against the field, so a CV from another field can still get a Fair label.
- Skills that are implied but not written (for example HTML and CSS for a senior developer) are not found.
- Image-only CVs cannot be read (there is no OCR step).
- Years of experience are read only from the Experience section (unpaid Volunteering is kept separate). A range with no end date ("2024 -", "Since 2023") counts up to today; a year with no month counts as mid-year. A seeker is warned at upload when a PDF has no text layer.
- The skill taxonomy has about 415 skills. IT is covered best; other fields (finance, marketing, HR, engineering) have a core set that should keep growing.

---

## 21. Troubleshooting

| Problem | What to check |
|---|---|
| `prisma generate` fails or the engine cannot be downloaded | Check the network and proxy; run `npx prisma generate` again in each Node service |
| ATS calls return 401 | Add `INTERNAL_SERVICE_KEY` (same value as the other services) to `backend/ats-service/.env` |
| Interview or Smart Apply returns 401 | The user session expired, or `AUTH_SERVICE_URL` is wrong in the Python service |
| A fresh database gives errors when the profile is read | Known issue DEF-004: add a migration for the four missing `JobSeeker` columns |
| `next build` fails on `useSearchParams` | Known issue DEF-010: wrap the page content in `<Suspense>` |
| The ATS service says a CV is unreadable | The CV is probably a scanned image; ask for a text-based PDF or Word file |
| Smart Apply, the mock interview or rejection paragraphs return fallback text | `GEMINI_API_KEY` is missing or the quota is used up |
| Emails are not sent | Check `BREVO_API_KEY` and `EMAIL_FROM` (verified sender in Brevo) and that the notification service receives the service key. Without a key, emails appear only in the notification service log |
| Browser shows CORS errors | Add the web app address to `ALLOWED_ORIGINS` in each service |
| You are signed out after a while | Automatic logout after 10 minutes of inactivity; sign in again |
| Mock interview microphone does not work | Use a browser with speech recognition (for example Chrome) and allow the microphone |
| Login suddenly blocked | The login rate limit was reached; wait for 15 minutes |
| The site does not load on a phone or tablet | Open `http://<PC-IP>:3000` (same Wi-Fi). Allow ports 3000-3004, 8001 and 8002 in Windows Firewall, start the Python services with `--host 0.0.0.0`, add the PC address to `ALLOWED_ORIGINS` (and `ALLOWED_HOSTS` in the AI service) and to `allowedDevOrigins` (`DEV_ALLOWED_ORIGINS` in `.env.local`) |
| Next.js warns "Blocked cross-origin request to /_next/webpack-hmr" | Add the address you browse from to `allowedDevOrigins` in `frontend/next.config.ts` (or `DEV_ALLOWED_ORIGINS`) and restart `npm run dev` |
| ATS service stops at start with `ModuleNotFoundError: requests` | Fixed: `requests` is imported only when a user token is verified. Update `src/security/auth.py` |
| Admin > Analytics > Services shows a service as Offline, "No response" | That service is not running or is on another port. Start it, or set `JOB_SERVICE_URL`, `APPLICATION_SERVICE_URL`, `NOTIFICATION_SERVICE_URL`, `AI_SERVICE_URL`, `INTERVIEW_SERVICE_URL`, `ATS_SERVICE_URL` in `backend/auth-service/.env` |

---

## 22. Roadmap

- Fix the open defects and run all test cases again.
- Field-aware scoring (lower experience and education scores when the technical score is very low).
- OCR for image-only CVs and a deeper skill taxonomy (for example ESCO / O*NET mapping) for non-IT roles.
- Bias audit with a larger CV set.
- Sinhala and Tamil support for CVs and interviews.
- Richer interview feedback (pace, pauses).
- Run the blocked tests in a full environment: live Gemini, email, real devices, other browsers and a load test, with continuous integration.
- Mobile application.

---

## 23. Contributing notes

- Keep **scores in code**. Do not move scoring, the AI match score or the screening decision into a language model.
- Never commit `.env` files, keys or private keys.
- Do not use destructive database commands (`prisma migrate reset`, `prisma db push --force-reset`, `docker compose down -v`) on data you want to keep.
- Add a migration in the auth service for every schema change, then run `npx prisma generate` in all three Prisma services.
- When you add an endpoint, add it to the table in [section 16](#16-api-reference) and add test cases for it.
- Run `npx tsc --noEmit` and `npm run lint` in the front end before you commit.

---

## 24. Credits and licence

- **Author:** OPT Dulanjana (D/BIT/23/0026), BSc (Hons) in Information Technology, General Sir John Kotelawala Defence University.
- **Supervisors:** Ms. GAD Ganepola and Mr. Lahiru Sandeepa Jayarathna.
- **Thesis title:** Agentic Platform Facilitating Career Readiness through CV-Job Matching and Mock Interview Coaching.

Add your own licence here (for example MIT) before you publish the repository. Until a licence is added, all rights are reserved by the author.

## 25. Admin back-office
<a id="admin-back-office"></a>

A separate admin console lives at `/admin` (sign in at `/admin/login`). There is no public admin sign-up.

**First start**
1. Run `npx prisma migrate deploy` and `npx prisma generate` in `backend/auth-service`, then `npx prisma generate` in `backend/job-service` and `backend/application-service`.
2. Start the auth service. On the first start it creates the owner account `owner@skillsync.local` (or `ADMIN_BOOTSTRAP_EMAIL`) and prints a random one-time password in the console. It is shown once only. Set `ADMIN_BOOTSTRAP_PASSWORD` (12+ chars, upper/lower/digit/symbol) to choose your own.
3. Sign in at `/admin/login`. You must change the password before anything else.
4. Lost the owner password? Run `npm run admin:reset` in `backend/auth-service`.

**What it does**
- Users: view job seeker and company profiles; disable, enable or delete an account. A reason is required and is emailed to the user.
- Job posts: hide, restore or delete any post. A reason is required, emailed to the company and shown as an in-app notification. Hidden jobs show "Hidden by admin" on the company side.
- Site content: edit the home page hero, career paths, "Why Job Seekers/Recruiters Love SkillSync", feedback cards, FAQ and the Overview, For Job Seekers and For Companies pages. Defaults are stored in the database on first start; "Reset to default" restores them. If the auth service is down the site falls back to the built-in defaults.
- Administrators (owner only): create admin accounts with a generated first password and a forced change on first sign-in.
- Audit log: every admin action is recorded.

**Dashboard and analytics**
- The dashboard is a LinkedIn-style overview of the platform with the headline numbers and recent activity.
- `/admin/analytics` has five tabs: Growth, Hiring, Market, Engagement and System. All numbers come from SQL on the live database; the System tab shows service and database health.

**Admin account (`/admin/account`)**
- First sign-in with a generated password forces a password change.
- Changing the sign-in e-mail or the password needs a verification code sent by e-mail. Forgot password / reset password work from `/admin/login`.
- Only the owner can create other administrators.

**Job posts page**
- Filter by company (dropdown, or the filter icon on a row), status and search text. The `GET /admin/jobs/companies` route feeds the dropdown and `GET /admin/jobs` accepts `companyId`.
- The preview window shows the full post (company, salary, type, skills, requirements, status) before you hide or delete it.

**E-mails to users and companies**: when an account or job is hidden, disabled or deleted, the e-mail contains the reason and a "Want to talk this through? Reply to the admin team" block. The e-mail has a `Reply-To` header set from `SUPPORT_EMAIL` (or `EMAIL_FROM`), so the user can discuss the decision by simply replying.

**Security notes**: admin tokens are checked against the database on every request, disabled admins and password changes revoke old tokens, 5 failed sign-ins lock an account for 30 minutes, admin sessions end after 10 minutes of inactivity, and admin routes are rate limited.

---

## 26. Changelog

### December 2026: production readiness

- **Storage:** images go to a public Cloudflare R2 bucket and CVs to a private R2 bucket (`STORAGE_DRIVER=r2`); CVs are never public. The ATS service can parse CVs sent as bytes, so services need no shared disk.
- **Email:** all emails go through the Brevo transactional API (Nodemailer removed). Development logs emails instead of sending them.
- **Security:** real logout and refresh-token rotation (revocation by token id), password change invalidates older tokens, fixed a crash on wrong-length service keys.
- **Interface:** default user icon for missing photos, new Get Started image, colour contrast (WCAG 2.1 AA) and mobile overflow fixes.
- **Quality:** new `testing/` suite (unit, API, integration, frontend) with Excel and HTML reports; Jest tests for all four Node services; Playwright and axe tests for the public pages.
- **Data:** `npm run data:reset` removes all seeker and company data so the system starts clean.
- **Clean-up:** unused default assets, scratch files and logs removed; `.env.example` added for the services that need new settings.

### November 2026: content, design, production services and security review

- **Site content:** new copy for the home page, Overview, For Job Seekers, For Companies, Privacy Policy and Terms of Use, based on what the system really does. Sample testimonials are labelled as samples; claims that could not be proved were removed. The text is stored in the `SiteContent` table and can be edited in Admin > Site content (changes appear within about 30 seconds).
- **Login and register pages:** copy refreshed; the broken `/learn-more` link now points to `/overview`.
- **Production services:** images are stored in Cloudflare R2 (`STORAGE_DRIVER=s3`), e-mail is sent through Brevo SMTP, and the whole stack can run in Docker behind a Cloudflare quick tunnel (section 27).
- **Dependencies:** Next.js 16.2.2 to 16.4.6 (critical advisory), `npm audit fix` on all Node services, nodemailer 10.6.1, Python packages updated (starlette, python-multipart, urllib3, pyasn1, cryptography, LangChain/LangGraph and others); the ATS service moved from FastAPI 0.111 to 0.135. The `shadcn` CLI moved to `devDependencies`.
- **Security headers** added on the front end (`next.config.ts`).
- **AI:** the fallback Gemini model `gemini-2.5-flash-lite` is no longer offered to new users; the default fallback is now `gemini-3.5-flash-lite` (`GEMINI_FALLBACK_MODEL`).
- **Clean-up:** the `venv` folders, uploaded CVs and Python cache files were removed from git tracking (they stay on disk and are ignored); unused code in the job service (an old route file without authentication, plus an unused controller, service and repository) was deleted.
- **Upgrade notes:** run `npm ci` in each Node service and the front end, recreate the Python virtual environments with `pip install -r requirements.txt` (versions changed), and restart all services.

### October 2026: security, accuracy and responsive audit

**Security**
- Interview service: every route now needs a user token; the seeker id comes from the token; sessions and applications are owner-only. Fixes DEF-002 and DEF-003.
- AI service: `/analyze` needs a user token; `/rank-candidates` and `/generate-rejection-message` are service-key only. Fixes DEF-008.
- ATS service: every route is service-key only, `file_path` is limited to the upload folders (path traversal blocked), error messages no longer expose internals. Fixes DEF-006.
- Application, auth and job services automatically send `x-service-key` on calls to the ATS and AI services (`src/lib/internalAuth.ts`; the key is never sent to other hosts).
- One-time codes use `crypto.randomInt`; CORS on the Python services is restricted to GET/POST and the needed headers.
- Front end: Smart Apply and the mock interview now use the stored session token (`authHeader()` in `src/lib/api.ts`) and environment-based service URLs instead of hard-coded `localhost` addresses and the wrong `accessToken` key.

**ATS and AI accuracy**
- Skill taxonomy grew from 206 to about 415 skills (see section 9.3a); ambiguous short words are context-sensitive.
- Skills at the end of a sentence were missed because of the full stop; fixed for both CVs and job texts.
- Education levels such as "Bachelor of Science", "B.Eng", "BIT", "Master of Science" and "Postgraduate Diploma" were read as level 0; fixed, with wider field grouping.

**Admin back-office and site**
- Admin first-login credentials, change of e-mail and password with verification, forgot/reset password, dashboard, five-tab analytics, audit log.
- Job posts: company filter, richer preview window, reply-to block in hide/delete e-mails.
- Landing page: feedback cards in two rows moving in opposite directions.
- Analytics > Services now checks seven services (auth, job, application, notification, AI, interview, ATS). The AI service was checked on the wrong port (8000 instead of 8001); the checks use `127.0.0.1` so they also work when a service listens only on IPv4.
- The bell in the top bar shows only what is new or has grown since it was last opened; opening it marks everything as seen (stored in the browser). The list inside still shows every open item.

**Responsive**
- `/companies` (benefit sections) no longer scrolls sideways on phones and tablets. Public pages were checked at 360, 390, 768, 1024 and 1440 px.
- Testing on a phone or tablet: the front end now finds the back-end services from the address in the browser bar (`src/lib/serviceUrl.ts`), so `http://localhost:3000` and `http://192.168.x.x:3000` both work without changing `.env.local`. An explicit `NEXT_PUBLIC_*_SERVICE_URL` still wins. Uploaded-image links use the same rule unless `NEXT_PUBLIC_ASSET_BASE_URL` or `PUBLIC_BASE_URL` (auth service) is set.
- `next.config.ts` has `allowedDevOrigins` for the PC's Wi-Fi address; more devices go in `DEV_ALLOWED_ORIGINS` (comma separated) in `frontend/.env.local`. The AI service accepts extra host names from `ALLOWED_HOSTS`.
- ATS service: the `requests` library is imported only when a user token is checked, so the service starts in a venv without it.

**Upgrade notes**
1. Add `INTERNAL_SERVICE_KEY` (same value as the other services) to `backend/ats-service/.env`. Make sure it is also in the AI and interview service `.env` files.
2. Set `AUTH_SERVICE_URL` in the AI and interview services for non-local set-ups, and `NEXT_PUBLIC_AI_SERVICE_URL` / `NEXT_PUBLIC_INTERVIEW_SERVICE_URL` in `frontend/.env.local`.
3. Run `npx prisma migrate deploy` in `backend/auth-service` (admin account migration).
4. Restart all services.
5. For phones and tablets: allow ports 3000-3004, 8001 and 8002 in Windows Firewall (Private network), start the AI and interview services with `--host 0.0.0.0`, and open `http://<PC-IP>:3000`. Firebase (Google) sign-in does not work on an IP address; use e-mail and password for the test.

---

## 27. Live demo with Docker and Cloudflare

The `deploy/` folder runs the whole platform in Docker so it can be shown from any browser. Normal development (`npm run dev`, `uvicorn`) is not affected.

| File | Purpose |
|---|---|
| `deploy/start-live.ps1` | Starts Postgres, builds and starts every service, opens a Cloudflare quick tunnel and prints the public link (also saved in `deploy/LIVE_URL.txt`) |
| `deploy/stop-live.ps1` | Stops the live stack |
| `deploy/docker-compose.live.yml` | The services, a Caddy reverse proxy on port 8080 and the tunnel |
| `deploy/Caddyfile` | Routes `/p/<port>/...` to the matching service so one public address serves everything |
| `deploy/secrets.env`, `deploy/secrets-email.env` | Cloudflare R2 settings and e-mail sender settings. Put `BREVO_API_KEY` (and `EMAIL_FROM`) here; the old `SMTP_*` values are no longer used. They are git-ignored; create them on each computer |
| `deploy/README-LIVE.md` | Short notes for running and troubleshooting the demo |

How to use it:

1. Start Docker Desktop, then run `.\deploy\start-live.ps1` from the project folder (the first build takes a while; later runs are quick, or use `-NoBuild`).
2. Open the printed `https://....trycloudflare.com` link. The link **changes on every start** (quick tunnel). A named tunnel with your own domain gives a fixed address.
3. The laptop must stay on and online while the link is in use. Stop with `.\deploy\stop-live.ps1`.
4. Images go to Cloudflare R2 and e-mail goes through Brevo when the secrets files exist. CV files stay private on the server.
5. Google sign-in may fail on a random tunnel domain because it is not in the Firebase authorised domains; e-mail and password sign-in works.
6. The Python services are reached only through the Node services; the ATS service is not public.

Before publishing the repository, check `git status` and make sure no `.env` or `secrets*.env` file is staged.
