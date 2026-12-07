"""Create the isolated QA database (jobportal_qa) if missing. Reads QA_ADMIN_URL."""
import os
import psycopg2

url = os.environ["QA_ADMIN_URL"].split("?")[0]
conn = psycopg2.connect(url)
conn.autocommit = True
cur = conn.cursor()
cur.execute("SELECT 1 FROM pg_database WHERE datname = 'jobportal_qa'")
if cur.fetchone() is None:
    cur.execute("CREATE DATABASE jobportal_qa")
print("qa database ready")
