"""
Registration Router
Handles person registration endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
import traceback
from sqlalchemy.orm import Session

from api.models.request_models import (
    RegistrarPersonaRequest,
    RegistrarPersonaResponse,
    PersonaResponse,
    ErrorResponse
)
from api.models.db_models import Usuario
from api.services.db_service import get_db, create_persona, get_persona_by_dni, list_personas
from api.services.auth_service import get_current_user
from api.services.face_service import get_face_service

router = APIRouter(prefix="/api", tags=["registration"])


@router.post(
    "/registrar_persona",
    response_model=RegistrarPersonaResponse,
    responses={400: {"model": ErrorResponse}, 409: {"model": ErrorResponse}}
)
def registrar_persona(
    request: RegistrarPersonaRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    """
    Register a new person with their face image.
    
    - **dni**: Document ID (unique identifier)
    - **imagen**: Base64 encoded face image
    """
    try:
        # Check if DNI already exists
        persona_existente = get_persona_by_dni(db, request.dni)
        if persona_existente:
            raise HTTPException(
                status_code=409,
                detail=f"Person with DNI {request.dni} already registered."
            )
        
        # Process image and extract embedding
        face_service = get_face_service()
        embedding, image_bytes, error = face_service.register_face(request.imagen)
        
        if error != "OK":
            raise HTTPException(status_code=400, detail=error)

        # Create persona in DB
        persona = create_persona(
            db=db,
            dni=request.dni,
            embedding=embedding,
            imagen=image_bytes,
            nombres=request.nombres,
            apellidos=request.apellidos,
            fecha_nacimiento=request.fecha_nacimiento,
            direccion=request.direccion,
            registrado_por=current_user.id
        )
        
        return RegistrarPersonaResponse(
            dni=persona.dni,
            message="Person registered successfully",
            success=True
        )
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"\n[CRITICAL ERROR] {str(e)}\n{error_trace}")
        return JSONResponse(
            status_code=500,
            content={
                "message": "Internal Server Error",
                "detail": str(e),
                "traceback": error_trace.split("\n")
            }
        )


@router.get(
    "/persona/{dni}",
    response_model=PersonaResponse,
    responses={404: {"model": ErrorResponse}}
)
def get_persona(dni: str, db: Session = Depends(get_db), current_user: Usuario = Depends(get_current_user)):
    """
    Get person information by DNI.
    
    - **dni**: Document ID to look up
    """
    persona = get_persona_by_dni(db, dni)
    if persona is None:
        raise HTTPException(
            status_code=404,
            detail=f"Person with DNI {dni} not found"
        )
    
    return PersonaResponse(
        dni=persona.dni,
        created_at=persona.created_at,
        has_image=persona.imagen is not None,
        nombres=persona.nombres,
        apellidos=persona.apellidos,
        fecha_nacimiento=persona.fecha_nacimiento,
        direccion=persona.direccion
    )


@router.get("/personas/{dni}/foto")
def get_persona_foto(
    dni: str,
    db: Session = Depends(get_db)
    # No auth required for image viewing (audit purposes)
):
    """
    Get registered person's photo by DNI.
    Returns the original enrollment image.
    """
    from fastapi.responses import Response
    
    persona = get_persona_by_dni(db, dni)
    if persona is None:
        raise HTTPException(status_code=404, detail=f"Person with DNI {dni} not found")
    
    if not persona.imagen:
        raise HTTPException(status_code=404, detail="No image stored for this person")
    
    return Response(content=persona.imagen, media_type="image/jpeg")
