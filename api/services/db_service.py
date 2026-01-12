"""
Database Service Module
Handles all database operations for personas and verificaciones.
"""
# CRITICAL: Import this FIRST to fix psycopg2 UTF-8 issues on Windows
# import api.psycopg2_utf8_fix  # Removed: caused ARRAY type errors

import os
from typing import Optional, List
from datetime import datetime, date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from dotenv import load_dotenv

from api.models.db_models import Base, Persona, Verificacion

# Load environment variables from .env file
load_dotenv()

# Database URL from environment or default
DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql://face_auth_user:FaceAuth2024!@localhost:5432/face_auth'
)

# Create engine with explicit UTF-8 encoding to avoid Windows Unicode errors
engine = create_engine(
    DATABASE_URL, 
    echo=False
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_database():
    """Initialize database tables."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency for FastAPI to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_session():
    """Context manager for database session."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# =============================================================================
# PERSONA OPERATIONS
# =============================================================================

def create_persona(
    db: Session,
    dni: str,
    embedding: List[float],

    imagen: Optional[bytes] = None,
    nombres: Optional[str] = None,
    apellidos: Optional[str] = None,
    fecha_nacimiento: Optional[date] = None,
    direccion: Optional[str] = None,
    registrado_por: Optional[int] = None
) -> Persona:
    """
    Create a new persona record.
    
    Args:
        db: Database session
        dni: Document ID
        embedding: 512-dimensional face embedding
        imagen: Optional image bytes
        
    Returns:
        Created Persona object
    """
    persona = Persona(
        dni=dni,
        embedding=embedding,
        imagen=imagen,
        nombres=nombres,
        apellidos=apellidos,
        fecha_nacimiento=fecha_nacimiento,
        direccion=direccion,
        registrado_por=registrado_por,
        created_at=datetime.utcnow()
    )
    db.add(persona)
    db.commit()
    db.refresh(persona)
    return persona


def get_persona_by_dni(db: Session, dni: str) -> Optional[Persona]:
    """
    Get persona by DNI.
    
    Args:
        db: Database session
        dni: Document ID
        
    Returns:
        Persona or None if not found
    """
    return db.query(Persona).filter(Persona.dni == dni).first()


def update_persona(
    db: Session,
    dni: str,
    embedding: Optional[List[float]] = None,
    imagen: Optional[bytes] = None
) -> Optional[Persona]:
    """
    Update an existing persona.
    
    Args:
        db: Database session
        dni: Document ID
        embedding: New embedding (optional)
        imagen: New image (optional)
        
    Returns:
        Updated Persona or None
    """
    persona = get_persona_by_dni(db, dni)
    if persona is None:
        return None
    
    if embedding is not None:
        persona.embedding = embedding
    if imagen is not None:
        persona.imagen = imagen
    
    db.commit()
    db.refresh(persona)
    return persona


def delete_persona(db: Session, dni: str) -> bool:
    """
    Delete a persona by DNI.
    
    Args:
        db: Database session
        dni: Document ID
        
    Returns:
        True if deleted, False if not found
    """
    persona = get_persona_by_dni(db, dni)
    if persona is None:
        return False
    
    db.delete(persona)
    db.commit()
    return True


def list_personas(db: Session, limit: int = 100) -> List[Persona]:
    """
    List all personas.
    
    Args:
        db: Database session
        limit: Maximum number of results
        
    Returns:
        List of Persona objects
    """
    return db.query(Persona).limit(limit).all()


# =============================================================================
# VERIFICACION OPERATIONS
# =============================================================================

def create_verificacion(
    db: Session,
    dni: str,
    similarity: float,
    pad_result: str,
    decision: str,
    usuario_id: Optional[int] = None,
    centro_id: Optional[int] = None,
    # New fields
    tiempo_procesamiento_ms: Optional[int] = None,
    pad_score: Optional[float] = None,
    pad_detalles: Optional[dict] = None,
    imagen_capturada: Optional[str] = None,
    motivo_rechazo: Optional[str] = None
) -> Verificacion:
    """
    Create a new verification record with full audit details.
    """
    verificacion = Verificacion(
        dni=dni,
        similarity=similarity,
        pad_result=pad_result,
        decision=decision,
        usuario_id=usuario_id,
        centro_id=centro_id,
        timestamp=datetime.utcnow(),
        # Performance & Audit
        tiempo_procesamiento_ms=tiempo_procesamiento_ms,
        pad_score=pad_score,
        pad_detalles=pad_detalles,
        imagen_capturada=imagen_capturada,
        motivo_rechazo=motivo_rechazo
    )
    try:
        db.add(verificacion)
        db.commit()
        db.refresh(verificacion)
        return verificacion
    except Exception as e:
        print(f"DATABASE ERROR in create_verificacion: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise e


def get_verificaciones_by_dni(
    db: Session,
    dni: str,
    limit: int = 50
) -> List[Verificacion]:
    """
    Get verification history for a DNI.
    
    Args:
        db: Database session
        dni: Document ID
        limit: Maximum number of results
        
    Returns:
        List of Verificacion objects
    """
    return db.query(Verificacion)\
        .filter(Verificacion.dni == dni)\
        .order_by(Verificacion.timestamp.desc())\
        .limit(limit)\
        .all()


def get_all_verificaciones(db: Session, limit: int = 100) -> List[Verificacion]:
    """
    Get all verification records.
    
    Args:
        db: Database session
        limit: Maximum number of results
        
    Returns:
        List of Verificacion objects
    """
    return db.query(Verificacion)\
        .order_by(Verificacion.timestamp.desc())\
        .limit(limit)\
        .all()


def check_database_connection() -> bool:
    """Check if database connection is working."""
    try:
        with get_db_session() as db:
            db.execute("SELECT 1")
        return True
    except Exception:
        return False
