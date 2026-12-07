"""Builds the QA workbook (xlsx) and QA report (docx) from qa/results/full_qa_run.json.
Usage: python build_reports.py <run.json> <out_dir>   -- results are copied verbatim; nothing is marked PASS here that the run did not pass."""
import json, sys, os, collections, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule
run = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
R = run["results"]; CASES = run["cases"]
TODAY = "2026-12-07"

# ---------- manual / UI cases: NOT executed in this run (no browser automation was available) ----------
MAN = [
("UI-001","F16 Public website","Landing page renders hero, sections, illustrations; no console errors","Open / at 1440 px","All sections visible, images load, no layout shift","P2"),
("UI-002","F16 Public website","Seeker and Companies marketing pages render new illustrations","Open /seeker and /companies","8 SVG illustrations visible with alt text","P3"),
("UI-003","F16 Public website","Responsive layout at 375 / 768 / 1440 px","Resize each public page","No horizontal scroll, nav collapses to menu","P2"),
("UI-004","F17 Jobs UI","Jobs list: search, filter, pagination, empty state","Use filters; search nonsense text","Results update; friendly empty state","P1"),
("UI-005","F17 Jobs UI","Job detail shows JobPosting data and Apply button states (logged out / seeker / company)","Open a job in 3 states","Correct CTA for each state","P1"),
("UI-006","F17 Jobs UI","Apply flow: AI-use notice modal must be accepted; CV type/size errors shown","Click Apply, try PDF, .exe, 6 MB file","Modal blocks until accepted; clear errors","P1"),
("UI-007","F18 Seeker UI","Seeker dashboard: applications list, status chips, request-review button","Login as seeker","Matches API data; review request works","P1"),
("UI-008","F18 Seeker UI","Profile edit form validation and image upload","Edit profile with bad phone/URL","Inline errors; saved data persists","P2"),
("UI-009","F18 Seeker UI","Interview practice UI: start, answer, score, references shown","Start practice for an application","Questions show source tags; score uses rubric","P2"),
("UI-010","F19 Company UI","Post-job form validation and publish","Submit empty / valid form","Field errors; job appears in list","P1"),
("UI-011","F19 Company UI","Applicants board: score, eligibility, drag between stages, reject needs reason","Open applicants for a job","Reject without supported reason shows 422 message","P1"),
("UI-012","F19 Company UI","Calendar: create / edit / delete event, schedule interview","Use calendar page","Events persist; invite email path triggered","P2"),
("UI-013","F19 Company UI","Analytics dashboard renders KPIs and charts","Open analytics","Numbers match API; no NaN","P2"),
("UI-014","F20 Admin UI","Admin login, users table, disable/enable with reason, audit log view","Login to admin portal","Actions reflected and logged","P1"),
("UI-015","F20 Admin UI","Admin site-content editor saves and public site reflects it","Edit hero text","Public page shows new text","P3"),
("UI-016","F21 Accessibility","Keyboard-only navigation of login, apply modal, job list","Tab through pages","Visible focus, no keyboard trap","P1"),
("UI-017","F21 Accessibility","Automated axe-core WCAG 2.2 AA run (a11y-audit.cjs)","Run script against :3000","0 serious/critical on public pages","P2"),
("UI-018","F21 Accessibility","Screen-reader pass (NVDA) on apply flow","Walk the flow","Labels/announcements correct","P2"),
("UI-019","F22 Cross-browser","Chrome, Edge, Firefox, Safari smoke of login + apply","Run each browser","Same behaviour","P2"),
("UI-020","F22 Cross-browser","Mobile Safari / Chrome Android smoke","Run on device","Usable at 375 px","P3"),
("UI-021","F23 Build","Production build (next build) succeeds","Run npm run build","Exit 0 (not run: would collide with the dev server's .next folder)","P1"),
("UI-022","F23 Build","Lighthouse performance/SEO/best-practices on public pages","Run Lighthouse","Scores recorded","P3"),
("E2E-001","F24 End to end","Full journey: register company, post job, seeker applies, ATS scores, company shortlists, schedules, rejects with evidence","Existing qa/e2e/flow_test.py (own stack)","All steps pass (last run 2026-12-04, not re-run today)","P1"),
("USA-001","F25 Usability","Task success and SUS >= 68 with 5+ participants","Run usability script","Targets met (needs ethics approval and participants)","P2"),
]
STATUS_ORDER = {"FAIL":0,"BLOCKED":1,"NOT RUN":2,"PASS":3}
rows = []
for c in CASES:
    r = R.get(c["id"], {"status":"NOT RUN","detail":"","ms":0})
    rows.append([c["id"], c["feature"], c["title"], c["type"], c["priority"], c["steps"], c["expected"], c["automated"], r["status"], r["detail"], r["ms"]])
for m in MAN:
    rows.append([m[0], m[1], m[2], "Manual/UI", m[5], m[3], m[4], "No", "NOT RUN", "Not executed in this run: no browser automation / live UI session was available. Script is ready for a manual pass.", 0])
cnt = collections.Counter(r[8] for r in rows)
auto = collections.Counter(r[8] for r in rows if r[7]=="Yes")

# ---------- defects ----------
DEF = [
("QD-01","VER-006","Resend-verification revealed whether an e-mail is registered (404 vs 200)","Security (user enumeration)","Medium","FIXED + re-tested","auth-service auth.service.ts: same generic response for unknown / already-verified accounts."),
("QD-02","APP-002","Server accepted an application with the AI-use notice NOT accepted (201); only the UI modal enforced it","Compliance (AI transparency)","High","FIXED + re-tested","application.controller.ts now returns 400 AI_NOTICE_REQUIRED unless aiNoticeAccepted is true. Frontend already sends it."),
("QD-03","LOG-012","No server-side logout / token revocation for seekers and companies; a stolen access token stays valid until it expires (15 min)","Security","Medium","OPEN","Add refresh-token revocation + short deny-list, or document as accepted risk with 15-min expiry."),
("QD-04","PWD-006","No change-password for logged-in seekers/companies (only reset-by-email; admin portal has it)","Functional gap","Medium","OPEN","Add PATCH /auth/change-password requiring current password."),
("QD-05","ATS-116","Skill hierarchy missing: PostgreSQL/MySQL experience does not satisfy a required 'SQL' (same as DEF-035)","Functional (scoring accuracy)","Low","OPEN (known)","Add parent-skill mapping in taxonomy; already listed as a limitation."),
("QD-06","SEC-005","Access token stored in browser localStorage, readable by any XSS (same as DEF-013)","Security","Medium","OPEN (known)","Move to httpOnly, SameSite cookie; CSP already mitigates."),
("QD-07","LINT","Frontend ESLint: 78 errors / 46 warnings (mostly no-explicit-any, require() in scripts, unescaped quotes). tsc --noEmit is clean (0 errors)","Maintainability","Low","OPEN","Fix or scope rules; not user-facing."),
("QD-09","INFRA","application-service created 10 separate Prisma clients (auth-service 8), each with its own connection pool: one service held ~55 Postgres connections and, with the dev stack running, PostgreSQL hit max_connections ('too many clients') during testing","Reliability / scalability","High","FIXED + re-tested","Shared singleton src/lib/prisma.ts in application-service and auth-service; connections dropped from ~141 to ~25; both services type-check and the full suite re-ran green. job-service already used one client. user.repository.ts and one startup helper in auth-service still use their own client (minor)."),
("QD-10","AUTH-001","The 7-day refresh token cannot renew a session: /auth/refresh-token requires a still-valid ACCESS token (and rejects the refresh token), so once the 15-minute access token expires the user must log in again and the refresh token is effectively unused","Functional / security design","Medium","OPEN","Make the endpoint accept the refresh token (with rotation and server-side revocation, which also fixes QD-03), or drop the refresh token."),
("QD-08","HARNESS","QA harness bug (found by me, mine): the auth restart helper started auth-service without QA settings, so ~75 test users (@example.test) were written to the DEV database 'jobportal' before I noticed","Test-process defect","High (data hygiene)","Harness FIXED; DEV rows NOT removed","restart_auth.ps1 now refuses to run unless QA_DB_URL ends in /jobportal_qa and sets DATABASE_URL. Cleanup of the dev rows needs your OK."),
]
# ---------- traceability ----------
def worst(ids):
    s = [R.get(i,{}).get("status","NOT RUN") for i in ids]
    return min(s, key=lambda x: STATUS_ORDER[x]) if s else "NOT RUN"
TR = [
("R-01","ATS endpoints require service key",["ATS-101"],""),
("R-02","Strong CV outranks weak CV",["ATS-102","ATS-103"],""),
("R-03","Eligibility follows the job's own requirements",["ATS-104","ATS-108"],"ATS-116 (skill hierarchy) is a known limitation"),
("R-04","Rejection reason accepted only if data supports it",["REJ-101","REJ-102"],""),
("R-05","Non-merit reasons refused",["REJ-103"],""),
("R-06","Decision record sealed (sha256) and verifiable",["REJ-101","REJ-106"],"plus unit tests test_truthful_decisions"),
("R-07","No auto-rejection",["REJ-105"],""),
("R-08","Reject blocked (422) when unsupported; status route cannot reject",["REJ-102","REJ-104"],"503-when-ATS-down not exercised today"),
("R-09","Human review request and own-data export",["PRV-001","PRV-002"],""),
("R-10","AI-use notice must be accepted before applying",["APP-002","PRV-004"],"API now enforced (QD-02); modal UI = manual UI-006"),
("R-11","Protected attributes do not influence score",["ATS-110"],"selection-rate study is in experiments, not re-run today"),
("R-12","CV parsing accuracy floor",["ATS-105","ATS-107"],"benchmark script exit 0, no numeric re-check today"),
("R-13","Skills taxonomy standards (ESCO/O*NET)",[],"unit test_standard_taxonomy: 6/6 OK"),
("R-14","Prompt-injection cannot change outcome",["ATS-109"],"interview injection script exit 0"),
("R-15","Interview question provenance",["INT-001"],"unit test_references exit 0 (mocked model); live LLM not tested"),
("R-16","Interview rubric scoring",[],"unit test_rubric exit 0"),
("R-17","ATS latency p95 <= 500 ms to 25 clients",[],"load test today: p95 401 ms at 25 clients, 0% errors (SLO met)"),
("R-18","Security scan / dependency audit in CI",["SEC-001","SEC-002","SEC-003","SEC-004","SEC-006","SEC-007"],"API-level checks only; CI scans not re-run"),
("R-19","WCAG 2.2 AA public pages",["UI-017"],"axe audit NOT re-run today"),
("R-20","JobPosting JSON-LD valid",["JOB-001"],"check-jobposting.cjs not re-run today"),
("R-21","Core journeys end to end",["REG-001","LOG-001","JOB-001","APP-001","E2E-001"],"API journeys executed; UI journeys NOT RUN"),
("R-22","Usability SUS >= 68",["USA-001"],"requires participants + ethics approval"),
]
allstat = {r[0]: r[8] for r in rows}
def tstat(ids):
    s = [allstat.get(i,"NOT RUN") for i in ids]
    return min(s, key=lambda x: STATUS_ORDER[x]) if s else "see note"

# ---------- workbook ----------
wb = Workbook()
HDR = PatternFill("solid", fgColor="1F3864"); HF = Font(color="FFFFFF", bold=True)
thin = Side(style="thin", color="BBBBBB"); BOR = Border(left=thin,right=thin,top=thin,bottom=thin)
FILL = {"PASS":"C6EFCE","FAIL":"FFC7CE","BLOCKED":"FFEB9C","NOT RUN":"D9D9D9"}
def sheet(ws, head, data, widths, status_col=None):
    ws.append(head)
    for c in ws[1]: c.fill=HDR; c.font=HF; c.alignment=Alignment(wrap_text=True, vertical="center"); c.border=BOR
    for d in data: ws.append(d)
    for row in ws.iter_rows(min_row=2):
        for c in row: c.alignment=Alignment(wrap_text=True, vertical="top"); c.border=BOR
        if status_col is not None:
            v=row[status_col].value
            if v in FILL: row[status_col].fill=PatternFill("solid", fgColor=FILL[v]); row[status_col].font=Font(bold=True)
    for i,w in enumerate(widths,1): ws.column_dimensions[get_column_letter(i)].width=w
    ws.freeze_panes="A2"; ws.auto_filter.ref=ws.dimensions
ws = wb.active; ws.title="Summary"
tot = sum(cnt.values()); ex = cnt["PASS"]+cnt["FAIL"]
S = [["SkillSync / LinkEdge - Full QA Summary"],["Executed", run["ran_at"]+" (final full run); report date "+TODAY],["Tester","QA run prepared with Claude for O.P.T. Dulanjana (D/BIT/23/0026)"],
 ["Build under test","branch feature/production, uncommitted working tree, isolated QA stack (ports 13001-13003, 18002-18004, DB jobportal_qa)"],[],
 ["Metric","Count"],["Total cases (automated + manual)",tot],["PASS",cnt["PASS"]],["FAIL",cnt["FAIL"]],["BLOCKED (could not be run in this environment)",cnt["BLOCKED"]],["NOT RUN (manual / UI, not executed)",cnt["NOT RUN"]],
 ["Automated cases defined / run to a verdict", f'{sum(auto.values())} defined; {auto["PASS"]+auto["FAIL"]} run to a verdict; {auto["BLOCKED"]} blocked by the environment'],["Automated pass rate (of executed)", f'{auto["PASS"]}/{auto["PASS"]+auto["FAIL"]} = {100*auto["PASS"]/max(1,auto["PASS"]+auto["FAIL"]):.1f}%'],[],
 ["HONEST READING","Every FAIL below is either a real open defect or a documented limitation. Not everything passes, and no result was edited to make it pass. 7 test-script mistakes found during the first runs were fixed in the TEST (not the product); 3 real product defects were fixed in code and re-tested (QD-01 user enumeration, QD-02 AI-notice enforcement, QD-09 DB connection-pool multiplication)."],
 [],["Other automated checks","Result"],
 ["ATS unit suite: standard taxonomy","6 tests, OK"],["ATS/interview script-style suites (api_flow, truthful_decisions, parsing_benchmark, injection, references, rubric)","exit code 0 each; they run on import so unittest reports 'Ran 0 tests' - exit 0 means no assertion failed, but no per-test count is available"],
 ["Frontend TypeScript (tsc --noEmit)","0 errors"],["Frontend ESLint","78 errors, 46 warnings (QD-07)"],["Load test ATS (QA stack, 8 s/level)","p95: 17 ms @1, 75 ms @5, 155 ms @10, 401 ms @25 clients; 0% errors; SLO p95<=500 ms met. Note: ~2 s max outliers at every level."],
 ["ai-service unit tests","none exist (gap); only API-level cases AIS-001..006 here"],["Not run today","next build, a11y axe audit, e2e flow_test, Lighthouse, cross-browser, real e-mail, live-LLM quality, usability study"]]
for r_ in S: ws.append(r_)
ws["A1"].font=Font(size=15,bold=True); 
for r_ in (6,16): 
    for c in ws[r_]: c.fill=HDR; c.font=HF
ws.column_dimensions["A"].width=62; ws.column_dimensions["B"].width=110
for row in ws.iter_rows(): 
    for c in row: c.alignment=Alignment(wrap_text=True, vertical="top")
sheet(wb.create_sheet("Test Cases & Results"),["ID","Feature","Title","Type","Priority","Steps / Scenario","Expected","Automated","Status","Actual / Notes","ms"],rows,[10,30,60,14,8,46,40,10,11,70,8],8)
sheet(wb.create_sheet("Defects"),["ID","Case","Defect","Category","Severity","Status","Fix / Recommendation"],DEF,[8,10,70,22,14,22,70])
sheet(wb.create_sheet("Traceability"),["Req","Requirement","Linked cases","Status (worst linked case)","Notes"],[[a,b,", ".join(c) or "(unit / experiment)",tstat(c),n] for a,b,c,n in TR],[8,52,46,22,70],3)
fe = collections.OrderedDict()
for r_ in rows:
    f=fe.setdefault(r_[1],collections.Counter()); f[r_[8]]+=1
sheet(wb.create_sheet("By Feature"),["Feature","Total","PASS","FAIL","BLOCKED","NOT RUN"],[[k,sum(v.values()),v["PASS"],v["FAIL"],v["BLOCKED"],v["NOT RUN"]] for k,v in sorted(fe.items())],[52,8,8,8,10,10])
sheet(wb.create_sheet("Method & Limits"),["Topic","Detail"],[
 ["Environment","Isolated stack: auth 13001, job 13002, application 13003, ai 18002, ats 18003, interview 18004; Postgres DB jobportal_qa; dummy Gemini key; notification service intentionally unreachable."],
 ["Harness","qa/full_qa (Python + requests + psycopg2). Cases are decorated functions; PASS/FAIL/BLOCKED/NOT RUN is recorded per case in qa/results/full_qa_run.json."],
 ["Rate limiters","Hard-coded in auth-service (5 failed logins -> 30 min lock; 30 non-success /auth requests per 15 min). Auth-service is restarted between groups to reset them. LOG-015 (login rate limit) therefore reported BLOCKED, LOG-007 covers the lockout."],
 ["Not covered","No browser/UI automation was possible (built-in browser cannot open localhost); all UI-xxx and E2E-001 are NOT RUN. Live LLM quality, SMTP delivery, multi-admin scenarios, expired-JWT forgery are BLOCKED."],
 ["Corrections during testing","First run: 107 pass / 39 fail / 13 blocked of 160 (final, after 49 more cases were added: 196 / 5 / 8 of 209 automated + 24 manual NOT RUN = 233). Most failures were wrong paths/payloads in my test scripts and 401s from my harness restart bug (QD-08). Final numbers are from a clean full re-run after fixes."],
 ["Limits worked around","job-service allows 120 writes / 15 min / IP and 50 new jobs / company / 24 h; auth-service has hard-coded login and /auth limiters. The harness restarts the QA job/auth services between groups and ages old QA jobs so these protections (which are correct behaviour) do not mask other results. The 50/day quota itself is not a separate case."],
 ["Data hygiene","The harness refuses non-jobportal_qa databases. Before that guard existed, auth restarts leaked ~75 @example.test users into the DEV db (QD-08)."]],[26,150])
wb.save(os.path.join(out,"SkillSync_Full_QA_Workbook.xlsx"))

# ---------- docx report ----------
from docx import Document
from docx.shared import Pt, RGBColor
doc = Document(); doc.styles["Normal"].font.name="Calibri"; doc.styles["Normal"].font.size=Pt(10.5)
doc.add_heading("SkillSync / LinkEdge - Full QA Report",0)
doc.add_paragraph(f"Date: {TODAY}   |   Final full run: {run['ran_at']}   |   Author: O.P.T. Dulanjana (D/BIT/23/0026), test execution assisted by Claude\nBuild: branch feature/production (uncommitted working tree). Environment: isolated QA stack + QA database.")
doc.add_heading("1. Verdict",1)
doc.add_paragraph(f"{tot} test cases were defined feature by feature ({len(CASES)} automated API/service cases, {len(MAN)} manual/UI cases). Of the {auto['PASS']+auto['FAIL']} automated cases that ran to a verdict, {auto['PASS']} passed and {auto['FAIL']} failed. {cnt['BLOCKED']} cases could not be run in this environment and {cnt['NOT RUN']} manual/UI cases were not executed.")
doc.add_paragraph("This is not a 100% pass. The report says so on purpose: each failure is either a real open defect or a documented limitation, nothing was edited to turn red into green, and the three real product defects found today (QD-01, QD-02, QD-09) were fixed in code and re-tested.")
t=doc.add_table(rows=1,cols=2); t.style="Light Grid Accent 1"; t.rows[0].cells[0].text="Status"; t.rows[0].cells[1].text="Cases"
for k in ("PASS","FAIL","BLOCKED","NOT RUN"):
    c=t.add_row().cells; c[0].text=k; c[1].text=str(cnt[k])
doc.add_heading("2. Results by feature",1)
t=doc.add_table(rows=1,cols=5); t.style="Light Grid Accent 1"
for i,h in enumerate(["Feature","PASS","FAIL","BLOCKED","NOT RUN"]): t.rows[0].cells[i].text=h
for k,v in sorted(fe.items()):
    c=t.add_row().cells; c[0].text=k; 
    for i,s in enumerate(["PASS","FAIL","BLOCKED","NOT RUN"],1): c[i].text=str(v[s])
doc.add_heading("3. Defects and open findings",1)
for d in DEF:
    p=doc.add_paragraph(style="List Bullet"); r=p.add_run(f"{d[0]} [{d[4]}] {d[5]} - "); r.bold=True; p.add_run(f"{d[2]}. {d[6]}")
doc.add_heading("4. Failed cases (final run)",1)
for r_ in rows:
    if r_[8]=="FAIL": doc.add_paragraph(f"{r_[0]} - {r_[2]}: {r_[9][:300]}", style="List Bullet")
doc.add_heading("5. Blocked and not-run cases",1)
doc.add_paragraph("Blocked (environment cannot run them): " + "; ".join(f"{r_[0]} ({r_[9][:70]})" for r_ in rows if r_[8]=="BLOCKED"))
doc.add_paragraph("Not run (manual/UI, scripts ready in the workbook): " + ", ".join(r_[0] for r_ in rows if r_[8]=="NOT RUN") + ". These need a live browser session; they must be executed by hand or with Playwright before claiming UI coverage.")
doc.add_heading("6. Other checks",1)
for l in ["ATS standard-taxonomy unit tests: 6/6 OK. Other ATS/interview suites are script-style (exit 0 = no assertion failed, no per-test count).","TypeScript compile: 0 errors. ESLint: 78 errors, 46 warnings.","Load test on ATS scoring: p95 17/75/155/401 ms at 1/5/10/25 concurrent clients, 0% errors, SLO (<=500 ms) met; occasional ~2 s outliers.","Requirement traceability R-01..R-22 is in the workbook (Traceability sheet); R-19, R-20, R-22 and UI parts of R-10/R-21 are not re-verified today."]:
    doc.add_paragraph(l, style="List Bullet")
doc.add_heading("7. Process note (disclosure)",1)
doc.add_paragraph("While running the suite, my harness restarted auth-service without the QA settings, so about 75 throw-away test users (@example.test) were written to your development database 'jobportal'. The harness is fixed and now refuses non-QA databases. Those dev rows have not been deleted; removal needs your approval.")
doc.add_heading("8. Recommended next steps",1)
for l in ["Decide on the dev-DB cleanup (QD-08).","Fix QD-03, QD-04 and QD-10 (logout revocation, change-password, refresh-token redemption) or record them as accepted risks in the thesis.","Run the UI/E2E list manually or with Playwright, plus next build, axe audit and flow_test, then update this report.","Add unit tests to ai-service; convert script-style suites to unittest/pytest so counts are reported."]:
    doc.add_paragraph(l, style="List Number")
doc.save(os.path.join(out,"SkillSync_Full_QA_Report.docx"))
print(cnt, auto, "->", out)
