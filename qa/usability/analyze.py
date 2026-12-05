"""Usability analysis: SUS + task metrics from CSV.
Usage: python analyze.py [tasks.csv] [sus.csv]
Writes usability_results.md next to the CSVs. Empty CSVs give a 'no data' report.
"""
import csv, statistics as st, sys, pathlib

here = pathlib.Path(__file__).parent
tasks_f = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else here / "tasks.csv"
sus_f = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else here / "sus.csv"


def rows(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sus_score(r):
    s = 0
    for i in range(1, 11):
        v = int(r[f"q{i}"])
        if not 1 <= v <= 5:
            raise ValueError(f"{r['participant']} q{i} out of range")
        s += (v - 1) if i % 2 else (5 - v)
    return s * 2.5


def ci95(xs):
    # t-based 95% CI half-width (small samples); table for df 1..30
    t = {1:12.71,2:4.30,3:3.18,4:2.78,5:2.57,6:2.45,7:2.36,8:2.31,9:2.26,10:2.23,
         11:2.20,12:2.18,13:2.16,14:2.14,15:2.13,16:2.12,17:2.11,18:2.10,19:2.09,20:2.09}
    n = len(xs)
    if n < 2:
        return None
    df = n - 1
    return t.get(df, 2.0) * st.stdev(xs) / n ** 0.5


out = ["# Usability results (generated)", ""]
tasks, sus = rows(tasks_f), rows(sus_f)
if not tasks and not sus:
    out.append("No data yet. No sessions have been run.")
else:
    by = {}
    for r in tasks:
        by.setdefault(r["task"], []).append(r)
    out += ["## Tasks", "", "| Task | n | Completion | Median s | Mean errors | SEQ mean | Target met (>=80% and SEQ>=5.5) |", "|---|---|---|---|---|---|---|"]
    for t, rs in sorted(by.items()):
        n = len(rs)
        comp = sum(int(r["completed"]) for r in rs) / n * 100
        med = st.median(float(r["seconds"]) for r in rs)
        err = st.mean(float(r["errors"]) for r in rs)
        seq = st.mean(float(r["seq"]) for r in rs)
        ok = "yes" if comp >= 80 and seq >= 5.5 else "NO"
        out.append(f"| {t} | {n} | {comp:.0f}% | {med:.0f} | {err:.1f} | {seq:.1f} | {ok} |")
    out.append("")
    if sus:
        sc = [sus_score(r) for r in sus]
        m = st.mean(sc)
        h = ci95(sc)
        ci = f", 95% CI +/- {h:.1f}" if h is not None else ""
        out += ["## SUS", "", f"n = {len(sc)}, mean = {m:.1f}{ci}, min = {min(sc):.1f}, max = {max(sc):.1f}",
                f"Benchmark 68: {'at or above' if m >= 68 else 'BELOW'}", "",
                "Individual scores: " + ", ".join(f"{r['participant']}={s:.1f}" for r, s in zip(sus, sc))]
        out.append("")
    out.append("Note: small convenience sample; findings show problems, not statistical proof.")

(here / "usability_results.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))