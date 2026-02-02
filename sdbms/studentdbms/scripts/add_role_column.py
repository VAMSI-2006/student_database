import sqlite3

def add_role_column(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'attendant';")
        conn.commit()
        print("Column 'role' added successfully.")
    except sqlite3.OperationalError as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    db_path = "studentdbms/studentdb.db"
    add_role_column(db_path)
