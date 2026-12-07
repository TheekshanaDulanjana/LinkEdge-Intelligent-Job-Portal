import json, requests, sys
sys.path.insert(0, "qa/full_qa")
from harness import *
SK = {"X-Service-Key": KEY}
JOB = dict(job_id="j1", job_title="Backend Developer", job_description="Build REST APIs.", job_requirements="Required skills: Python, SQL, Docker, Git. 3+ years of backend development experience. Bachelor's degree in IT.")
cv = "Nimal\nSKILLS\nPython, SQL, Docker, Git\nEXPERIENCE\nBackend Developer, Acme (2020 - 2024)\n- Built Python APIs\nEDUCATION\nBSc IT 2020"
r = requests.post(f"{ATS}/ats/analyze-candidate", headers=SK, json={**JOB, "candidate_id": "c1", "cv_text": cv}); print("ATS", r.status_code, json.dumps(r.json())[:900])
r = requests.post("http://localhost:13001/api/v1/admin/auth/login", json={"email": "qa.admin@example.test", "password": PWD}); print("ADMIN", r.status_code, r.text[:200])
r = requests.post(f"{AI}/generate-rejection-message", headers=SK, json={}); print("AIREJ", r.status_code, r.text[:200])
r = requests.post(f"{AI}/analyze", json={}); print("AIANALYZE", r.status_code, r.text[:120])
t = token_of(requests.post(f"{AUTH}/auth/login", json={"email": "qa.company@example.test", "password": PWD}).json())
r = requests.post(f"{APP}/applications/company/calendar/events", headers=hdr(t), json={"title": "x"}); print("CAL", r.status_code, r.text[:400])
r = requests.patch(f"{AUTH}/auth/seeker/profile", headers=hdr(token_of(requests.post(f"{AUTH}/auth/login", json={"email": "qa.strong@example.test", "password": PWD}).json())), data={"fullName": "Nimal Strong"}); print("PROF", r.status_code, r.text[:200])
