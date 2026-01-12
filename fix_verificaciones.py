"""Recreate verificaciones table with correct schema"""
from api.services.db_service import engine, Base
from api.models.db_models import Verificacion
from sqlalchemy import text

# Drop and recreate verificaciones table
with engine.connect() as conn:
    print("Dropping verificaciones table...")
    conn.execute(text("DROP TABLE IF EXISTS verificaciones CASCADE"))
    conn.commit()
    print("Dropped!")

print("Creating verificaciones table with correct schema...")
Base.metadata.create_all(bind=engine, tables=[Verificacion.__table__])
print("Created!")

# Verify
with engine.connect() as conn:
    result = conn.execute(text("""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = 'verificaciones'
        ORDER BY ordinal_position
    """))
    print("\nColumns in verificaciones:")
    for row in result:
        print(f"  - {row[0]}")
