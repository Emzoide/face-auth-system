import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.services.db_service import get_db_session
from api.models.db_models import Usuario
from api.services.auth_service import get_password_hash

def create_test_users():
    print("Creating test users...")
    try:
        with get_db_session() as db:
            # Create OPERADOR user
            operador = db.query(Usuario).filter(Usuario.username == "operador1").first()
            if not operador:
                operador = Usuario(
                    username="operador1",
                    password_hash=get_password_hash("test123"),
                    nombre_completo="Operador de Mesa 1",
                    rol="OPERADOR",
                    activo=True
                )
                db.add(operador)
                print("✅ Created OPERADOR user: operador1 / test123")
            else:
                print("ℹ️  OPERADOR user already exists")
            
            # Create SUPERVISOR user
            supervisor = db.query(Usuario).filter(Usuario.username == "supervisor1").first()
            if not supervisor:
                supervisor = Usuario(
                    username="supervisor1",
                    password_hash=get_password_hash("test123"),
                    nombre_completo="Supervisor Electoral 1",
                    rol="SUPERVISOR",
                    activo=True
                )
                db.add(supervisor)
                print("✅ Created SUPERVISOR user: supervisor1 / test123")
            else:
                print("ℹ️  SUPERVISOR user already exists")
            
            db.commit()
            print("\n✅ All test users ready!")
            print("\nTest Credentials:")
            print("  ADMIN:      admin / admin123")
            print("  SUPERVISOR: supervisor1 / test123")
            print("  OPERADOR:   operador1 / test123")
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    create_test_users()
