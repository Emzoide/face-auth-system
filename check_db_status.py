"""
Check PostgreSQL databases and user permissions
"""
import sys
import api.psycopg2_utf8_fix  # noqa: F401

from sqlalchemy import create_engine, text

# Try to connect to postgres database to list all databases
postgres_url = 'postgresql://face_auth_user:FaceAuth2024!@localhost:5432/postgres'

print("Checking PostgreSQL setup...")
print("=" * 60)

try:
    engine = create_engine(postgres_url, connect_args={'client_encoding': 'utf8'})
    
    with engine.connect() as conn:
        # List all databases
        result = conn.execute(text(
            "SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY datname"
        ))
        databases = [row[0] for row in result]
        
        print("\nDatabases found:")
        for db in databases:
            marker = " <-- TARGET" if db == "face_auth" else ""
            print(f"  - {db}{marker}")
        
        # Check if face_auth exists
        if "face_auth" in databases:
            print("\n[OK] Database 'face_auth' exists!")
        else:
            print("\n[MISSING] Database 'face_auth' does NOT exist")
            print("\nTo create it, run in psql or pgAdmin:")
            print("  CREATE DATABASE face_auth OWNER face_auth_user;")
        
        # Check user permissions
        result = conn.execute(text(
            "SELECT usename, usecreatedb, usesuper FROM pg_user WHERE usename = 'face_auth_user'"
        ))
        user_info = result.fetchone()
        
        if user_info:
            print(f"\n[OK] User 'face_auth_user' exists")
            print(f"  - Can create databases: {user_info[1]}")
            print(f"  - Is superuser: {user_info[2]}")
        else:
            print("\n[MISSING] User 'face_auth_user' does NOT exist")
    
    engine.dispose()
    
except Exception as e:
    print(f"\n[ERROR] {type(e).__name__}: {e}")
    print("\nPossible issues:")
    print("  1. User 'face_auth_user' doesn't exist")
    print("  2. Password is incorrect")
    print("  3. User doesn't have CONNECT permission to postgres database")
    sys.exit(1)

print("\n" + "=" * 60)
