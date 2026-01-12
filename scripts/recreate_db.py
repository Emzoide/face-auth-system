"""
Simple Database Recreation Script
Drops and recreates all tables with the new schema
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from api.models.db_models import Base, Usuario, CentroVotacion
from api.services.db_service import DATABASE_URL
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def recreate_database():
    """Drop all tables and recreate with new schema"""
    print("=" * 50)
    print("DATABASE RECREATION")
    print("=" * 50)
    
    engine = create_engine(DATABASE_URL)
    
    print("\n🗑️  Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    print("✅ Tables dropped")
    
    print("\n📦 Creating tables with new schema...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tables created")
    
    # Create admin user
    print("\n👤 Creating admin user...")
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        admin = Usuario(
            username='admin',
            password_hash=pwd_context.hash('admin123'),
            nombre_completo='Administrador del Sistema',
            rol='ADMIN',
            activo=True
        )
        session.add(admin)
        session.commit()
        print("✅ Admin user created")
        print("   Username: admin")
        print("   Password: admin123")
    except Exception as e:
        print(f"❌ Error: {e}")
        session.rollback()
    finally:
        session.close()
    
    print("\n" + "=" * 50)
    print("✅ DATABASE READY!")
    print("=" * 50)

if __name__ == "__main__":
    recreate_database()
