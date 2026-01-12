from api.services.db_service import engine
from sqlalchemy import text

with engine.connect() as conn:
    result = conn.execute(text("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = 'verificaciones'
        ORDER BY ordinal_position
    """))
    
    with open("verif_schema.txt", "w") as f:
        f.write("VERIFICACIONES TABLE SCHEMA:\n")
        f.write("-" * 60 + "\n")
        for row in result:
            f.write(f"  {row[0]}: {row[1]}\n")
    print("Wrote verif_schema.txt")
