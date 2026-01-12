"""
Historial Router
Endpoints for verification history with advanced filtering.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from pydantic import BaseModel

from api.services.db_service import get_db
from api.services.auth_service import get_current_user
from api.models.db_models import Verificacion, Usuario, CentroVotacion

router = APIRouter(prefix="/api/verificaciones", tags=["historial"])


class VerificacionDetalle(BaseModel):
    id: int
    timestamp: datetime
    dni: str
    decision: str
    similarity: float
    pad_result: str
    pad_score: Optional[float]
    pad_detalles: Optional[Dict[str, Any]]
    tiempo_procesamiento_ms: Optional[int]
    motivo_rechazo: Optional[str]
    operador_nombre: Optional[str]
    centro_nombre: Optional[str]
    ip_cliente: Optional[str]
    dispositivo: Optional[str]
    
    class Config:
        from_attributes = True


class HistorialResponse(BaseModel):
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int
    datos: List[VerificacionDetalle]


@router.get("/historial", response_model=HistorialResponse)
def get_historial(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
    # Pagination
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(50, ge=1, le=200),
    # Filters
    centro_id: Optional[int] = None,
    usuario_id: Optional[int] = None,
    dni: Optional[str] = None,
    decision: Optional[str] = None,
    fecha_desde: Optional[datetime] = None,
    fecha_hasta: Optional[datetime] = None
):
    """
    Get verification history with advanced filtering.
    
    Supports pagination and filtering by:
    - centro_id: Specific voting center
    - usuario_id: Specific operator
    - dni: Specific person's DNI (partial match)
    - decision: ACCEPT or REJECT
    - fecha_desde/fecha_hasta: Date range
    """
    # Base query
    query = db.query(Verificacion)
    
    # Apply role-based filters
    if current_user.rol == "OPERADOR":
        # Operators can only see their own verifications
        query = query.filter(Verificacion.usuario_id == current_user.id)
    elif current_user.rol == "SUPERVISOR" and current_user.centro_id:
        # Supervisors can only see their center's verifications
        query = query.filter(Verificacion.centro_id == current_user.centro_id)
    
    # Apply optional filters
    if centro_id:
        query = query.filter(Verificacion.centro_id == centro_id)
    if usuario_id:
        query = query.filter(Verificacion.usuario_id == usuario_id)
    if dni:
        query = query.filter(Verificacion.dni.ilike(f"%{dni}%"))
    if decision:
        query = query.filter(Verificacion.decision == decision)
    if fecha_desde:
        query = query.filter(Verificacion.timestamp >= fecha_desde)
    if fecha_hasta:
        query = query.filter(Verificacion.timestamp <= fecha_hasta)
    
    # Get total count
    total = query.count()
    
    # Apply ordering and pagination
    offset = (pagina - 1) * por_pagina
    verificaciones = query.order_by(Verificacion.timestamp.desc())\
        .offset(offset)\
        .limit(por_pagina)\
        .all()
    
    # Build response with joined data
    datos = []
    for v in verificaciones:
        # Get operator name
        operador_nombre = None
        if v.usuario_id:
            operador = db.query(Usuario).filter(Usuario.id == v.usuario_id).first()
            operador_nombre = operador.nombre_completo if operador else None
        
        # Get center name
        centro_nombre = None
        if v.centro_id:
            centro = db.query(CentroVotacion).filter(CentroVotacion.id == v.centro_id).first()
            centro_nombre = centro.nombre if centro else None
        
        datos.append(VerificacionDetalle(
            id=v.id,
            timestamp=v.timestamp,
            dni=v.dni,
            decision=v.decision,
            similarity=v.similarity,
            pad_result=v.pad_result,
            pad_score=v.pad_score,
            pad_detalles=v.pad_detalles,
            tiempo_procesamiento_ms=v.tiempo_procesamiento_ms,
            motivo_rechazo=v.motivo_rechazo,
            operador_nombre=operador_nombre,
            centro_nombre=centro_nombre,
            ip_cliente=v.ip_cliente,
            dispositivo=v.dispositivo
        ))
    
    total_paginas = (total + por_pagina - 1) // por_pagina
    
    return HistorialResponse(
        total=total,
        pagina=pagina,
        por_pagina=por_pagina,
        total_paginas=total_paginas,
        datos=datos
    )


@router.get("/resumen-diario")
def get_resumen_diario(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
    dias: int = Query(7, ge=1, le=30)
):
    """
    Get daily summary for the last N days.
    """
    if current_user.rol not in ["ADMIN", "SUPERVISOR"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    resumen = []
    for i in range(dias):
        day_start = today - timedelta(days=i)
        day_end = day_start + timedelta(days=1)
        
        day_verif = db.query(Verificacion).filter(
            and_(
                Verificacion.timestamp >= day_start,
                Verificacion.timestamp < day_end
            )
        ).all()
        
        total = len(day_verif)
        aceptadas = sum(1 for v in day_verif if v.decision == "ACCEPT")
        rechazadas = total - aceptadas
        ataques = sum(1 for v in day_verif if v.pad_result == "fake")
        
        resumen.append({
            "fecha": day_start.strftime("%Y-%m-%d"),
            "total": total,
            "aceptadas": aceptadas,
            "rechazadas": rechazadas,
            "ataques_pad": ataques,
            "tasa_aceptacion": round((aceptadas / total * 100) if total > 0 else 0, 1)
        })
    
    return resumen[::-1]  # Oldest first
