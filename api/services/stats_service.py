"""
Statistics Service Module
Calculates metrics for centers, users, and global dashboard.
"""
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from api.models.db_models import (
    Verificacion, Usuario, CentroVotacion, Votante, LogAuditoria
)


def get_centro_stats(db: Session, centro_id: int) -> Dict[str, Any]:
    """
    Get comprehensive statistics for a voting center.
    """
    centro = db.query(CentroVotacion).filter(CentroVotacion.id == centro_id).first()
    if not centro:
        return None
    
    # Today's date range
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    # Total verifications for this center
    total_verif = db.query(Verificacion).filter(
        Verificacion.centro_id == centro_id
    ).count()
    
    # Today's verifications
    today_verif = db.query(Verificacion).filter(
        and_(
            Verificacion.centro_id == centro_id,
            Verificacion.timestamp >= today_start,
            Verificacion.timestamp < today_end
        )
    ).all()
    
    today_count = len(today_verif)
    accepted_today = sum(1 for v in today_verif if v.decision == "ACCEPT")
    rejected_today = today_count - accepted_today
    
    # PAD attacks
    pad_attacks = sum(1 for v in today_verif if v.pad_result == "fake")
    
    # Average time
    times = [v.tiempo_procesamiento_ms for v in today_verif if v.tiempo_procesamiento_ms]
    avg_time = sum(times) / len(times) if times else 0
    
    # Votantes (if applicable)
    total_votantes = db.query(Votante).filter(Votante.centro_id == centro_id).count()
    votantes_verificados = db.query(Votante).filter(
        and_(
            Votante.centro_id == centro_id,
            Votante.ha_votado == True
        )
    ).count()
    
    # Active operators
    operadores = db.query(Usuario).filter(
        and_(
            Usuario.centro_id == centro_id,
            Usuario.activo == True
        )
    ).all()
    
    # Operator ranking
    ranking = []
    for op in operadores:
        op_verif = db.query(Verificacion).filter(
            and_(
                Verificacion.usuario_id == op.id,
                Verificacion.timestamp >= today_start
            )
        ).all()
        
        if op_verif:
            op_accepted = sum(1 for v in op_verif if v.decision == "ACCEPT")
            precision = (op_accepted / len(op_verif) * 100) if op_verif else 0
            ranking.append({
                "id": op.id,
                "nombre": op.nombre_completo,
                "verificaciones": len(op_verif),
                "precision": round(precision, 1)
            })
    
    ranking.sort(key=lambda x: x["verificaciones"], reverse=True)
    
    # Hourly distribution
    hourly = {}
    for v in today_verif:
        hour = v.timestamp.hour
        hourly[hour] = hourly.get(hour, 0) + 1
    
    verificaciones_por_hora = [
        hourly.get(h, 0) for h in range(24)
    ]
    
    return {
        "centro_id": centro_id,
        "nombre": centro.nombre,
        "direccion": centro.direccion,
        "estado": "ACTIVO" if centro.activo else "INACTIVO",
        
        "votantes": {
            "total_padron": total_votantes,
            "verificados_hoy": votantes_verificados,
            "porcentaje_participacion": round(
                (votantes_verificados / total_votantes * 100) if total_votantes > 0 else 0, 1
            ),
            "pendientes": total_votantes - votantes_verificados
        },
        
        "rendimiento": {
            "verificaciones_totales": total_verif,
            "verificaciones_hoy": today_count,
            "aceptadas_hoy": accepted_today,
            "rechazadas_hoy": rejected_today,
            "tasa_aceptacion": round(
                (accepted_today / today_count * 100) if today_count > 0 else 0, 1
            ),
            "ataques_pad_detectados": pad_attacks,
            "tiempo_promedio_ms": round(avg_time),
            "verificaciones_por_hora": verificaciones_por_hora
        },
        
        "operadores": {
            "total_asignados": len(operadores),
            "ranking": ranking[:5]  # Top 5
        }
    }


def get_usuario_stats(db: Session, usuario_id: int) -> Dict[str, Any]:
    """
    Get comprehensive statistics for a user/operator.
    """
    usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()
    if not usuario:
        return None
    
    # Today's date range
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # All verifications by this user
    all_verif = db.query(Verificacion).filter(
        Verificacion.usuario_id == usuario_id
    ).order_by(Verificacion.timestamp.desc()).all()
    
    # Today's verifications
    today_verif = [v for v in all_verif if v.timestamp >= today_start]
    
    # Calculate stats
    total_count = len(all_verif)
    today_count = len(today_verif)
    
    accepted_total = sum(1 for v in all_verif if v.decision == "ACCEPT")
    rejected_total = total_count - accepted_total
    
    # Average time
    times = [v.tiempo_procesamiento_ms for v in all_verif if v.tiempo_procesamiento_ms]
    avg_time = sum(times) / len(times) if times else 0
    
    # PAD attacks detected
    pad_attacks = sum(1 for v in all_verif if v.pad_result == "fake")
    
    # Last 7 days history
    seven_days_ago = today_start - timedelta(days=7)
    historial_dias = []
    for i in range(7):
        day_start = today_start - timedelta(days=i)
        day_end = day_start + timedelta(days=1)
        day_verif = [v for v in all_verif if day_start <= v.timestamp < day_end]
        historial_dias.append({
            "fecha": day_start.strftime("%Y-%m-%d"),
            "verificaciones": len(day_verif)
        })
    
    # Centro info
    centro_nombre = None
    if usuario.centro_id:
        centro = db.query(CentroVotacion).filter(
            CentroVotacion.id == usuario.centro_id
        ).first()
        centro_nombre = centro.nombre if centro else None
    
    return {
        "usuario_id": usuario_id,
        "username": usuario.username,
        "nombre": usuario.nombre_completo,
        "rol": usuario.rol,
        "centro_asignado": centro_nombre,
        "activo": usuario.activo,
        
        "rendimiento": {
            "verificaciones_hoy": today_count,
            "verificaciones_totales": total_count,
            "aceptaciones": accepted_total,
            "rechazos": rejected_total,
            "tasa_precision": round(
                (accepted_total / total_count * 100) if total_count > 0 else 0, 1
            ),
            "tiempo_promedio_verificacion_ms": round(avg_time),
            "ataques_detectados": pad_attacks
        },
        
        "historial_dias": historial_dias[::-1]  # Oldest first
    }


def get_global_stats(db: Session) -> Dict[str, Any]:
    """
    Get global system statistics.
    """
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Total counts
    total_verif = db.query(Verificacion).count()
    total_centros = db.query(CentroVotacion).filter(CentroVotacion.activo == True).count()
    total_usuarios = db.query(Usuario).filter(Usuario.activo == True).count()
    total_votantes = db.query(Votante).count()
    votantes_verificados = db.query(Votante).filter(Votante.ha_votado == True).count()
    
    # Today's verifications
    today_verif = db.query(Verificacion).filter(
        Verificacion.timestamp >= today_start
    ).all()
    
    today_count = len(today_verif)
    accepted_today = sum(1 for v in today_verif if v.decision == "ACCEPT")
    pad_attacks_today = sum(1 for v in today_verif if v.pad_result == "fake")
    
    # Average time today
    times = [v.tiempo_procesamiento_ms for v in today_verif if v.tiempo_procesamiento_ms]
    avg_time = sum(times) / len(times) if times else 0
    
    return {
        "resumen": {
            "total_verificaciones": total_verif,
            "centros_activos": total_centros,
            "usuarios_activos": total_usuarios,
            "total_votantes": total_votantes,
            "votantes_verificados": votantes_verificados,
            "porcentaje_participacion": round(
                (votantes_verificados / total_votantes * 100) if total_votantes > 0 else 0, 1
            )
        },
        
        "hoy": {
            "verificaciones": today_count,
            "aceptadas": accepted_today,
            "rechazadas": today_count - accepted_today,
            "tasa_aceptacion": round(
                (accepted_today / today_count * 100) if today_count > 0 else 0, 1
            ),
            "ataques_pad": pad_attacks_today,
            "tiempo_promedio_ms": round(avg_time)
        }
    }
