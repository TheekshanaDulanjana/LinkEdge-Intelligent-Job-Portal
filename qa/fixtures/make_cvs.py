"""Generate two synthetic CV PDFs for the end-to-end tests (no real person's data).
Run: backend\\ats-service\\venv\\Scripts\\python.exe qa\\fixtures\\make_cvs.py
"""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parent

CVS = {
    "cv_strong.pdf": [
        "Test Candidate Strong", "strong@example.test", "",
        "SKILLS", "Python, SQL, Docker, Git, PostgreSQL, REST API, FastAPI, Linux", "",
        "EXPERIENCE",
        "Backend Developer | Nimbus Labs | Jan 2021 - Dec 2024",
        "- Built REST API services in Python and FastAPI backed by PostgreSQL.",
        "- Containerised services with Docker and automated builds with Git workflows.", "",
        "EDUCATION", "BSc (Hons) in Information Technology, Sample University, 2020",
    ],
    "cv_weak.pdf": [
        "Test Candidate Weak", "weak@example.test", "",
        "SKILLS", "HTML, CSS, Photoshop", "",
        "EXPERIENCE",
        "Sales Assistant | Corner Shop | Jan 2024 - Aug 2024",
        "- Helped customers and arranged shelves.", "",
        "EDUCATION", "Diploma in Hospitality, Sample College, 2023",
    ],
}

for name, lines in CVS.items():
    c = canvas.Canvas(str(OUT / name), pagesize=A4)
    y = 800
    for line in lines:
        c.drawString(60, y, line)
        y -= 18
    c.save()
    print("wrote", name)
