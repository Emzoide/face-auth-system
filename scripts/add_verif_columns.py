import sqlite3
import os

DB_PATH = "face_auth.db"  # Assuming standard SQLite path in root

def add_columns():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Add pad_detalles column
        try:
            cursor.execute("ALTER TABLE verificaciones ADD COLUMN pad_detalles JSON")
            print("Added column: pad_detalles")
        except sqlite3.OperationalError as e:
            print(f"Column pad_detalles might already exist: {e}")

        # Add imagen_prueba column
        try:
            cursor.execute("ALTER TABLE verificaciones ADD COLUMN imagen_prueba BLOB")
            print("Added column: imagen_prueba")
        except sqlite3.OperationalError as e:
            print(f"Column imagen_prueba might already exist: {e}")

        conn.commit()
        print("Database migration completed successfully.")
    except Exception as e:
        print(f"Error during migration: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    add_columns()
