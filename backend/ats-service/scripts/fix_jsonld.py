import io
p = r"D:\02. KDU\Final Year Project\LinkEdge\frontend\src\lib\jobPostingSchema.ts"
s = io.open(p, encoding="utf-8", newline="").read()
a = s.index("/** JSON for a <script")
new = '''/** JSON for a <script type="application/ld+json"> tag. `<` is escaped so job text cannot close the tag (XSS). */
const LS = new RegExp(String.fromCharCode(0x2028), 'g');
const PS = new RegExp(String.fromCharCode(0x2029), 'g');
export function jsonLdScript(ld: Record<string, unknown>): string {
  return JSON.stringify(ld)
    .replace(/</g, '\\\\u003c')
    .replace(LS, '\\\\u2028')
    .replace(PS, '\\\\u2029');
}
'''
s = s[:a] + new
io.open(p, "w", encoding="utf-8", newline="").write(s)
print([hex(ord(c)) for c in s if ord(c) in (0x2028, 0x2029)])
print(s[a:])
