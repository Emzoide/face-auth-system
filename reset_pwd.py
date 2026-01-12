from api.services.db_service import get_db_session
from api.services.auth_service import get_password_hash
from api.models.db_models import Usuario

with get_db_session() as db:
    user = db.query(Usuario).filter(Usuario.username == "admin").first()
    if user:
        user.password_hash = get_password_hash("admin123")
        print("Password reset to admin123")
    else:
        print("Admin user not found")
