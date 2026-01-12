from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from api.models.db_models import CentroVotacion
from api.models.request_models import CentroCreate, CentroUpdate

def get_centros(db: Session, skip: int = 0, limit: int = 100) -> List[CentroVotacion]:
    return db.query(CentroVotacion).offset(skip).limit(limit).all()

def get_active_centros(db: Session) -> List[CentroVotacion]:
    return db.query(CentroVotacion).filter(CentroVotacion.activo == True).all()

def get_centro(db: Session, centro_id: int) -> Optional[CentroVotacion]:
    return db.query(CentroVotacion).filter(CentroVotacion.id == centro_id).first()

def create_centro(db: Session, centro: CentroCreate) -> CentroVotacion:
    db_centro = CentroVotacion(
        nombre=centro.nombre,
        direccion=centro.direccion,
        distrito=centro.distrito,
        provincia=centro.provincia,
        departamento=centro.departamento,
        created_at=datetime.utcnow()
    )
    db.add(db_centro)
    db.commit()
    db.refresh(db_centro)
    return db_centro

def update_centro(db: Session, centro_id: int, centro_update: CentroUpdate) -> Optional[CentroVotacion]:
    db_centro = get_centro(db, centro_id)
    if not db_centro:
        return None
    
    update_data = centro_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_centro, key, value)
    
    db.commit()
    db.refresh(db_centro)
    return db_centro

def delete_centro(db: Session, centro_id: int) -> bool:
    # Soft delete
    db_centro = get_centro(db, centro_id)
    if not db_centro:
        return False
        
    db_centro.activo = False
    db.commit()
    return True
