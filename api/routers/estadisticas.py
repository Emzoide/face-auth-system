"""
Statistics Router
Endpoints for center, user, and global statistics.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from api.services.db_service import get_db
from api.services.auth_service import get_current_user
from api.services import stats_service
from api.models.db_models import Usuario

router = APIRouter(prefix="/api/estadisticas", tags=["estadisticas"])


@router.get("/centro/{centro_id}")
def get_centro_statistics(
    centro_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Get comprehensive statistics for a specific voting center.
    
    Includes: voter participation, verification rates, operator rankings,
    hourly distribution, and PAD attack detection stats.
    """
    # Check permissions
    if current_user.rol == "OPERADOR" and current_user.centro_id != centro_id:
        raise HTTPException(status_code=403, detail="No access to this center's statistics")
    
    stats = stats_service.get_centro_stats(db, centro_id)
    if stats is None:
        raise HTTPException(status_code=404, detail="Centro not found")
    
    return stats


@router.get("/usuario/{usuario_id}")
def get_usuario_statistics(
    usuario_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Get comprehensive statistics for a specific user/operator.
    
    Includes: verification counts, precision rate, average times,
    and daily history for the last 7 days.
    """
    # Check permissions - operators can only see their own stats
    if current_user.rol == "OPERADOR" and current_user.id != usuario_id:
        raise HTTPException(status_code=403, detail="No access to this user's statistics")
    
    stats = stats_service.get_usuario_stats(db, usuario_id)
    if stats is None:
        raise HTTPException(status_code=404, detail="Usuario not found")
    
    return stats


@router.get("/global")
def get_global_statistics(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Get global system statistics.
    
    Only available for ADMIN and SUPERVISOR roles.
    Includes: total counts, participation rates, and today's metrics.
    """
    if current_user.rol not in ["ADMIN", "SUPERVISOR"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    return stats_service.get_global_stats(db)


@router.get("/mi-rendimiento")
def get_my_statistics(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Get the current user's own statistics.
    """
    return stats_service.get_usuario_stats(db, current_user.id)
