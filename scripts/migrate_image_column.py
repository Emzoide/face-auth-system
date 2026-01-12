from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://face_auth_user:FaceAuth2024!@localhost:5432/face_auth')
engine = create_engine(DATABASE_URL)

def migrate_column():
    with engine.connect() as conn:
        conn.execution_options(isolation_level="AUTOCOMMIT")
        print("Migrating imagen_capturada from BYTEA to VARCHAR...")
        try:
            # First drop the column (or alter type via weird casting, dropping is safer for dev)
            # data loss is acceptable for this dev stage per user context
            conn.execute(text("ALTER TABLE verificaciones DROP COLUMN IF EXISTS imagen_capturada"))
            conn.execute(text("ALTER TABLE verificaciones ADD COLUMN imagen_capturada VARCHAR"))
            print("Migration successful.")
        except Exception as e:
            print(f"Migration failed: {e}")

if __name__ == "__main__":
    migrate_column()
