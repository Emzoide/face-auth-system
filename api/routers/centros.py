from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.services.db_service import get_db
from api.services.auth_service import get_current_active_admin, get_current_user
from api.services import centros_service
from api.models.request_models import CentroCreate, CentroUpdate, CentroResponse, CentroBase
from api.models.db_models import Usuario

router = APIRouter(prefix="/api/centros", tags=["centros"])

@router.get("/", response_model=List[CentroResponse])
def read_centros(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    return centros_service.get_centros(db, skip=skip, limit=limit)

@router.post("/", response_model=CentroResponse, status_code=status.HTTP_201_CREATED)
def create_centro(
    centro: CentroCreate, 
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_admin)
):
    return centros_service.create_centro(db=db, centro=centro)

@router.put("/{centro_id}", response_model=CentroResponse)
def update_centro(
    centro_id: int, 
    centro: CentroUpdate, 
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_admin)
):
    updated = centros_service.update_centro(db, centro_id, centro)
    if updated is None:
        raise HTTPException(status_code=404, detail="Centro not found")
    return updated

@router.delete("/{centro_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_centro(
    centro_id: int, 
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_admin)
):
    success = centros_service.delete_centro(db, centro_id)
    if not success:
        raise HTTPException(status_code=404, detail="Centro not found")
    return None
