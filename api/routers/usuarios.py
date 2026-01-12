from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.services.db_service import get_db
from api.services.auth_service import get_current_active_admin
from api.services import usuarios_service
from api.models.request_models import UsuarioCreate, UsuarioUpdate, UsuarioResponse
from api.models.db_models import Usuario

router = APIRouter(prefix="/api/usuarios", tags=["usuarios"])

@router.get("/", response_model=List[UsuarioResponse])
def read_users(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_admin)
):
    return usuarios_service.get_users(db, skip=skip, limit=limit)

@router.post("/", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user: UsuarioCreate, 
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_admin)
):
    db_user = usuarios_service.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # Validate centro_id is required for non-admin users
    if user.rol != "ADMIN" and not user.centro_id:
        raise HTTPException(
            status_code=400, 
            detail="Centro de votación es obligatorio para usuarios SUPERVISOR y OPERADOR"
        )
    
    return usuarios_service.create_user(db=db, user=user)

@router.put("/{user_id}", response_model=UsuarioResponse)
def update_user(
    user_id: int, 
    user: UsuarioUpdate, 
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_admin)
):
    updated = usuarios_service.update_user(db, user_id, user)
    if updated is None:
        raise HTTPException(status_code=404, detail="User not found")
    return updated

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int, 
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_admin)
):
    success = usuarios_service.delete_user(db, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return None
