"""
Pydantic Request/Response Models
Defines API schemas for validation and serialization.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date

# =============================================================================
# CENTROS DE VOTACION MODELS
# =============================================================================

class CentroBase(BaseModel):
    nombre: str
    direccion: Optional[str] = None
    distrito: Optional[str] = None
    provincia: Optional[str] = None
    departamento: Optional[str] = None

class CentroCreate(CentroBase):
    pass

class CentroUpdate(CentroBase):
    nombre: Optional[str] = None
    activo: Optional[bool] = None

class CentroResponse(CentroBase):
    id: int
    activo: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# =============================================================================
# USUARIOS MODELS
# =============================================================================

class UsuarioBase(BaseModel):
    username: str
    nombre_completo: str
    rol: str
    centro_id: Optional[int] = None

class UsuarioCreate(UsuarioBase):
    password: str

class UsuarioUpdate(BaseModel):
    nombre_completo: Optional[str] = None
    rol: Optional[str] = None
    centro_id: Optional[int] = None
    password: Optional[str] = None
    activo: Optional[bool] = None

class UsuarioResponse(UsuarioBase):
    id: int
    activo: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# =============================================================================
# PERSONA MODELS
# =============================================================================

class RegistrarPersonaRequest(BaseModel):
    """Request model for person registration."""
    dni: str = Field(..., min_length=1, max_length=20, description="Document ID")
    imagen: str = Field(..., description="Base64 encoded image")
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    direccion: Optional[str] = None

class RegistrarPersonaResponse(BaseModel):
    """Response model for person registration."""
    dni: str
    message: str
    success: bool

class PersonaResponse(BaseModel):
    """Response model for person lookup."""
    dni: str
    created_at: datetime
    has_image: bool
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    direccion: Optional[str] = None
    
    class Config:
        from_attributes = True

# =============================================================================
# VERIFICACION MODELS
# =============================================================================

class VerificarRequest(BaseModel):
    """Request model for face verification."""
    dni: str = Field(..., min_length=1, max_length=20, description="Document ID")
    imagen: str = Field(..., description="Base64 encoded image to verify")

class VerificarResponse(BaseModel):
    """Response model for face verification."""
    dni: str
    similarity: float
    pad: str  # "real" or "fake"
    decision: str  # "ACCEPT" or "REJECT"
    message: Optional[str] = None
    cached: Optional[bool] = False  # Whether cached embedding was used

class VerificacionHistorial(BaseModel):
    """Response model for verification history entry."""
    id: int
    dni: str
    similarity: float
    pad_result: str
    decision: str
    timestamp: datetime
    usuario_id: Optional[int] = None
    centro_id: Optional[int] = None
    
    # Details & Logs
    tiempo_procesamiento_ms: Optional[int] = None
    pad_score: Optional[float] = None
    pad_detalles: Optional[Dict[str, Any]] = None
    motivo_rechazo: Optional[str] = None
    
    # Computed fields (filled by router)
    operador_nombre: Optional[str] = None
    centro_nombre: Optional[str] = None
    
    class Config:
        from_attributes = True

# =============================================================================
# SYSTEM MODELS
# =============================================================================

class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    database: str
    ml_model: str
    version: str = "1.0.0"

class ErrorResponse(BaseModel):
    """Error response model."""
    detail: str

# =============================================================================
# ADMIN BULK ENROLLMENT MODELS
# =============================================================================

class PersonaBulkData(BaseModel):
    """Single person data for bulk enrollment."""
    dni: str
    nombres: str
    apellidos: str
    fecha_nacimiento: Optional[date] = None
    direccion: Optional[str] = None
    imagen: str = Field(..., description="Base64 encoded image")

class BulkEnrollRequest(BaseModel):
    """Request for bulk person enrollment."""
    personas: List[PersonaBulkData]

class BulkEnrollResult(BaseModel):
    """Result for single person in bulk enrollment."""
    dni: str
    success: bool
    error: Optional[str] = None

class BulkEnrollResponse(BaseModel):
    """Response for bulk enrollment operation."""
    total: int
    successful: int
    failed: int
    results: List[BulkEnrollResult]

# =============================================================================
# IMAGE COMPARISON MODELS
# =============================================================================

class CompareImagesRequest(BaseModel):
    """Request to compare two images."""
    imagen1: str = Field(..., description="Base64 encoded first image")
    imagen2: str = Field(..., description="Base64 encoded second image")

class CompareImagesResponse(BaseModel):
    """Response with comparison results."""
    similarity: float
    is_match: bool
    pad_result1: str
    pad_confidence1: float
    pad_result2: str
    pad_confidence2: float

# =============================================================================
# DASHBOARD METRICS MODELS
# =============================================================================

class VerificacionPorHora(BaseModel):
    """Verification count by hour."""
    hora: str
    cantidad: int

class DistribucionDecision(BaseModel):
    """Decision distribution."""
    decision: str
    cantidad: int

class ParticipacionMetrics(BaseModel):
    """Voter participation metrics."""
    total_padron: int
    total_votos: int
    porcentaje: float
    pendientes: int

class OperadorRanking(BaseModel):
    """Operator performance ranking."""
    id: int
    nombre: str
    verificaciones: int
    tasa_aceptacion: float

class DashboardMetrics(BaseModel):
    """Dashboard metrics response."""
    # Context info
    nombre_centro: Optional[str] = None
    fecha_datos: Optional[str] = None
    
    # General stats
    total_verificaciones: int
    tasa_aceptacion: float
    usuarios_activos: int
    centros_activos: Optional[int] = None
    
    # Voter participation
    participacion: ParticipacionMetrics
    
    # Time series
    verificaciones_por_hora: List[VerificacionPorHora]
    
    # Distributions
    distribucion_decisiones: List[DistribucionDecision]
    
    # Rankings (optional based on role)
    ranking_operadores: Optional[List[OperadorRanking]] = None
    
    error_code: Optional[str] = None
