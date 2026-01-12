import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from api.services.db_service import get_db_session
from api.models.db_models import Usuario

def check():
    try:
        with get_db_session() as db:
            existing = db.query(Usuario).filter(Usuario.username == "admin").first()
            if existing:
                print("USER_STATUS: EXISTS")
            else:
                print("USER_STATUS: MISSING")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    check()
