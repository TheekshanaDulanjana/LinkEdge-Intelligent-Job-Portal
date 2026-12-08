# SkillSync Test Suite

Run from the `LinkEdge` project root:

    testing\scripts\run_all.bat            # everything, then rebuild reports
    testing\scripts\run_all.bat unit       # unit | api | integration | frontend

| Category    | What runs                                                     | Result folder              |
|-------------|---------------------------------------------------------------|----------------------------|
| unit        | Python (ats/ai/interview) + Jest (auth/job/application/notification) | `results/unit`      |
| api         | 209-case backend API suite on the isolated QA stack (`jobportal_qa`)  | `results/api`       |
| integration | End-to-end flow (register -> apply -> screen -> decision)             | `results/integration` |
| frontend    | tsc, ESLint, Playwright UI + axe WCAG 2.1 A/AA (installed Chrome)     | `results/frontend`  |

Reports are rebuilt after every run: `reports/SkillSync_Test_Results.xlsx` and `.html`.
A partial run keeps the last saved results of the other categories; categories never run show NOT RUN.
The dev database (`jobportal`) is never touched; API/integration use `jobportal_qa` on ports 13001+/18002+.
Frontend tests reuse the dev server on port 3000 if it is running.
Requirements: Node, Python venv at `backend\ats-service\venv`, PostgreSQL/MySQL for QA DB, Google Chrome.
