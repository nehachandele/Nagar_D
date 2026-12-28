import sqlite3

conn = sqlite3.connect('nagar_drishti.db')
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [r[0] for r in cur.fetchall()]
print("Tables in nagar_drishti.db:", tables)

for t in tables:
    cur.execute(f"SELECT count(*) FROM {t};")
    cnt = cur.fetchone()[0]
    print(f"  {t}: {cnt} rows")

cur.execute("SELECT id, email, full_name, role FROM users LIMIT 5;")
print("\nUsers sample:")
for u in cur.fetchall():
    print(" ", u)

cur.execute("SELECT id, title, category, status, priority_score FROM complaints LIMIT 5;")
print("\nComplaints sample:")
for c in cur.fetchall():
    print(" ", c)
