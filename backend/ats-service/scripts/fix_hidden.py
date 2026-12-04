import io, shutil
B = r"D:\02. KDU\Final Year Project\LinkEdge\backend"
p = B + r"\interview-service\src\security\untrusted.py"
s = io.open(p, encoding="utf-8", newline="").read()
a = s.index("_HIDDEN = re.compile(")
b = s.index("# (category, pattern)")
new = '''# Built from code points so this source file itself contains no invisible/bidi characters.
_HIDDEN_RANGES = [(0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x2064),
                  (0x2066, 0x2069), (0xFEFF, 0xFEFF), (0xE0000, 0xE007F)]
_HIDDEN = re.compile(
    "[" + "".join(re.escape(chr(lo)) + "-" + re.escape(chr(hi)) for lo, hi in _HIDDEN_RANGES) + "]"
)

'''
s = s[:a] + new + s[b:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
shutil.copyfile(p, B + r"\ai-service\src\security\untrusted.py")
bad = [c for c in s if ord(c) in range(0x200B, 0x2070) or ord(c) == 0xFEFF]
print("hidden chars left in source:", len(bad))
