import random

import pymysql


def gen_code(used: set[str]) -> str:
    while True:
        code = f"HT{random.randint(100000, 999999)}"
        if code not in used:
            used.add(code)
            return code


conn = pymysql.connect(
    host="127.0.0.1",
    user="root",
    password="",
    database="matrimonial_db",
    port=3306,
    autocommit=True,
)
cur = conn.cursor()

cur.execute("ALTER TABLE profiles ADD COLUMN IF NOT EXISTS uuid VARCHAR(8) NULL")

used = set()

cur.execute("SELECT uuid FROM profiles WHERE uuid IS NOT NULL AND uuid <> ''")
used.update(row[0] for row in cur.fetchall())

cur.execute("SELECT id, uuid FROM profiles")
rows = cur.fetchall()

for profile_id, uuid_code in rows:
    if not uuid_code:
        uuid_code = gen_code(used)
        cur.execute(
            "UPDATE profiles SET uuid=%s WHERE id=%s",
            (uuid_code, profile_id),
        )

cur.execute("SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema=%s AND table_name='profiles' AND index_name='ux_profiles_uuid'", ("matrimonial_db",))
index_exists = cur.fetchone()[0]
if index_exists == 0:
    cur.execute("CREATE UNIQUE INDEX ux_profiles_uuid ON profiles(uuid)")

cur.execute("SELECT COUNT(*) FROM profiles WHERE uuid IS NULL OR uuid = ''")
missing_uuid = cur.fetchone()[0]
cur.execute("SELECT id, uuid FROM profiles ORDER BY id DESC LIMIT 5")
latest = cur.fetchall()

print(f"missing_uuid={missing_uuid}")
print(f"latest={latest}")

cur.close()
conn.close()
