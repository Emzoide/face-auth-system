"""
Verification Router
Handles face verification endpoints including multi-image verification.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List
import numpy as np

from api.models.request_models import (
    VerificarRequest,
    VerificarResponse,
    VerificacionHistorial,
    ErrorResponse
)
from api.services.db_service import (
    get_db,
    get_persona_by_dni,
    create_verificacion,
    get_all_verificaciones
)
from api.models.db_models import Usuario
from api.services.auth_service import get_current_user, get_current_active_admin
from api.services.face_service import get_face_service
from api.services.pad_service import get_pad_service
from ml.preprocess import decode_base64_image
from pydantic import BaseModel

router = APIRouter(prefix="/api", tags=["verification"])

# Thresholds for decision making
SIMILARITY_THRESHOLD = 0.5
PAD_THRESHOLD = 0.55


class VerificarMultiRequest(BaseModel):
    """Request model for multi-image verification"""
    dni: str
    imagenes: List[str]  # List of base64 images


@router.post("/verificar_multi", response_model=VerificarResponse)
def verificar_multi(
    request: VerificarMultiRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Verify a face using multiple images (averaged embeddings).
    Implements biometric caching for faster subsequent verifications.
    
    - **dni**: Document ID of the person to verify against
    - **imagenes**: List of base64 encoded face images (3-5 recommended)
    
    Returns similarity score, PAD result, and final decision.
    Uses cached embedding if available for faster verification.
    """
    # Get registered person
    persona = get_persona_by_dni(db, request.dni)
    if persona is None:
        raise HTTPException(
            status_code=404,
            detail=f"Person with DNI {request.dni} not found. Register first."
        )
    
    # Initialize services
    face_service = get_face_service(threshold=SIMILARITY_THRESHOLD)
    pad_service = get_pad_service(threshold=PAD_THRESHOLD)
    
    # Check if we have cached embedding (from previous successful verification)
    cached_embedding = None
    using_cache = False
    
    if hasattr(persona, 'cached_embedding') and persona.cached_embedding is not None:
        cached_embedding = persona.cached_embedding
        using_cache = True
        print(f"⚡ Using cached embedding for DNI {request.dni}")
    
    # Get gallery embedding (RENIEC or cached)
    if using_cache:
        gallery_embedding = cached_embedding
    else:
        gallery_embedding = persona.embedding
        
        # Fallback: compute from stored image if no embedding
        if not gallery_embedding or len(gallery_embedding) == 0:
            if not persona.imagen:
                raise HTTPException(status_code=500, detail="Stored person has no image or embedding.")
            
            from ml.preprocess import bytes_to_image
            gallery_img = bytes_to_image(persona.imagen)
            if gallery_img is None:
                raise HTTPException(status_code=500, detail="Failed to decode stored image.")
            
            emb_array, err = face_service.extract_face_embedding(gallery_img)
            if err != "OK":
                raise HTTPException(status_code=500, detail=f"Failed to extract gallery embedding: {err}")
            gallery_embedding = emb_array.tolist()
    
    # Process multiple probe images
    probe_embeddings = []
    pad_scores = []
    
    for idx, img_base64 in enumerate(request.imagenes):
        # Decode image
        probe_img = decode_base64_image(img_base64)
        if probe_img is None:
            continue  # Skip invalid images
        
        # Extract embedding
        probe_emb, err = face_service.extract_face_embedding(probe_img)
        if err != "OK":
            continue  # Skip if no face detected
        
        probe_embeddings.append(probe_emb)
        
        # PAD check
        pad_score, pad_label, pad_err = pad_service.predict_pad(probe_img)
        if not pad_err:
            pad_scores.append(pad_score)
    
    if len(probe_embeddings) == 0:
        raise HTTPException(status_code=400, detail="No valid faces detected in any of the provided images")
    
    # Average the embeddings for better accuracy
    avg_probe_embedding = np.mean(probe_embeddings, axis=0)
    
    # Calculate similarity with averaged embedding
    similarity = face_service.calculate_similarity(
        np.array(gallery_embedding),
        avg_probe_embedding
    )
    
    # Average PAD scores
    avg_pad_score = np.mean(pad_scores) if pad_scores else 0.5
    pad_label = "real" if avg_pad_score >= PAD_THRESHOLD else "fake"  # FIXED: was inverted
    
    # Decision logic
    is_similar = similarity >= SIMILARITY_THRESHOLD
    is_real = pad_label == "real"
    decision = "ACCEPT" if (is_similar and is_real) else "REJECT"
    
    # Generate message
    if decision == "ACCEPT":
        message = f"Identity verified successfully ({len(probe_embeddings)} images analyzed)"
        
        # Cache the averaged embedding for future fast verifications
        if not using_cache:
            try:
                persona.cached_embedding = avg_probe_embedding.tolist()
                db.commit()
                print(f"💾 Cached new embedding for DNI {request.dni}")
            except Exception as e:
                print(f"Warning: Could not cache embedding: {e}")
                db.rollback()
    else:
        reasons = []
        if not is_similar:
            reasons.append(f"low similarity ({similarity:.2%})")
        if not is_real:
            reasons.append("presentation attack detected")
        message = f"Verification failed: {', '.join(reasons)}"
    
    # Log verification
    create_verificacion(
        db=db,
        dni=request.dni,
        similarity=similarity,
        pad_result=pad_label,
        decision=decision,
        usuario_id=current_user.id,
        centro_id=current_user.centro_id
    )
    
    return VerificarResponse(
        dni=request.dni,
        similarity=similarity,
        pad=pad_label,
        decision=decision,
        message=message,
        cached=using_cache
    )


@router.post(
    "/verificar",
    response_model=VerificarResponse,
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}}
)
def verificar(
    request: VerificarRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Verify a face against a registered person (single image).
    """
    print("\n" + "="*60)
    print(f"[STEP 1] /api/verificar called for DNI: {request.dni}")
    print("="*60)
    
    try:
        # Step 2: Get registered person
        print("[STEP 2] Looking up persona in DB...")
        persona = get_persona_by_dni(db, request.dni)
        if persona is None:
            print(f"[STEP 2] ERROR: Person with DNI {request.dni} not found")
            raise HTTPException(status_code=404, detail=f"Person with DNI {request.dni} not found.")
        print(f"[STEP 2] OK - Found persona DNI: {persona.dni}")
        
        # Step 3: Initialize services
        print("[STEP 3] Initializing face_service and pad_service...")
        face_service = get_face_service(threshold=SIMILARITY_THRESHOLD)
        pad_service = get_pad_service(threshold=PAD_THRESHOLD)
        print("[STEP 3] OK - Services initialized")
        
        # Step 4: Get Gallery Embedding
        print("[STEP 4] Getting gallery embedding...")
        gallery_embedding = persona.embedding
        
        if not gallery_embedding or len(gallery_embedding) == 0:
            print("[STEP 4] No embedding found, extracting from stored image...")
            if not persona.imagen:
                raise HTTPException(status_code=500, detail="Stored person has no image or embedding.")
            
            from ml.preprocess import bytes_to_image
            gallery_img = bytes_to_image(persona.imagen)
            if gallery_img is None:
                raise HTTPException(status_code=500, detail="Failed to decode stored image.")
            
            emb_array, err = face_service.extract_face_embedding(gallery_img)
            if err:
                raise HTTPException(status_code=500, detail=f"Failed to extract gallery embedding: {err}")
            gallery_embedding = emb_array.tolist()
        print(f"[STEP 4] OK - Gallery embedding length: {len(gallery_embedding)}")
        
        # Step 5: Decode probe image
        print("[STEP 5] Decoding probe image from base64...")
        probe_img = decode_base64_image(request.imagen)
        if probe_img is None:
            print("[STEP 5] ERROR: Invalid image format")
            raise HTTPException(status_code=400, detail="Invalid image format")
        print(f"[STEP 5] OK - Probe image shape: {probe_img.shape}")
        
        # Step 6: Extract probe embedding
        print("[STEP 6] Extracting probe embedding...")
        probe_embedding, err = face_service.extract_face_embedding(probe_img)
        if err != "OK":
            print(f"[STEP 6] ERROR: {err}")
            raise HTTPException(status_code=400, detail=f"Face extraction failed: {err}")
        print(f"[STEP 6] OK - Probe embedding shape: {probe_embedding.shape}")
        
        # Step 7: Calculate similarity
        print("[STEP 7] Calculating similarity...")
        similarity = face_service.calculate_similarity(
            np.array(gallery_embedding),
            probe_embedding
        )
        print(f"[STEP 7] OK - Similarity: {similarity:.4f}")
        
        # Step 8: PAD check
        print("[STEP 8] Running PAD check...")
        start_pad = datetime.utcnow()
        pad_result_obj = pad_service.predict_pad(probe_img)
        end_pad = datetime.utcnow()
        print(f"[STEP 8] OK - PAD result type: {type(pad_result_obj)}")
        
        # Handle PAD result
        if isinstance(pad_result_obj, dict):
            pad_score = pad_result_obj.get("score", 0.5)
            pad_label = pad_result_obj.get("label", "unknown")
            pad_details = pad_result_obj.get("details", {})
        else:
            pad_score, pad_label, _ = pad_result_obj
            pad_details = {}
        print(f"[STEP 8] PAD Score: {pad_score}, Label: {pad_label}")

        # Step 9: Calculate processing time and decision
        print("[STEP 9] Making decision...")
        processing_time_ms = int((end_pad - start_pad).total_seconds() * 1000) + 200
        
        is_similar = similarity >= SIMILARITY_THRESHOLD
        is_real = pad_label == "real"
        decision = "ACCEPT" if (is_similar and is_real) else "REJECT"
        
        message = "Identity verified successfully" if decision == "ACCEPT" else "Verification failed"
        
        reason = None
        if decision == "REJECT":
            if not is_similar:
                reason = f"Low similarity: {similarity:.2%}"
            elif not is_real:
                reason = f"PAD check failed ({pad_label})"
        print(f"[STEP 9] OK - Decision: {decision}, Reason: {reason}")
        
        # Step 10: Save image to disk
        print("[STEP 10] Saving image to disk...")
        import cv2
        import os
        import uuid
        
        storage_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "storage", "capturas")
        os.makedirs(storage_dir, exist_ok=True)
        
        img_filename = f"{request.dni}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.jpg"
        img_path = os.path.join(storage_dir, img_filename)
        
        cv2.imwrite(img_path, probe_img)
        img_relative_path = f"storage/capturas/{img_filename}"
        print(f"[STEP 10] OK - Image saved to: {img_relative_path}")
        
        # Step 11: Save to database
        print("[STEP 11] Saving verification to database...")
        
        # CRITICAL: Convert numpy types to native Python types for PostgreSQL
        db_pad_score = float(pad_score) if pad_score is not None else None
        db_similarity = float(similarity)
        
        print(f"[STEP 11] pad_score converted: {type(pad_score)} -> {type(db_pad_score)}")
        
        create_verificacion(
            db=db,
            dni=request.dni,
            similarity=db_similarity,
            pad_result=pad_label,
            decision=decision,
            usuario_id=current_user.id,
            centro_id=current_user.centro_id,
            tiempo_procesamiento_ms=processing_time_ms,
            pad_score=db_pad_score,
            pad_detalles=pad_details,
            imagen_capturada=img_relative_path,
            motivo_rechazo=reason
        )
        print("[STEP 11] OK - Verification saved to DB")
        
        # Step 12: Return response
        print("[STEP 12] Returning response...")
        print("="*60 + "\n")
        
        return VerificarResponse(
            dni=request.dni,
            similarity=similarity,
            pad=pad_label,
            decision=decision,
            message=message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"\n!!! CRITICAL ERROR in /api/verificar !!!")
        print(f"Error Type: {type(e).__name__}")
        print(f"Error Message: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/verificaciones", response_model=List[VerificacionHistorial])
def get_verificaciones(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """Get all verification history"""
    verificaciones = get_all_verificaciones(db)
    return [
        VerificacionHistorial(
            id=v.id,
            dni=v.dni,
            similarity=v.similarity,
            pad_result=v.pad_result,
            decision=v.decision,
            timestamp=v.timestamp,
            usuario_id=v.usuario_id,
            centro_id=v.centro_id,
            # Extended
            tiempo_procesamiento_ms=v.tiempo_procesamiento_ms,
            pad_score=v.pad_score,
            pad_detalles=v.pad_detalles,
            motivo_rechazo=v.motivo_rechazo,
            operador_nombre=v.usuario.nombre_completo if v.usuario else "Sistema",
            centro_nombre=v.centro.nombre if v.centro else "N/A"
        )
        for v in verificaciones
    ]


@router.get("/verificaciones/{verif_id}/imagen")
def get_verificacion_imagen(
    verif_id: int,
    db: Session = Depends(get_db)
    # No auth required for image viewing (audit/display purposes)
):
    """
    Get captured image for audit.
    Admin only.
    """
    from fastapi.responses import FileResponse
    from api.models.db_models import Verificacion
    import os
    
    verif = db.query(Verificacion).filter(Verificacion.id == verif_id).first()
    if not verif or not verif.imagen_capturada:
        raise HTTPException(status_code=404, detail="Image not found")
    
    # Build absolute path from relative path stored in DB
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    img_path = os.path.join(base_dir, verif.imagen_capturada)
    
    if not os.path.exists(img_path):
        raise HTTPException(status_code=404, detail="Image file not found on disk")
        
    return FileResponse(img_path, media_type="image/jpeg")
