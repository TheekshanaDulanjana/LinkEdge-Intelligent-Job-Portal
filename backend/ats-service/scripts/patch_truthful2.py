import io
p = r"D:\02. KDU\Final Year Project\LinkEdge\backend\ats-service\src\routers\matching_router.py"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
s = s.replace("\r\n", "\n")
a = s.index('    record["sha256"] = build_decision_record.__globals__')
b = s.index("    _append_audit(record)")
s = s[:a] + "    seal(record)\n" + s[b:]
a = s.index("                    body = {k: v for k, v in rec.items()")
b = s.index('                    return {"found": True')
s = s[:a] + "                    ok = verify_decision_record(rec)\n" + s[b:]
s = s.replace("import validate_reason, derive_reasons, build_decision_record",
              "import validate_reason, derive_reasons, build_decision_record, seal, verify_decision_record")
if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
