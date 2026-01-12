"""
Database setup script - creates the face_auth database and tables.
FIXED: Imports psycopg2_utf8_fix to prevent UnicodeDecodeError on Windows
"""
import sys
import os

# CRITICAL: Import UTF-8 fix BEFORE any database operations
import api.psycopg2_utf8_fix  # noqa: F401

from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError, OperationalError

def create_database():
    """Create the face_auth database if it doesn't exist."""
    # Connect to PostgreSQL with user's credentials
    # Using chatbot_db as the connection database (already exists)
    default_url = 'postgresql://Enrique:Enrique123@localhost:5432/chatbot_db?client_encoding=utf8'
    
    print("Attempting to create database...")
    print(f"Connecting to: postgresql://Enrique:***@localhost:5432/chatbot_db")
    print(f"PGCLIENTENCODING: {os.environ.get('PGCLIENTENCODING', 'not set')}")
    
    try:
        # Create engine with UTF-8 encoding
        engine = create_engine(
            default_url,
            isolation_level='AUTOCOMMIT',
            connect_args={'client_encoding': 'utf8'}
        )
        
        with engine.connect() as conn:
            # Check if face_auth database exists
            result = conn.execute(text(
                "SELECT 1 FROM pg_database WHERE datname='face_auth'"
            ))
            exists = result.fetchone()
            
            if exists:
                print("[OK] Database 'face_auth' already exists")
            else:
                # Create face_auth database
                conn.execute(text("CREATE DATABASE face_auth"))
                print("[OK] Database 'face_auth' created successfully")
        
        engine.dispose()
        return True
        
    except OperationalError as e:
        print(f"[FAILED] Connection error:")
        print(f"  {str(e)}")
        print("\nPossible issues:")
        print("  1. PostgreSQL is not running")
        print("  2. Wrong username/password (default: postgres/postgres)")
        print("  3. PostgreSQL not configured to accept local connections")
        return False
    except UnicodeDecodeError as e:
        print(f"[FAILED] UnicodeDecodeError:")
        print(f"  {str(e)}")
        print("\nThis error occurs when psycopg2 encounters non-UTF-8 characters")
        print("in Windows environment variables or PostgreSQL configuration.")
        return False
    except Exception as e:
        print(f"[FAILED] Error: {type(e).__name__}")
        print(f"  {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def create_tables():
    """Create tables using SQLAlchemy models."""
    print("\nCreating tables...")
    
    try:
        from api.services.db_service import init_database
        init_database()
        print("[OK] Tables created successfully")
        return True
    except Exception as e:
        print(f"[FAILED] Error creating tables: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Face Authentication System - Database Setup")
    print("=" * 60)
    print()
    
    # Step 1: Create database
    if not create_database():
        print("\n[FAILED] Database creation failed")
        sys.exit(1)
    
    # Step 2: Create tables
    if not create_tables():
        print("\n[FAILED] Table creation failed")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("[OK] Database setup completed successfully!")
    print("=" * 60)
    
    # Test connection
    print("\nTesting connection...")
    from api.services.db_service import check_database_connection
    if check_database_connection():
        print("[OK] Database connection test: SUCCESS")
    else:
        print("[FAILED] Database connection test: FAILED")
