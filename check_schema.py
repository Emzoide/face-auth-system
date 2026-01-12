"""Check actual database schema for personas table - save to file"""
from api.services.db_service import engine
from sqlalchemy import text

with engine.connect() as conn:
    result = conn.execute(text("""
        SELECT column_name, data_type, is_nullable 
        FROM information_schema.columns 
        WHERE table_name = 'personas'
        ORDER BY ordinal_position
    """))
    
    with open("schema_output.txt", "w") as f:
        f.write("PERSONAS TABLE SCHEMA:\n")
        f.write("-" * 60 + "\n")
        for row in result:
            f.write(f"  {row[0]}: {row[1]} (nullable: {row[2]})\n")
    print("Wrote schema_output.txt")
