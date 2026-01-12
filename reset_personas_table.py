import sys
import os
from sqlalchemy import create_engine, text

sys.path.insert(0, os.getcwd())

DATABASE_URL = 'postgresql://face_auth_user:FaceAuth2024!@localhost:5432/face_auth'
engine = create_engine(DATABASE_URL)

print("Dropping personas table to force recreation with JSON type...")
try:
    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS personas CASCADE"))
        conn.commit()
    print("Dropped.")
except Exception as e:
    print(f"Error dropping: {e}")
