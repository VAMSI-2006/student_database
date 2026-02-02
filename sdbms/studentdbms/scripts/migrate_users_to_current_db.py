import sqlite3

def migrate_users(old_db_path, new_db_path):
    old_conn = sqlite3.connect(old_db_path)
    new_conn = sqlite3.connect(new_db_path)

    old_cursor = old_conn.cursor()
    new_cursor = new_conn.cursor()

    try:
        old_cursor.execute("SELECT username, password_hash, role, created_at, last_login FROM users")
        users = old_cursor.fetchall()

        for user in users:
            username, password_hash, role, created_at, last_login = user
            # Check if user already exists in new DB
            new_cursor.execute("SELECT id FROM users WHERE username=?", (username,))
            if new_cursor.fetchone():
                print(f"User {username} already exists in new DB, skipping.")
                continue
            new_cursor.execute(
                "INSERT INTO users (username, password_hash, role, created_at, last_login) VALUES (?, ?, ?, ?, ?)",
                (username, password_hash, role, created_at, last_login)
            )
            print(f"User {username} migrated.")
        new_conn.commit()
    except Exception as e:
        print(f"Error during migration: {e}")
    finally:
        old_conn.close()
        new_conn.close()

if __name__ == "__main__":
    old_db = "studentdbms/studentdb_fresh.db"  # Old DB used by create_admin.py
    new_db = "studentdbms/studentdb.db"        # Current DB used by app_fixed.py
    migrate_users(old_db, new_db)
