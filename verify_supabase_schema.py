import os
import psycopg2

conn = psycopg2.connect(os.environ["DATABASE_URL"])
cur = conn.cursor()

cur.execute("""
    SELECT tablename
    FROM pg_tables
    WHERE schemaname = 'public'
    ORDER BY tablename
""")

print("PUBLIC TABLES:")
for row in cur.fetchall():
    print("-", row[0])

cur.execute("""
    SELECT column_name, data_type, udt_name
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'document_chunks'
      AND column_name = 'embedding'
""")

print("\nEMBEDDING COLUMN:", cur.fetchone())

cur.execute("""
    SELECT version_num
    FROM alembic_version
""")
print("ALEMBIC VERSION:", cur.fetchone())

cur.close()
conn.close()
