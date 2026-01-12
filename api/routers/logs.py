"""
Logs Router
Endpoints for audit log access.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime, timedelta
from pydantic import BaseModel

from api.services.db_service import get_db
from api.services.auth_service import get_current_user, get_current_active_admin
from api.models.db_models import LogAuditoria, Usuario, CentroVotacion

router = APIRouter(prefix="/api/logs", tags=["logs"])


class LogEntry(BaseModel):
    id: int
    timestamp: datetime
    nivel: str
    tipo_evento: str
    descripcion: str
    usuario_nombre: Optional[str]
    centro_nombre: Optional[str]
    ip_origen: Optional[str]
    datos_json: Optional[dict]
    
    class Config:
        from_attributes = True


class LogsResponse(BaseModel):
    total: int
    pagina: int
    por_pagina: int
    datos: List[LogEntry]


@router.get("/auditoria", response_model=LogsResponse)
def get_logs(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_admin),
    # Pagination
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(50, ge=1, le=200),
    # Filters
    nivel: Optional[str] = None,
    tipo_evento: Optional[str] = None,
    centro_id: Optional[int] = None,
    usuario_id: Optional[int] = None,
    fecha_desde: Optional[datetime] = None,
    fecha_hasta: Optional[datetime] = None
):
    """
    Get audit logs with filtering.
    
    Admin only endpoint.
    """
    query = db.query(LogAuditoria)
    
    # Apply filters
    if nivel:
        query = query.filter(LogAuditoria.nivel == nivel)
    if tipo_evento:
        query = query.filter(LogAuditoria.tipo_evento == tipo_evento)
    if centro_id:
        query = query.filter(LogAuditoria.centro_id == centro_id)
    if usuario_id:
        query = query.filter(LogAuditoria.usuario_id == usuario_id)
    if fecha_desde:
        query = query.filter(LogAuditoria.timestamp >= fecha_desde)
    if fecha_hasta:
        query = query.filter(LogAuditoria.timestamp <= fecha_hasta)
    
    # Get total
    total = query.count()
    
    # Paginate
    offset = (pagina - 1) * por_pagina
    logs = query.order_by(LogAuditoria.timestamp.desc())\
        .offset(offset)\
        .limit(por_pagina)\
        .all()
    
    # Build response
    datos = []
    for log in logs:
        usuario_nombre = None
        if log.usuario_id:
            usuario = db.query(Usuario).filter(Usuario.id == log.usuario_id).first()
            usuario_nombre = usuario.nombre_completo if usuario else None
        
        centro_nombre = None
        if log.centro_id:
            centro = db.query(CentroVotacion).filter(CentroVotacion.id == log.centro_id).first()
            centro_nombre = centro.nombre if centro else None
        
        datos.append(LogEntry(
            id=log.id,
            timestamp=log.timestamp,
            nivel=log.nivel,
            tipo_evento=log.tipo_evento,
            descripcion=log.descripcion,
            usuario_nombre=usuario_nombre,
            centro_nombre=centro_nombre,
            ip_origen=log.ip_origen,
            datos_json=log.datos_json
        ))
    
    return LogsResponse(
        total=total,
        pagina=pagina,
        por_pagina=por_pagina,
        datos=datos
    )


@router.get("/tipos-evento")
def get_event_types(
    current_user: Usuario = Depends(get_current_active_admin)
):
    """
    Get list of available event types for filtering.
    """
    return {
        "tipos": [
            {"codigo": "LOGIN_SUCCESS", "descripcion": "Inicio de sesión exitoso"},
            {"codigo": "LOGIN_FAILED", "descripcion": "Intento de login fallido"},
            {"codigo": "LOGOUT", "descripcion": "Cierre de sesión"},
            {"codigo": "VERIFICACION_ACCEPT", "descripcion": "Verificación aprobada"},
            {"codigo": "VERIFICACION_REJECT", "descripcion": "Verificación rechazada"},
            {"codigo": "PAD_ATTACK", "descripcion": "Ataque de presentación detectado"},
            {"codigo": "PERSONA_REGISTRADA", "descripcion": "Nueva persona registrada"},
            {"codigo": "VOTANTE_MARCADO", "descripcion": "Votante marcó su voto"},
            {"codigo": "ERROR_SISTEMA", "descripcion": "Error del sistema"}
        ],
        "niveles": ["INFO", "WARNING", "ERROR", "CRITICAL"]
    }


@router.get("/alertas-recientes")
def get_alertas_recientes(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
    limite: int = Query(10, ge=1, le=50)
):
    """
    Get recent warning/critical alerts.
    
    Available for ADMIN and SUPERVISOR.
    """
    if current_user.rol not in ["ADMIN", "SUPERVISOR"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    query = db.query(LogAuditoria).filter(
        LogAuditoria.nivel.in_(["WARNING", "ERROR", "CRITICAL"])
    )
    
    # Filter by center for supervisors
    if current_user.rol == "SUPERVISOR" and current_user.centro_id:
        query = query.filter(LogAuditoria.centro_id == current_user.centro_id)
    
    logs = query.order_by(LogAuditoria.timestamp.desc())\
        .limit(limite)\
        .all()
    
    return [
        {
            "id": log.id,
            "timestamp": log.timestamp,
            "nivel": log.nivel,
            "tipo": log.tipo_evento,
            "descripcion": log.descripcion
        }
        for log in logs
    ]
