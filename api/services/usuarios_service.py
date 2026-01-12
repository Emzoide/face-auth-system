from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from api.models.db_models import Usuario
from api.models.request_models import UsuarioCreate, UsuarioUpdate
from api.services.auth_service import get_password_hash

def get_user(db: Session, user_id: int) -> Optional[Usuario]:
    return db.query(Usuario).filter(Usuario.id == user_id).first()

def get_user_by_username(db: Session, username: str) -> Optional[Usuario]:
    return db.query(Usuario).filter(Usuario.username == username).first()

def get_users(db: Session, skip: int = 0, limit: int = 100) -> List[Usuario]:
    return db.query(Usuario).offset(skip).limit(limit).all()

def create_user(db: Session, user: UsuarioCreate) -> Usuario:
    hashed_password = get_password_hash(user.password)
    db_user = Usuario(
        username=user.username,
        password_hash=hashed_password,
        nombre_completo=user.nombre_completo,
        rol=user.rol,
        centro_id=user.centro_id,
        created_at=datetime.utcnow()
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user(db: Session, user_id: int, user_update: UsuarioUpdate) -> Optional[Usuario]:
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    update_data = user_update.dict(exclude_unset=True)
    if "password" in update_data:
        update_data["password_hash"] = get_password_hash(update_data.pop("password"))
        
    for key, value in update_data.items():
        setattr(db_user, key, value)
    
    db.commit()
    db.refresh(db_user)
    return db_user

def delete_user(db: Session, user_id: int) -> bool:
    # Soft delete (deactivate)
    db_user = get_user(db, user_id)
    if not db_user:
        return False
        
    db_user.activo = False
    db.commit()
    return True
