"""Check if embedding column exists and add it if not"""
from api.services.db_service import engine
from sqlalchemy import text

with engine.connect() as conn:
    # Check if embedding column exists
    result = conn.execute(text("""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = 'personas' AND column_name = 'embedding'
    """))
    rows = list(result)
    
    if not rows:
        print("embedding column DOES NOT EXIST!")
        print("Adding embedding column...")
        conn.execute(text("ALTER TABLE personas ADD COLUMN embedding JSON"))
        conn.commit()
        print("embedding column added successfully!")
    else:
        print("embedding column exists")
    
    # Also check imagen column
    result = conn.execute(text("""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = 'personas' AND column_name = 'imagen'
    """))
    rows = list(result)
    
    if not rows:
        print("imagen column DOES NOT EXIST!")
        print("Adding imagen column...")
        conn.execute(text("ALTER TABLE personas ADD COLUMN imagen BYTEA"))
        conn.commit()
        print("imagen column added successfully!")
    else:
        print("imagen column exists")
