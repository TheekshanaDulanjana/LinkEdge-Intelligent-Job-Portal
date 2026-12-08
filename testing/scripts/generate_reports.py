"""Build the Excel and HTML test reports from the saved results in testing/results (and qa/results for performance).
Nothing is run here. A category with no results file is shown as NOT RUN, never as passed.
Usage: python testing/scripts/generate_reports.py
Output: testing/reports/SkillSync_Test_Results.xlsx and SkillSync_Test_Results.html"""
import ast, glob, html, json, os, time
from collections import Counter
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
TESTING = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(TESTING, ".."))
RES = os.path.join(TESTING, "results")
QA = os.path.join(ROOT, "qa")
OUT = os.path.join(TESTING, "reports")
os.makedirs(OUT, exist_ok=True)

def load(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return None

def nice(name):
    n = name[5:] if name.startswith("test_") else name
    n = n.replace("_", " ").strip()
    return n[:1].upper() + n[1:]

# ------------------------------------------------------------ collect
cats = {}  # name -> dict(header, rows, status_col, note, run)

# Unit
unit = []
for f in sorted(glob.glob(os.path.join(RES, "unit", "*.json"))):
    d = load(f); base = os.path.basename(f)[:-5]
    if not d: continue
    if base.startswith("jest__"):
        svc = base[6:].replace("-", " ").capitalize() + " (Jest)"
        for t in d.get("testResults", []):
            file = os.path.basename(t["name"])
            for a in t.get("assertionResults", []):
                st = {"passed": "PASS", "failed": "FAIL"}.get(a["status"], "SKIP")
                tid = a["title"].split(" ", 1)[0] if a["title"].startswith("UT-") else ""
                unit.append([tid, a["title"].split(" ", 1)[1] if tid else a["title"], svc, file, st, a.get("duration") or 0,
                             (a.get("failureMessages") or [""])[0][:200]])
    else:
        svc, mod = base.split("__")
        svc = svc.replace("-", " ").capitalize() + " (Python)"
        for r in d["results"]:
            unit.append(["", nice(r["test"]), svc, mod + ".py", r["status"], r.get("ms", 0), (r.get("error") or "")[:200]])
for i, r in enumerate(unit, 1):
    if not r[0]: r[0] = f"UT-PY-{i:03d}"
cats["Unit tests"] = dict(header=["ID", "What it checks", "Service", "Test file", "Status", "ms", "Error"], rows=unit, st=4,
                          widths=[14, 70, 26, 28, 9, 8, 40], note="Python (unittest and plain functions) and Jest; no database or network")

# Backend API
api = []; api_run = ""
d = load(os.path.join(RES, "api", "full_qa_run.json"))
if d:
    api_run = d.get("ran_at", "")
    for c in d["cases"]:
        r = d["results"].get(c["id"], {"status": "NOT RUN", "detail": "", "ms": 0})
        api.append([c["id"], c["feature"], c["title"], c["type"], c["priority"], c["expected"], r["status"], r.get("detail", ""), r.get("ms", 0)])
cats["Backend API tests"] = dict(header=["ID", "Feature", "Test case", "Type", "Priority", "Expected", "Status", "Actual / notes", "ms"], rows=api, st=6,
                                 widths=[11, 30, 60, 12, 9, 44, 10, 50, 8], note=f"Six services on an isolated QA stack, database jobportal_qa. Run: {api_run or 'not run'}")

# Integration
integ = []
d = load(os.path.join(RES, "integration", "e2e_flow.json"))
if d:
    for i, r in enumerate(d["results"], 1):
        integ.append([f"IT-{i:03d}", r["req"], r["check"], r["status"], r["detail"]])
cats["Integration tests"] = dict(header=["ID", "Requirement", "Check (auth + application + ATS services, real database)", "Status", "Observed"], rows=integ, st=3,
                                 widths=[9, 12, 66, 10, 70], note="Login, apply, ATS, evidence-gated rejection, audit seal, privacy rights")

# Frontend
fe = []
d = load(os.path.join(RES, "frontend", "frontend.json"))
if d:
    for i, r in enumerate(d["checks"], 1):
        fe.append([f"FE-{i:03d}", r["area"], r["check"], r["status"], r.get("detail", "")])
cats["Frontend tests"] = dict(header=["ID", "Area", "Check", "Status", "Detail"], rows=fe, st=3, widths=[9, 18, 70, 10, 80],
                              note="Type-check, lint, build, browser UI tests and accessibility (axe)")

# Manual cases (from the QA harness source, parsed without running it)
man = []
try:
    src = open(os.path.join(QA, "full_qa", "build_reports.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    for n in tree.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "MAN":
            for t in ast.literal_eval(n.value):
                man.append([t[0], t[1], t[2], t[4], t[5], "NOT RUN"])
except Exception:
    pass
cats["Manual and UI cases"] = dict(header=["ID", "Feature", "Test case", "Expected", "Priority", "Status"], rows=man, st=5, widths=[10, 28, 70, 50, 9, 10],
                                   note="Need a person with a browser; not run")

# Performance / experiments
perf = load(os.path.join(QA, "results", "perf_ats.json"))
prow = []
if perf:
    for i, l in enumerate(perf["levels"], 1):
        prow.append([f"PF-{i:03d}", f"{l['concurrency']} clients", l["requests"], l["rps"], l["p50_ms"], l["p95_ms"], l["p99_ms"], l["error_pct"], "PASS" if l["slo_met"] else "FAIL"])
cats["Performance"] = dict(header=["ID", "Load", "Requests", "Req/s", "p50 ms", "p95 ms", "p99 ms", "Errors %", "Status"], rows=prow, st=8,
                           widths=[9, 14, 10, 9, 9, 9, 9, 10, 10], note="POST /ats/analyze-candidate; target p95 < 500 ms and errors < 1%")

# Defects (status updated when the linked API case now passes)
api_status = {r[0]: r[6] for r in api}
defects = []
try:
    for n in tree.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "DEF":
            for t in ast.literal_eval(n.value):
                st = t[5]
                if st.startswith("OPEN") and api_status.get(t[1]) == "PASS":
                    st = "FIXED + re-tested (case now passes)"
                defects.append([t[0], t[1], t[2], t[3], t[4], st, t[6]])
except Exception:
    pass
cats["Defects"] = dict(header=["ID", "Case", "Defect", "Category", "Severity", "Status", "Fix / recommendation"], rows=defects, st=None,
                       widths=[9, 12, 60, 22, 10, 26, 60], note="From the QA harness; status follows the latest API run")

# ------------------------------------------------------------ summary numbers
SUMCATS = ["Unit tests", "Backend API tests", "Integration tests", "Frontend tests", "Manual and UI cases"]
def summary():
    rows = []
    for name in SUMCATS:
        c = cats[name]; cnt = Counter(r[c["st"]] for r in c["rows"])
        t = len(c["rows"]); p = cnt.get("PASS", 0); f = cnt.get("FAIL", 0)
        b = cnt.get("BLOCKED", 0) + cnt.get("SKIP", 0) + cnt.get("SKIPPED", 0); nr = cnt.get("NOT RUN", 0)
        if t == 0: nr_note = "NOT RUN (no results file)"
        rows.append([name, t, p, f, b, nr, (round(100 * p / (p + f), 1) if p + f else "-"), c["note"] if t else "NOT RUN: no results found. " + c["note"]])
    return rows
S = summary()
tot = [sum(r[i] for r in S) for i in range(1, 6)]
stamp = time.strftime("%Y-%m-%d %H:%M")

# ------------------------------------------------------------ Excel
HEAD = PatternFill("solid", fgColor="1F3864"); HF = Font(bold=True, color="FFFFFF")
FILL = {"PASS": "C6EFCE", "FAIL": "FFC7CE", "BLOCKED": "FFEB9C", "SKIP": "FFEB9C", "SKIPPED": "FFEB9C", "NOT RUN": "E7E6E6"}
thin = Side(style="thin", color="BFBFBF"); BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Summary"
ws.append(["SkillSync / LinkEdge: Test Results"]); ws["A1"].font = Font(bold=True, size=16)
ws.append([f"Generated {stamp} from testing/results. A category with no results is shown as NOT RUN."]); ws.append([])
ws.append(["Category", "Total", "PASS", "FAIL", "BLOCKED / SKIP", "NOT RUN", "Pass % of run", "Note"])
for c in ws[4]: c.fill, c.font, c.border = HEAD, HF, BORDER
for r in S: ws.append(r)
ws.append(["TOTAL", *tot, round(100 * tot[1] / (tot[1] + tot[2]), 1) if tot[1] + tot[2] else "-", "Pass % = PASS / (PASS + FAIL)"])
for row in ws.iter_rows(min_row=5):
    for c in row: c.border = BORDER; c.alignment = Alignment(wrap_text=True, vertical="top")
for c in ws[ws.max_row]: c.font = Font(bold=True)
for i, w in enumerate([24, 8, 8, 8, 16, 10, 14, 90], 1): ws.column_dimensions[get_column_letter(i)].width = w
for name, c in cats.items():
    s = wb.create_sheet(name[:31]); s.append(c["header"])
    for x in s[1]: x.fill, x.font, x.border = HEAD, HF, BORDER
    for r in c["rows"]: s.append(r)
    for row in s.iter_rows(min_row=2):
        for x in row: x.border = BORDER; x.alignment = Alignment(wrap_text=True, vertical="top")
        if c["st"] is not None and row[c["st"]].value in FILL:
            row[c["st"]].fill = PatternFill("solid", fgColor=FILL[row[c["st"]].value]); row[c["st"]].font = Font(bold=True)
    for i, w in enumerate(c["widths"], 1): s.column_dimensions[get_column_letter(i)].width = w
    s.freeze_panes = "A2"; s.auto_filter.ref = s.dimensions
xl = os.path.join(OUT, "SkillSync_Test_Results.xlsx"); wb.save(xl)

# ------------------------------------------------------------ HTML
CSS = ("body{font-family:Segoe UI,Arial,sans-serif;margin:32px;color:#1b2a4a}h1{color:#0a2463}h2{margin-top:36px;color:#0a2463}"
       "table{border-collapse:collapse;width:100%;font-size:14px;margin-top:8px}th{background:#1f3864;color:#fff;text-align:left;padding:8px}"
       "td{border:1px solid #d3dff5;padding:6px 8px;vertical-align:top}.PASS{background:#c6efce;font-weight:600}.FAIL{background:#ffc7ce;font-weight:600}"
       ".BLOCKED,.SKIP,.SKIPPED{background:#ffeb9c;font-weight:600}.NOTRUN{background:#e7e6e6;font-weight:600}.note{color:#52607f}")
def cell(v, status=False):
    s = html.escape(str(v if v is not None else ""))
    return f'<td class="{s.replace(" ", "")}">{s}</td>' if status else f"<td>{s}</td>"
parts = [f"<!doctype html><meta charset=utf-8><title>SkillSync test results</title><style>{CSS}</style><h1>SkillSync / LinkEdge: Test Results</h1>",
         f'<p class="note">Generated {stamp}. A category with no results is shown as NOT RUN.</p><h2>Summary</h2><table><tr>' +
         "".join(f"<th>{h}</th>" for h in ["Category", "Total", "PASS", "FAIL", "Blocked/skip", "Not run", "Pass %", "Note"]) + "</tr>"]
for r in S: parts.append("<tr>" + "".join(cell(v) for v in r) + "</tr>")
parts.append("<tr>" + "".join(cell(v) for v in ["TOTAL", *tot, "", ""]) + "</tr></table>")
for name, c in cats.items():
    parts.append(f'<h2>{html.escape(name)} ({len(c["rows"])})</h2><p class="note">{html.escape(c["note"])}</p><table><tr>' + "".join(f"<th>{html.escape(h)}</th>" for h in c["header"]) + "</tr>")
    for r in c["rows"]:
        parts.append("<tr>" + "".join(cell(v, status=(i == c["st"])) for i, v in enumerate(r)) + "</tr>")
    parts.append("</table>")
open(os.path.join(OUT, "SkillSync_Test_Results.html"), "w", encoding="utf-8").write("\n".join(parts))
print("Excel:", xl)
print("HTML :", os.path.join(OUT, "SkillSync_Test_Results.html"))
for r in S: print(f"{r[0]:<22} total={r[1]:<4} pass={r[2]:<4} fail={r[3]:<3} blocked/skip={r[4]:<3} not run={r[5]}")
