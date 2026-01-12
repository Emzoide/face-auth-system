import sys
import os

# Add current directory to path so api imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.services.db_service import get_db_session
from api.models.db_models import Usuario
from api.services.auth_service import get_password_hash

def seed():
    print("Checking for admin user...")
    try:
        with get_db_session() as db:
            existing = db.query(Usuario).filter(Usuario.username == "admin").first()
            if existing:
                print("✅ Admin user already exists.")
                return

            print("Creating admin user...")
            user = Usuario(
                username="admin",
                password_hash=get_password_hash("admin123"),
                nombre_completo="Administrador Sistema",
                rol="ADMIN",
                activo=True
            )
            db.add(user)
            db.commit()
            print("✅ Admin user created successfully.")
            print("User: admin")
            print("Pass: admin123")
    except Exception as e:
        print(f"❌ Error seeding admin: {e}")

if __name__ == "__main__":
    seed()
