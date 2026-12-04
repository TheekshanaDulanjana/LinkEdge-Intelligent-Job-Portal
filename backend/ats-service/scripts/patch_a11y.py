import io, glob, os
F = r"D:\02. KDU\Final Year Project\LinkEdge\frontend\src"

def rep(rel, old, new, count_expected=None):
    p = os.path.join(F, rel)
    s = io.open(p, encoding="utf-8", newline="").read()
    n = s.count(old)
    assert n >= 1, f"{rel}: anchor missing: {old[:50]}"
    if count_expected:
        assert n == count_expected, f"{rel}: expected {count_expected}, found {n}"
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print(rel, n)

rep(r"components\auth\LoginSection.tsx", 'className="text-xs text-gray-400 hover:underline"', 'className="text-xs text-gray-600 hover:underline"', 1)
rep(r"components\auth\LoginSection.tsx", 'px-2 text-black/50">or continue', 'px-2 text-black/60">or continue', 1)
rep(r"components\auth\RegisterSection.tsx", 'px-2 text-black/50">or continue', 'px-2 text-black/60">or continue', 1)
rep(r"components\auth\RegisterSection.tsx", "'text-gray-500 hover:text-black'", "'text-gray-700 hover:text-black'")
rep(r"app\jobs\page.tsx", 'text-xs text-slate-400 mt-1">Try adjusting', 'text-xs text-slate-500 mt-1">Try adjusting', 1)
rep(r"components\landing\Feedback.tsx", "bg-sky-50 text-[#0F9DE4] border border-sky-100 truncate", "bg-sky-50 text-sky-700 border border-sky-100 truncate", 1)

hits = []
for fp in glob.glob(F + r"\**\*.tsx", recursive=True):
    t = io.open(fp, encoding="utf-8").read()
    if "text-xs text-gray-400 font-medium" in t:
        hits.append(fp.replace(F, ""))
print("tap-to-search candidates:", hits)
