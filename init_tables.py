"""
Simple script to initialize tables in an existing database.
Assumes the face_auth database already exists.
"""
import sys

# CRITICAL: Import UTF-8 fix BEFORE any database operations
import api.psycopg2_utf8_fix  # noqa: F401

print("=" * 60)
print("Face Authentication System - Table Initialization")
print("=" * 60)
print()

try:
    from api.services.db_service import init_database, check_database_connection
    
    print("Testing database connection...")
    if not check_database_connection():
        print("[FAILED] Cannot connect to database 'face_auth'")
        print()
        print("Please create the database first using pgAdmin or psql:")
        print("  CREATE DATABASE face_auth;")
        print()
        print("Or grant CREATE DATABASE permission to user 'Enrique':")
        print("  ALTER USER Enrique CREATEDB;")
        sys.exit(1)
    
    print("[OK] Database connection successful")
    print()
    
    print("Creating tables...")
    init_database()
    print("[OK] Tables created successfully")
    print()
    
    print("=" * 60)
    print("[SUCCESS] Database initialization complete!")
    print("=" * 60)
    
except Exception as e:
    print(f"[FAILED] Error: {type(e).__name__}")
    print(f"  {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
