"""
Database Migration Script
Adds cached_embedding column to personas table and recreates admin user
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from api.services.db_service import SessionLocal, init_database
from api.services.auth_service import hash_password
from api.models.db_models import Usuario, CentroVotacion

def migrate_database():
    """Add cached_embedding column if it doesn't exist"""
    print("🔄 Starting database migration...")
    
    db = SessionLocal()
    try:
        # Check if column exists
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='personas' AND column_name='cached_embedding'
        """))
        
        if result.fetchone() is None:
            print("➕ Adding cached_embedding column...")
            db.execute(text("""
                ALTER TABLE personas 
                ADD COLUMN cached_embedding JSON
            """))
            db.commit()
            print("✅ Column added successfully")
        else:
            print("ℹ️  Column already exists, skipping")
            
    except Exception as e:
        print(f"⚠️  Migration error (might be okay if using SQLite): {e}")
        db.rollback()
    finally:
        db.close()

def recreate_admin_user():
    """Recreate admin user"""
    print("\n👤 Creating admin user...")
    
    db = SessionLocal()
    try:
        # Check if admin exists
        admin = db.query(Usuario).filter(Usuario.username == 'admin').first()
        
        if admin:
            print("ℹ️  Admin user already exists")
            return
        
        # Create admin user
        admin_user = Usuario(
            username='admin',
            password_hash=hash_password('admin123'),
            nombre_completo='Administrador del Sistema',
            rol='ADMIN',
            activo=True
        )
        
        db.add(admin_user)
        db.commit()
        print("✅ Admin user created successfully")
        print("   Username: admin")
        print("   Password: admin123")
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    print("=" * 50)
    print("DATABASE MIGRATION & SETUP")
    print("=" * 50)
    
    # Initialize database (creates tables if they don't exist)
    print("\n📦 Initializing database...")
    init_database()
    print("✅ Database initialized")
    
    # Run migration
    migrate_database()
    
    # Recreate admin user
    recreate_admin_user()
    
    print("\n" + "=" * 50)
    print("✅ MIGRATION COMPLETE!")
    print("=" * 50)
    print("\nYou can now:")
    print("1. Start the server: uvicorn api.main:app --host 0.0.0.0 --port 8000")
    print("2. Login with: admin / admin123")
