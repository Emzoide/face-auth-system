import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.services.db_service import get_db_session
from api.models.db_models import Usuario
from api.services.auth_service import get_password_hash

def recreate():
    print("Recreating admin user...")
    try:
        with get_db_session() as db:
            # Delete existing admin
            existing = db.query(Usuario).filter(Usuario.username == "admin").first()
            if existing:
                db.delete(existing)
                db.commit()
                print("✅ Deleted old admin user")
            
            # Create fresh admin with new hash
            new_hash = get_password_hash("admin123")
            print(f"New hash: {new_hash[:50]}...")
            
            user = Usuario(
                username="admin",
                password_hash=new_hash,
                nombre_completo="Administrador Sistema",
                rol="ADMIN",
                activo=True
            )
            db.add(user)
            db.commit()
            print("✅ Admin user recreated successfully")
            print("Username: admin")
            print("Password: admin123")
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    recreate()
