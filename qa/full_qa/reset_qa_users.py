"""Re-activates the seeded qa.* users in the QA database (state left over from an interrupted run). Refuses non-QA DBs."""
import os, psycopg2
u = os.environ["QA_DB_URL"].split("?")[0]; assert u.endswith("/jobportal_qa"), "refusing: not the QA database"
c = psycopg2.connect(u); c.autocommit = True; k = c.cursor()
k.execute("UPDATE \"User\" SET status='ACTIVE' WHERE email LIKE 'qa.%'"); print("reset", k.rowcount)
