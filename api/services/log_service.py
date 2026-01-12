"""
Log Service Module
Handles audit logging for system events.
"""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from api.models.db_models import LogAuditoria


# Event types constants
class EventType:
    # Authentication
    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILED = "LOGIN_FAILED"
    LOGOUT = "LOGOUT"
    
    # Verification
    VERIFICACION_ACCEPT = "VERIFICACION_ACCEPT"
    VERIFICACION_REJECT = "VERIFICACION_REJECT"
    PAD_ATTACK = "PAD_ATTACK"
    
    # Registration
    PERSONA_REGISTRADA = "PERSONA_REGISTRADA"
    VOTANTE_MARCADO = "VOTANTE_MARCADO"
    
    # Admin
    CENTRO_CREADO = "CENTRO_CREADO"
    USUARIO_CREADO = "USUARIO_CREADO"
    
    # System
    ERROR_SISTEMA = "ERROR_SISTEMA"


class LogLevel:
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


def log_event(
    db: Session,
    tipo_evento: str,
    descripcion: str,
    nivel: str = LogLevel.INFO,
    usuario_id: Optional[int] = None,
    centro_id: Optional[int] = None,
    datos_json: Optional[Dict[str, Any]] = None,
    ip_origen: Optional[str] = None,
    dispositivo: Optional[str] = None
) -> LogAuditoria:
    """
    Create an audit log entry.
    
    Args:
        db: Database session
        tipo_evento: Event type (use EventType constants)
        descripcion: Human-readable description
        nivel: Log level (INFO, WARNING, ERROR, CRITICAL)
        usuario_id: Optional user ID
        centro_id: Optional voting center ID
        datos_json: Optional extra data as dict
        ip_origen: Client IP address
        dispositivo: Client device info
    
    Returns:
        Created LogAuditoria object
    """
    log_entry = LogAuditoria(
        timestamp=datetime.utcnow(),
        nivel=nivel,
        tipo_evento=tipo_evento,
        usuario_id=usuario_id,
        centro_id=centro_id,
        descripcion=descripcion,
        datos_json=datos_json,
        ip_origen=ip_origen,
        dispositivo=dispositivo
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry


def log_login_success(
    db: Session,
    usuario_id: int,
    ip: Optional[str] = None,
    dispositivo: Optional[str] = None
):
    """Log successful login."""
    return log_event(
        db=db,
        tipo_evento=EventType.LOGIN_SUCCESS,
        descripcion=f"Usuario ID {usuario_id} inició sesión exitosamente",
        nivel=LogLevel.INFO,
        usuario_id=usuario_id,
        ip_origen=ip,
        dispositivo=dispositivo
    )


def log_login_failed(
    db: Session,
    username: str,
    reason: str = "Credenciales inválidas",
    ip: Optional[str] = None
):
    """Log failed login attempt."""
    return log_event(
        db=db,
        tipo_evento=EventType.LOGIN_FAILED,
        descripcion=f"Intento de login fallido para '{username}': {reason}",
        nivel=LogLevel.WARNING,
        datos_json={"username": username, "reason": reason},
        ip_origen=ip
    )


def log_verificacion(
    db: Session,
    dni: str,
    decision: str,
    similarity: float,
    pad_result: str,
    usuario_id: Optional[int] = None,
    centro_id: Optional[int] = None,
    tiempo_ms: Optional[int] = None,
    motivo_rechazo: Optional[str] = None
):
    """Log verification event."""
    if decision == "ACCEPT":
        return log_event(
            db=db,
            tipo_evento=EventType.VERIFICACION_ACCEPT,
            descripcion=f"Verificación APROBADA para DNI {dni} (sim: {similarity:.2%})",
            nivel=LogLevel.INFO,
            usuario_id=usuario_id,
            centro_id=centro_id,
            datos_json={
                "dni": dni,
                "similarity": similarity,
                "pad_result": pad_result,
                "tiempo_ms": tiempo_ms
            }
        )
    else:
        nivel = LogLevel.WARNING if pad_result == "real" else LogLevel.CRITICAL
        tipo = EventType.VERIFICACION_REJECT if pad_result == "real" else EventType.PAD_ATTACK
        
        return log_event(
            db=db,
            tipo_evento=tipo,
            descripcion=f"Verificación RECHAZADA para DNI {dni}: {motivo_rechazo or 'Sin especificar'}",
            nivel=nivel,
            usuario_id=usuario_id,
            centro_id=centro_id,
            datos_json={
                "dni": dni,
                "similarity": similarity,
                "pad_result": pad_result,
                "motivo": motivo_rechazo,
                "tiempo_ms": tiempo_ms
            }
        )


def log_persona_registrada(
    db: Session,
    dni: str,
    usuario_id: int,
    centro_id: Optional[int] = None
):
    """Log person registration."""
    return log_event(
        db=db,
        tipo_evento=EventType.PERSONA_REGISTRADA,
        descripcion=f"Nueva persona registrada con DNI {dni}",
        nivel=LogLevel.INFO,
        usuario_id=usuario_id,
        centro_id=centro_id,
        datos_json={"dni": dni}
    )


def log_error(
    db: Session,
    error_message: str,
    error_type: str = "Unknown",
    usuario_id: Optional[int] = None,
    datos_extra: Optional[Dict] = None
):
    """Log system error."""
    return log_event(
        db=db,
        tipo_evento=EventType.ERROR_SISTEMA,
        descripcion=f"Error del sistema: {error_message}",
        nivel=LogLevel.ERROR,
        usuario_id=usuario_id,
        datos_json={"error_type": error_type, **(datos_extra or {})}
    )
