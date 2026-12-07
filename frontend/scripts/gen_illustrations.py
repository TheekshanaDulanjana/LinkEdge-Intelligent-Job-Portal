"""Generate the SkillSync landing-page illustrations (original flat vector art, brand colours).

Run:  python gen_illustrations.py [output_dir]
Output: matching, interview, skill-gap, screening, dashboard, profiles, workflow, cta (.svg)
No real people, names or logos are drawn: names are grey placeholder bars.
"""
import os
import sys

NAVY, BLUE, SKY, INK, SLATE, LINE = "#0025B8", "#0F9DE4", "#EAF6FD", "#0F172A", "#64748B", "#E2E8F0"
GREEN, AMBER, ROSE, WHITE = "#059669", "#F59E0B", "#E11D48", "#FFFFFF"
FONT = "Inter, 'Segoe UI', Arial, sans-serif"


def svg(w, h, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" font-family="{FONT}">
<defs>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{NAVY}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F4FAFE"/><stop offset="1" stop-color="#DCEFFB"/></linearGradient>
<filter id="s" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#0F2F6B" flood-opacity="0.16"/></filter>
</defs>
<rect width="{w}" height="{h}" fill="url(#bg)"/>
<circle cx="{w*0.88:.0f}" cy="{h*0.12:.0f}" r="{h*0.28:.0f}" fill="{BLUE}" opacity="0.10"/>
<circle cx="{w*0.08:.0f}" cy="{h*0.92:.0f}" r="{h*0.24:.0f}" fill="{NAVY}" opacity="0.08"/>
{body}
</svg>
'''


def card(x, y, w, h, r=24, fill=WHITE):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" filter="url(#s)"/>'


def t(x, y, s, size=22, weight=600, fill=INK, anchor="start"):
    s = s.replace("&", "&amp;")
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


def line(x, y, w, h=12, fill=LINE, r=6):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def chip(x, y, label, color=GREEN, size=20):
    w = int(len(label) * size * 0.56 + 34)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{size+18}" rx="{(size+18)//2}" fill="{color}" opacity="0.14"/>'
            + t(x + w / 2, y + size + 2, label, size, 600, color, "middle")), w


def chips(x, y, items, gap=12, maxw=999):
    out, cx, cy = [], x, y
    for label, color in items:
        c, w = chip(cx, cy, label, color)
        if cx + w > x + maxw:
            cx, cy = x, cy + 50
            c, w = chip(cx, cy, label, color)
        out.append(c)
        cx += w + gap
    return "".join(out)


def avatar(cx, cy, r=26, fill="url(#g)"):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/><circle cx="{cx}" cy="{cy-r*0.2:.0f}" r="{r*0.32:.0f}" fill="#fff" opacity="0.9"/>'
            f'<path d="M{cx-r*0.55:.0f} {cy+r*0.62:.0f} a{r*0.55:.0f} {r*0.5:.0f} 0 0 1 {r*1.1:.0f} 0z" fill="#fff" opacity="0.9"/>')


def gauge(cx, cy, r, pct, label, size=52, sub="match"):
    c = 2 * 3.14159 * r
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{LINE}" stroke-width="22"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#g)" stroke-width="22" stroke-linecap="round" '
            f'stroke-dasharray="{c*pct/100:.0f} {c:.0f}" transform="rotate(-90 {cx} {cy})"/>'
            + t(cx, cy + size * 0.34, label, size, 800, INK, "middle")
            + (t(cx, cy + size * 0.34 + 30, sub, 20, 600, SLATE, "middle") if sub else ""))


def check(cx, cy, r=18, fill=GREEN):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>'
            f'<path d="M{cx-r*0.45:.0f} {cy:.0f} l{r*0.3:.0f} {r*0.32:.0f} l{r*0.62:.0f} -{r*0.7:.0f}" fill="none" stroke="#fff" stroke-width="{r*0.2:.0f}" stroke-linecap="round" stroke-linejoin="round"/>')


def matching():
    b = card(90, 90, 460, 620)
    b += avatar(170, 180, 38) + line(230, 156, 230, 18, "#CBD5E1") + line(230, 188, 150, 12)
    b += t(130, 276, "SKILLS FOUND IN CV", 17, 700, SLATE)
    b += chips(130, 296, [("Python", GREEN), ("SQL", GREEN), ("REST APIs", GREEN), ("Git", GREEN), ("Docker", GREEN)], maxw=380)
    b += t(130, 440, "EXPERIENCE", 17, 700, SLATE) + line(130, 462, 330, 12) + line(130, 486, 270, 12) + line(130, 510, 300, 12)
    b += t(130, 570, "EDUCATION", 17, 700, SLATE) + line(130, 592, 250, 12) + line(130, 616, 180, 12)
    b += f'<path d="M560 400 H640" stroke="url(#g)" stroke-width="6" stroke-dasharray="2 12" stroke-linecap="round"/>'
    b += f'<circle cx="600" cy="400" r="30" fill="url(#g)"/><path d="M588 400 h24 m-9 -9 l9 9 l-9 9" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
    b += card(660, 110, 460, 580)
    b += t(700, 170, "Backend Developer", 28, 800) + t(700, 202, "Match against this job", 18, 500, SLATE)
    b += gauge(890, 340, 92, 86, "86%")
    b += t(700, 486, "MATCHED", 17, 700, GREEN) + chips(700, 504, [("Python", GREEN), ("SQL", GREEN), ("Docker", GREEN)], maxw=390)
    b += t(700, 590, "MISSING", 17, 700, ROSE) + chips(700, 608, [("Kubernetes", ROSE)], maxw=390)
    return svg(1200, 800, b)


def interview():
    b = card(110, 80, 980, 640)
    b += f'<circle cx="190" cy="170" r="34" fill="url(#g)"/><rect x="178" y="152" width="24" height="30" rx="12" fill="#fff"/><path d="M172 176 a18 18 0 0 0 36 0" fill="none" stroke="#fff" stroke-width="4"/>'
    b += t(240, 164, "AI interviewer", 20, 700) + t(240, 192, "Backend Developer · Question 3 of 7", 17, 500, SLATE)
    b += f'<rect x="150" y="226" width="610" height="96" rx="22" fill="{SKY}"/>' + t(180, 266, "Tell me about a time you fixed a", 24, 600, NAVY) + t(180, 300, "problem in production.", 24, 600, NAVY)
    b += f'<rect x="420" y="344" width="630" height="130" rx="22" fill="url(#g)"/>'
    for i, w in enumerate([520, 560, 470, 300]):
        b += line(450, 372 + i * 24, w, 12, "#FFFFFF", 6).replace('fill="#FFFFFF"', 'fill="#FFFFFF" opacity="0.75"')
    b += card(150, 506, 900, 170, 20, "#F8FAFC")
    b += t(180, 552, "Answer score", 18, 700, SLATE) + t(180, 600, "4 / 5", 44, 800, INK)
    for i in range(5):
        b += f'<rect x="{180 + i * 62}" y="620" width="52" height="14" rx="7" fill="{BLUE if i < 4 else LINE}"/>'
    b += t(520, 552, "FEEDBACK", 17, 700, SLATE)
    b += check(536, 596, 14) + t(562, 604, "Clear situation and action", 21, 600)
    b += f'<circle cx="536" cy="642" r="14" fill="{AMBER}"/><rect x="530" y="632" width="12" height="12" rx="2" fill="#fff"/>' + t(562, 650, "Add a measurable result", 21, 600)
    return svg(1200, 800, b)


def skill_gap():
    b = card(90, 100, 600, 600)
    b += t(130, 164, "Skills for Data Analyst", 28, 800) + t(130, 196, "Your CV compared with the role", 18, 500, SLATE)
    rows = [("SQL", 92, GREEN), ("Excel", 80, GREEN), ("Python", 55, AMBER), ("Power BI", 14, ROSE), ("Statistics", 38, AMBER)]
    for i, (n, p, c) in enumerate(rows):
        y = 250 + i * 80
        b += t(130, y, n, 22, 700) + f'<rect x="130" y="{y+16}" width="520" height="18" rx="9" fill="{LINE}"/>'
        b += f'<rect x="130" y="{y+16}" width="{520*p//100}" height="18" rx="9" fill="{c}"/>'
    b += f'<rect x="130" y="620" width="380" height="50" rx="25" fill="{ROSE}" opacity="0.12"/>' + t(150, 653, "Biggest gap: Power BI", 21, 700, ROSE)
    b += f'<path d="M705 400 H760" stroke="url(#g)" stroke-width="6" stroke-dasharray="2 12" stroke-linecap="round"/>'
    for i, (title, tag) in enumerate([(("Power BI", "for beginners"), "Course suggestion"), (("Statistics", "for analysts"), "Course suggestion")]):
        y = 190 + i * 210
        b += card(780, y, 340, 180, 22)
        b += f'<rect x="806" y="{y+26}" width="76" height="76" rx="18" fill="url(#g)"/><path d="M834 {y+48} l26 17 l-26 17z" fill="#fff"/>'
        b += t(900, y + 60, title[0], 22, 800) + t(900, y + 90, title[1], 18, 500, SLATE)
        b += chip(806, y + 122, tag, BLUE, 17)[0]
    return svg(1200, 800, b)


def screening():
    b = card(90, 90, 760, 620)
    b += t(130, 154, "Applicants", 30, 800) + t(130, 186, "Backend Developer · ranked by fit", 18, 500, SLATE)
    b += chip(640, 124, "Best fit first", BLUE, 18)[0]
    scores = [(92, GREEN), (87, GREEN), (81, GREEN), (74, AMBER), (63, AMBER)]
    for i, (s, c) in enumerate(scores):
        y = 220 + i * 96
        if i == 0:
            b += f'<rect x="110" y="{y-14}" width="720" height="84" rx="18" fill="{SKY}"/>'
        b += f'<circle cx="150" cy="{y+28}" r="20" fill="{NAVY if i == 0 else "#94A3B8"}"/>' + t(150, y + 36, str(i + 1), 20, 800, "#fff", "middle")
        b += avatar(212, y + 28, 24, "#CBD5E1") + line(252, y + 10, 200, 14, "#CBD5E1") + line(252, y + 36, 130, 11)
        b += f'<rect x="520" y="{y+20}" width="200" height="16" rx="8" fill="{LINE}"/><rect x="520" y="{y+20}" width="{200*s//100}" height="16" rx="8" fill="{c}"/>'
        b += t(792, y + 38, str(s), 26, 800, INK, "end")
    b += card(890, 150, 250, 460)
    b += t(920, 210, "Why 92?", 24, 800) + t(920, 240, "Matched skills", 16, 700, SLATE)
    for i, n in enumerate(["Python", "SQL", "Docker", "Git"]):
        b += check(936, 282 + i * 52, 14) + t(962, 290 + i * 52, n, 20, 600)
    b += t(920, 510, "Missing", 16, 700, SLATE) + f'<circle cx="936" cy="544" r="14" fill="{ROSE}"/><path d="M930 538 l12 12 m0 -12 l-12 12" stroke="#fff" stroke-width="3" stroke-linecap="round"/>' + t(962, 552, "Kubernetes", 20, 600)
    return svg(1200, 800, b)


def dashboard():
    b = card(70, 90, 760, 620)
    b += t(110, 154, "Hiring pipeline", 30, 800) + t(110, 186, "Every application, one view", 18, 500, SLATE)
    cols = [("Applied", 4, BLUE), ("Interview", 2, AMBER), ("Offer", 1, GREEN)]
    for i, (n, k, c) in enumerate(cols):
        x = 110 + i * 232
        b += f'<rect x="{x}" y="220" width="216" height="450" rx="18" fill="#F1F5F9"/>' + f'<circle cx="{x+26}" cy="256" r="8" fill="{c}"/>' + t(x + 44, 263, n, 20, 700) + t(x + 196, 263, str(k), 18, 700, SLATE, "end")
        for j in range(k):
            y = 290 + j * 94
            b += f'<rect x="{x+14}" y="{y}" width="188" height="80" rx="14" fill="#fff"/>' + avatar(x + 44, y + 40, 18, "#CBD5E1") + line(x + 72, y + 26, 100, 12, "#CBD5E1") + line(x + 72, y + 48, 70, 10)
    b += card(860, 110, 290, 330)
    b += t(888, 160, "December", 22, 800)
    for r in range(4):
        for cidx in range(5):
            x, y = 892 + cidx * 50, 200 + r * 54
            hi = (r, cidx) == (1, 2)
            b += (f'<circle cx="{x}" cy="{y}" r="19" fill="url(#g)"/>' if hi else f'<circle cx="{x}" cy="{y}" r="19" fill="#F1F5F9"/>') + t(x, y + 7, str(r * 5 + cidx + 1), 17, 700, "#fff" if hi else SLATE, "middle")
    b += card(860, 470, 290, 190)
    b += f'<rect x="886" y="500" width="8" height="70" rx="4" fill="{BLUE}"/>' + t(912, 526, "Interview", 22, 800) + t(912, 556, "10:30 · Online", 18, 500, SLATE)
    b += avatar(924, 616, 22, "#CBD5E1") + line(960, 604, 130, 12, "#CBD5E1") + line(960, 626, 90, 10)
    return svg(1200, 800, b)


def profiles():
    b = card(90, 90, 640, 620)
    b += avatar(190, 200, 56) + line(278, 168, 260, 22, "#CBD5E1") + line(278, 206, 180, 14) + line(278, 232, 220, 14)
    b += t(130, 330, "SKILLS", 17, 700, SLATE) + chips(130, 350, [("React", GREEN), ("TypeScript", GREEN), ("Node.js", GREEN), ("Figma", GREEN), ("SQL", GREEN)], maxw=560)
    b += t(130, 480, "LINKS", 17, 700, SLATE)
    for i, n in enumerate(["GitHub", "Portfolio"]):
        x = 130 + i * 250
        b += f'<rect x="{x}" y="500" width="226" height="64" rx="16" fill="{SKY}"/><circle cx="{x+36}" cy="532" r="14" fill="url(#g)"/>' + t(x + 66, 540, n, 21, 700, NAVY)
    b += t(130, 620, "EXPERIENCE", 17, 700, SLATE)
    b += f'<path d="M142 648 V690" stroke="{BLUE}" stroke-width="4"/><circle cx="142" cy="646" r="9" fill="{BLUE}"/>' + line(170, 640, 300, 14, "#CBD5E1") + line(170, 664, 220, 11)
    b += card(780, 150, 360, 220)
    b += t(812, 206, "Interview practice", 21, 800) + t(812, 236, "Latest session", 16, 500, SLATE) + t(812, 312, "4 / 5", 54, 800, INK)
    for i in range(5):
        b += f'<rect x="{812 + i * 56}" y="334" width="46" height="12" rx="6" fill="{BLUE if i < 4 else LINE}"/>'
    b += card(780, 410, 360, 240)
    b += t(812, 466, "Match with this job", 21, 800) + gauge(912, 560, 50, 84, "84", size=34, sub="")
    return svg(1200, 800, b)


def workflow():
    steps = [("Create your profile", "Sign up as a job seeker or a company"), ("Post or find a job", "Companies publish, seekers browse"),
             ("Match and score", "Skills compared with the job, with reasons"), ("Practise and review", "Interview practice and ranked applicants"),
             ("Interview and decide", "People make every hiring decision")]
    b = f'<path d="M150 190 V1010" stroke="url(#g)" stroke-width="6" stroke-dasharray="2 14" stroke-linecap="round" opacity="0.6"/>'
    for i, (a, d) in enumerate(steps):
        y = 130 + i * 205
        b += card(230, y, 560, 150, 28)
        b += f'<circle cx="150" cy="{y+75}" r="42" fill="url(#g)" filter="url(#s)"/>' + t(150, y + 92, str(i + 1), 40, 800, "#fff", "middle")
        b += t(262, y + 66, a, 28, 800) + t(262, y + 104, d, 19, 500, SLATE)
    return svg(900, 1200, b)


def cta():
    b = card(160, 90, 470, 320, 28)
    b += f'<rect x="196" y="126" width="64" height="64" rx="16" fill="url(#g)"/>' + t(280, 156, "Backend Developer", 26, 800) + t(280, 186, "Colombo · Full time", 18, 500, SLATE)
    b += chips(196, 226, [("Python", GREEN), ("SQL", GREEN), ("Docker", GREEN)], maxw=400)
    b += f'<rect x="196" y="330" width="170" height="52" rx="26" fill="url(#g)"/>' + t(281, 364, "Apply now", 21, 700, "#fff", "middle")
    b += card(700, 150, 330, 250, 28)
    b += t(730, 210, "Your match", 20, 700, SLATE) + t(730, 300, "92%", 78, 800, NAVY) + f'<rect x="730" y="326" width="260" height="14" rx="7" fill="{LINE}"/><rect x="730" y="326" width="240" height="14" rx="7" fill="url(#g)"/>'
    b += check(1010, 130, 34)
    return svg(1200, 500, b)


FILES = {"matching": matching, "interview": interview, "skill-gap": skill_gap, "screening": screening,
         "dashboard": dashboard, "profiles": profiles, "workflow": workflow, "cta": cta}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "illustrations")
    os.makedirs(out, exist_ok=True)
    for name, fn in FILES.items():
        with open(os.path.join(out, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(fn())
    print("wrote", len(FILES), "illustrations to", os.path.abspath(out))
