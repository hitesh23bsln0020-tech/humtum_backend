import pymysql

conn = pymysql.connect(
    host="127.0.0.1",
    user="root",
    password="",
    database="matrimonial_db",
    port=3306,
)
cur = conn.cursor()

cur.execute("SHOW COLUMNS FROM profiles LIKE 'profile_code'")
print(f"profile_code_column={cur.fetchall()}")

cur.execute("SHOW COLUMNS FROM profiles LIKE 'uuid'")
print(f"uuid_column={cur.fetchall()}")

cur.close()
conn.close()
