import os
import psycopg2
from urllib.parse import urlparse

url = os.environ["DATABASE_URL"]
parsed = urlparse(url)

print("Host:", parsed.hostname)
print("Port:", parsed.port)
print("Database:", parsed.path.lstrip("/"))

conn = psycopg2.connect(url)
cur = conn.cursor()

cur.execute("SELECT current_database(), current_user")
print("Connected database/user:", cur.fetchone())

cur.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
print("Vector extension:", cur.fetchone())

cur.execute("""
    SELECT count(*)
    FROM information_schema.tables
    WHERE table_schema = 'public'
    AND table_type = 'BASE TABLE'
""")
print("Public tables:", cur.fetchone()[0])

cur.close()
conn.close()

print("SUPABASE CONNECTION CHECK PASSED")
