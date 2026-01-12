from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv

# Load env in the script context
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

# Fallback to the one seen in db_service.py if loading fails or isn't set
DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql://face_auth_user:FaceAuth2024!@localhost:5432/face_auth'
)

print(f"Connecting to: {DATABASE_URL}")

def migrate():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        try:
            # 1. Add pad_detalles (JSON)
            try:
                conn.execute(text("ALTER TABLE verificaciones ADD COLUMN pad_detalles JSONB;"))
                print("Added column: pad_detalles (JSONB)")
            except Exception as e:
                print(f"Skipped pad_detalles (might exist): {e}")

            # 2. Add imagen_capturada (BYTEA for Postgres)
            try:
                conn.execute(text("ALTER TABLE verificaciones ADD COLUMN imagen_capturada BYTEA;"))
                print("Added column: imagen_capturada (BYTEA)")
            except Exception as e:
                print(f"Skipped imagen_capturada (might exist): {e}")

            conn.commit()
            print("Migration completed successfully.")
        except Exception as e:
            print(f"Migration error: {e}")

if __name__ == "__main__":
    migrate()
