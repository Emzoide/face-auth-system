"""Recreate ALL tables from scratch"""
from api.services.db_service import engine, Base
from api.models.db_models import Persona, Verificacion, Usuario, CentroVotacion
from sqlalchemy import text

print("Dropping all tables...")
with engine.connect() as conn:
    conn.execute(text("DROP TABLE IF EXISTS verificaciones CASCADE"))
    conn.execute(text("DROP TABLE IF EXISTS personas CASCADE"))
    conn.commit()

print("Creating all tables with correct schema...")
Base.metadata.create_all(bind=engine)
print("Done!")

# Verify
with engine.connect() as conn:
    for table in ['personas', 'verificaciones']:
        result = conn.execute(text(f"""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = '{table}'
            ORDER BY ordinal_position
        """))
        print(f"\n{table.upper()} columns:")
        for row in result:
            print(f"  - {row[0]}")
