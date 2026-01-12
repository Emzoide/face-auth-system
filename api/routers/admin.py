from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.services.db_service import get_db
from api.services.auth_service import get_current_active_admin, get_current_user
from api.services.face_service import get_face_service
from api.services.pad_service import get_pad_service
from api.services.db_service import create_persona, create_verificacion, get_all_verificaciones
from api.models.db_models import Usuario, Verificacion, CentroVotacion, Votante
from api.models.request_models import (
    BulkEnrollRequest,
    BulkEnrollResponse,
    CompareImagesRequest,
    CompareImagesResponse,
    DashboardMetrics
)
from ml.preprocess import decode_base64_image

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.post("/personas/bulk", response_model=BulkEnrollResponse)
def bulk_enroll_personas(
    request: BulkEnrollRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_admin)
):
    """
    Bulk enrollment of personas (admin only).
    Accepts array of person data with images.
    Returns success/failure report for each entry.
    """
    face_service = get_face_service()
    results = []
    successful = 0
    failed = 0
    
    for person_data in request.personas:
        try:
            # Process image and extract embedding
            embedding, image_bytes, error = face_service.register_face(person_data.imagen)
            
            if embedding is None:
                results.append({
                    "dni": person_data.dni,
                    "success": False,
                    "error": error
                })
                failed += 1
                continue
            
            # Save to database
            persona = create_persona(
                db=db,
                dni=person_data.dni,
                embedding=embedding,
                imagen=image_bytes,
                nombres=person_data.nombres,
                apellidos=person_data.apellidos,
                fecha_nacimiento=person_data.fecha_nacimiento,
                direccion=person_data.direccion,
                registrado_por=current_user.id
            )
            
            results.append({
                "dni": person_data.dni,
                "success": True,
                "error": None
            })
            successful += 1
            
        except Exception as e:
            results.append({
                "dni": person_data.dni,
                "success": False,
                "error": str(e)
            })
            failed += 1
    
    return BulkEnrollResponse(
        total=len(request.personas),
        successful=successful,
        failed=failed,
        results=results
    )


@router.post("/verificar/compare", response_model=CompareImagesResponse)
def compare_images(
    request: CompareImagesRequest,
    current_user: Usuario = Depends(get_current_active_admin)
):
    """
    Compare two images and return similarity score (admin only).
    Does not require database lookup.
    """
    face_service = get_face_service()
    pad_service = get_pad_service()
    
    # Extract embedding from first image
    embedding1, _, error1 = face_service.register_face(request.imagen1)
    if embedding1 is None:
        raise HTTPException(status_code=400, detail=f"Image 1 error: {error1}")
    
    # Extract embedding from second image
    embedding2, _, error2 = face_service.register_face(request.imagen2)
    if embedding2 is None:
        raise HTTPException(status_code=400, detail=f"Image 2 error: {error2}")
    
    # Calculate similarity
    import numpy as np
    similarity = float(np.dot(embedding1, embedding2) / (np.linalg.norm(embedding1) * np.linalg.norm(embedding2)))
    is_match = similarity >= 0.5  # Using default threshold
    
    # Run PAD on both images
    image1 = decode_base64_image(request.imagen1)
    image2 = decode_base64_image(request.imagen2)
    
    bbox1 = face_service.get_face_region(image1)
    bbox2 = face_service.get_face_region(image2)
    
    pad_result1, pad_conf1 = pad_service.analyze_image(image1, bbox1)
    pad_result2, pad_conf2 = pad_service.analyze_image(image2, bbox2)
    
    return CompareImagesResponse(
        similarity=round(similarity, 4),
        is_match=is_match,
        pad_result1=pad_result1,
        pad_confidence1=round(pad_conf1, 4),
        pad_result2=pad_result2,
        pad_confidence2=round(pad_conf2, 4)
    )


@router.get("/dashboard/metrics", response_model=DashboardMetrics)
def get_dashboard_metrics(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Get real-time dashboard metrics (admin/supervisor only).
    """
    # Check role
    if current_user.rol not in ["ADMIN", "SUPERVISOR"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    # Base query
    query = db.query(Verificacion)
    
    # Filter by center for SUPERVISOR
    if current_user.rol == "SUPERVISOR":
        if not current_user.centro_id:
            raise HTTPException(status_code=400, detail="Supervisor without assigned center")
        query = query.filter(Verificacion.centro_id == current_user.centro_id)
        
    # Get center name if supervisor
    nombre_centro = None
    if current_user.rol == "SUPERVISOR" and current_user.centro_id:
        from api.models.db_models import CentroVotacion
        centro = db.query(CentroVotacion).filter(CentroVotacion.id == current_user.centro_id).first()
        if centro:
            nombre_centro = centro.nombre

    # Get recent verifications
    # Fix Timezone Issue: Server might be in UTC but events in UTC-5 (Peru)
    # If it's 7PM in Peru (Day X), it's 00AM UTC (Day X+1).
    # "Today" in UTC would be Day X+1, missing all events from Day X.
    # We set start of day based on Local Time (UTC-5)
    from datetime import datetime, timedelta
    
    utc_now = datetime.utcnow()
    local_now = utc_now - timedelta(hours=5) # Peru Time
    today_start = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Normally libraries store in UTC, so we need to convert our local start back to UTC?
    # Or if timestamps in DB are naive and represent creation time... depends on implementation.
    # Assuming timestamps are stored as they are generated (UTC).
    # We want events that happened after 00:00 Local Time.
    # 00:00 Local = 05:00 UTC.
    query_start_utc = today_start + timedelta(hours=5)
    
    fecha_datos = today_start.strftime("%Y-%m-%d")
    
    # Try today (local day)
    verificaciones = query.filter(Verificacion.timestamp >= query_start_utc).all()
    
    # If that logic returns nothing (maybe timestamps are naive local?), try simple 'since beginning of local day' treated as UTC
    if not verificaciones:
        verificaciones = query.filter(Verificacion.timestamp >= today_start).all()

    # Fallback: if STILL no data today, find latest date with data
    if not verificaciones:
        latest_verif = query.order_by(Verificacion.timestamp.desc()).first()
        if latest_verif:
            # Use that day
            latest_date = latest_verif.timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
            fecha_datos = latest_date.strftime("%Y-%m-%d")
            # Get all verifications for that specific day
            next_day = latest_date + timedelta(days=1)
            verificaciones = query.filter(
                Verificacion.timestamp >= latest_date,
                Verificacion.timestamp < next_day
            ).all()

    total_verificaciones = len(verificaciones)
    
    # Metrics Calculation
    if total_verificaciones == 0:
        tasa_aceptacion = 0.0
    else:
        accepted = sum(1 for v in verificaciones if v.decision == "ACCEPT")
        tasa_aceptacion = (accepted / total_verificaciones) * 100
    
    # Active Users (filtered by center/date context ideally, but keeping simplified)
    user_query = db.query(Usuario).filter(Usuario.activo == True)
    if current_user.rol == "SUPERVISOR":
        user_query = user_query.filter(Usuario.centro_id == current_user.centro_id)
    usuarios_activos = user_query.count()
    
    # Active Centers (only for Admin)
    centros_activos = None
    if current_user.rol == "ADMIN":
        from api.models.db_models import CentroVotacion
        centros_activos = db.query(CentroVotacion).filter(CentroVotacion.activo == True).count()
        
    # Hourly Distribution
    from collections import defaultdict
    hourly_counts = defaultdict(int)
    for v in verificaciones:
        # Adjust for timezone roughly if needed, or keeping UTC
        hour_label = v.timestamp.strftime("%H:00")
        hourly_counts[hour_label] += 1
        
    # Ensure standard hours range if data exists
    verificaciones_por_hora = []
    if hourly_counts:
        # Sort by hour
        for hour in sorted(hourly_counts.keys()):
            verificaciones_por_hora.append({"hora": hour, "cantidad": hourly_counts[hour]})
    
    # Decision Distribution
    decision_counts = defaultdict(int)
    for v in verificaciones:
        decision_counts[v.decision] += 1
    
    distribucion_decisiones = [
        {"decision": decision, "cantidad": count}
        for decision, count in decision_counts.items()
    ]
    
    # Participation Metrics
    from api.models.db_models import Votante
    votante_query = db.query(Votante)
    if current_user.rol == "SUPERVISOR":
        votante_query = votante_query.filter(Votante.centro_id == current_user.centro_id)
    
    total_padron = votante_query.count()
    # If padron is empty, mock data for demo
    if total_padron == 0:
        total_padron = 1000 # Mock padron size
        
    total_votos = votante_query.filter(Votante.ha_votado == True).count()
    # Mock votes if padron was mocked and no real votes
    if total_votos == 0 and total_verificaciones > 0:
        # Use verifications count as proxy for votes if no explicit votes yet
        total_votos = total_verificaciones 
        
    participacion_pct = (total_votos / total_padron * 100) if total_padron > 0 else 0
    
    participacion = {
        "total_padron": total_padron,
        "total_votos": total_votos,
        "porcentaje": round(participacion_pct, 1),
        "pendientes": total_padron - total_votos
    }
    
    # Operator Ranking (for SUPERVISOR especially)
    ranking_operadores = []
    if current_user.rol == "SUPERVISOR" or current_user.rol == "ADMIN":
        # Group by user_id
        op_stats = defaultdict(lambda: {"total": 0, "accepted": 0})
        for v in verificaciones:
            if v.usuario_id:
                op_stats[v.usuario_id]["total"] += 1
                if v.decision == "ACCEPT":
                    op_stats[v.usuario_id]["accepted"] += 1
        
        # Resolve user names
        if op_stats:
            users = db.query(Usuario).filter(Usuario.id.in_(op_stats.keys())).all()
            user_map = {u.id: u.nombre_completo for u in users}
            
            for uid, stats in op_stats.items():
                if uid in user_map:
                    ranking_operadores.append({
                        "id": uid,
                        "nombre": user_map[uid],
                        "verificaciones": stats["total"],
                        "tasa_aceptacion": round((stats["accepted"] / stats["total"] * 100) if stats["total"] > 0 else 0, 1)
                    })
            
            # Sort by activity
            ranking_operadores.sort(key=lambda x: x["verificaciones"], reverse=True)
            ranking_operadores = ranking_operadores[:5] # Top 5
    
    return DashboardMetrics(
        nombre_centro=nombre_centro,
        fecha_datos=fecha_datos,
        total_verificaciones=total_verificaciones,
        tasa_aceptacion=round(tasa_aceptacion, 2),
        usuarios_activos=usuarios_activos,
        centros_activos=centros_activos,
        participacion=participacion,
        verificaciones_por_hora=verificaciones_por_hora,
        distribucion_decisiones=distribucion_decisiones,
        ranking_operadores=ranking_operadores
    )
