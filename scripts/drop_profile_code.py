import pymysql

conn = pymysql.connect(
    host="127.0.0.1",
    user="root",
    password="",
    database="matrimonial_db",
    port=3306,
    autocommit=True,
)
cur = conn.cursor()

cur.execute(
    """
    SELECT COUNT(*)
    FROM information_schema.columns
    WHERE table_schema=%s AND table_name=%s AND column_name=%s
    """,
    ("matrimonial_db", "profiles", "profile_code"),
)
exists = cur.fetchone()[0]

if exists:
    cur.execute(
        """
        SELECT DISTINCT index_name
        FROM information_schema.statistics
        WHERE table_schema=%s AND table_name=%s AND column_name=%s
        """,
        ("matrimonial_db", "profiles", "profile_code"),
    )
    index_rows = cur.fetchall()
    for (index_name,) in index_rows:
        if index_name and index_name.upper() != "PRIMARY":
            cur.execute(f"DROP INDEX `{index_name}` ON profiles")
    cur.execute("ALTER TABLE profiles DROP COLUMN profile_code")
    print("profile_code_removed")
else:
    print("profile_code_already_absent")

cur.execute("SELECT id, uuid FROM profiles ORDER BY id DESC LIMIT 5")
print(f"latest_uuid={cur.fetchall()}")

cur.close()
conn.close()
