"""
SQLAlchemy Database Models
Defines the database schema for personas and verificaciones tables.
"""
from datetime import datetime
from sqlalchemy import Column, String, Float, LargeBinary, DateTime, Integer, Boolean, ForeignKey, Date, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class CentroVotacion(Base):
    __tablename__ = 'centros_votacion'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(100), nullable=False)
    direccion = Column(String(200))
    distrito = Column(String(100))
    provincia = Column(String(100))
    departamento = Column(String(100))
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<CentroVotacion(id={self.id}, nombre='{self.nombre}')>"

class Usuario(Base):
    __tablename__ = 'usuarios'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(200), nullable=False)
    nombre_completo = Column(String(100), nullable=False)
    rol = Column(String(20), nullable=False)  # ADMIN, SUPERVISOR, OPERADOR
    centro_id = Column(Integer, ForeignKey('centros_votacion.id'), nullable=True)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    centro = relationship("CentroVotacion")

    def __repr__(self):
        return f"<Usuario(username='{self.username}', rol='{self.rol}')>"

class Sesion(Base):
    __tablename__ = 'sesiones'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('usuarios.id'), nullable=False)
    token_hash = Column(String(200), nullable=False)
    ip_address = Column(String(45))
    user_agent = Column(String(200))
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Persona(Base):
    """
    Person table for storing registered identities.
    """
    __tablename__ = 'personas'
    
    dni = Column(String(20), primary_key=True, index=True)
    embedding = Column(JSON, nullable=False)  # 512-dim vector stored as JSON list
    imagen = Column(LargeBinary, nullable=True)  # Original image bytes
    cached_embedding = Column(JSON, nullable=True)  # Cached embedding from successful verification
    
    # Personal data extensions
    nombres = Column(String(100))
    apellidos = Column(String(100))
    fecha_nacimiento = Column(Date)
    direccion = Column(String(200))
    registrado_por = Column(Integer, ForeignKey('usuarios.id'), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<Persona(dni='{self.dni}')>"


class Verificacion(Base):
    """
    Verification log table for audit trail.
    """
    __tablename__ = 'verificaciones'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    dni = Column(String(20), nullable=False, index=True)
    similarity = Column(Float, nullable=False)
    pad_result = Column(String(10), nullable=False)  # "real" or "fake"
    decision = Column(String(100), nullable=False)  # "ACCEPT" or "REJECT"
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Audit extensions
    usuario_id = Column(Integer, ForeignKey('usuarios.id'), nullable=True)
    centro_id = Column(Integer, ForeignKey('centros_votacion.id'), nullable=True)
    
    # Performance metrics (NEW)
    tiempo_procesamiento_ms = Column(Integer, nullable=True)  # Total processing time
    pad_score = Column(Float, nullable=True)  # Original PAD confidence score
    imagenes_procesadas = Column(Integer, default=1)  # Number of images analyzed
    modelo_version = Column(String(20), default="1.0.0")  # ML model version
    motivo_rechazo = Column(String(200), nullable=True)  # Rejection reason if REJECT
    embedding_cacheado = Column(Boolean, default=False)  # If cached embedding was used
    
    # Client info (NEW)
    ip_cliente = Column(String(45), nullable=True)
    dispositivo = Column(String(200), nullable=True)
    
    # Detailed Audit (NEW)
    pad_detalles = Column(JSON, nullable=True)  # Detailed PAD scores
    imagen_capturada = Column(String(255), nullable=True)  # Path to saved image file
    
    usuario = relationship("Usuario")
    centro = relationship("CentroVotacion")
    
    def __repr__(self):
        return f"<Verificacion(id={self.id}, dni='{self.dni}', decision='{self.decision}')>"


class LogAuditoria(Base):
    """
    Audit log for system events tracking.
    """
    __tablename__ = 'logs_auditoria'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    nivel = Column(String(10), nullable=False)  # INFO, WARNING, ERROR, CRITICAL
    tipo_evento = Column(String(50), nullable=False, index=True)
    
    # References
    usuario_id = Column(Integer, ForeignKey('usuarios.id'), nullable=True)
    centro_id = Column(Integer, ForeignKey('centros_votacion.id'), nullable=True)
    
    # Details
    descripcion = Column(Text, nullable=False)
    datos_json = Column(JSON, nullable=True)  # Extra metadata
    ip_origen = Column(String(45), nullable=True)
    dispositivo = Column(String(200), nullable=True)
    
    usuario = relationship("Usuario")
    centro = relationship("CentroVotacion")
    
    def __repr__(self):
        return f"<LogAuditoria(id={self.id}, tipo='{self.tipo_evento}', nivel='{self.nivel}')>"


class Votante(Base):
    """
    Electoral roll (padrón) for voter tracking.
    """
    __tablename__ = 'votantes'
    
    dni = Column(String(20), primary_key=True, index=True)
    nombres = Column(String(100), nullable=False)
    apellidos = Column(String(100), nullable=False)
    
    # Assignment
    centro_id = Column(Integer, ForeignKey('centros_votacion.id'), nullable=False)
    mesa_numero = Column(Integer, nullable=True)
    
    # Status
    registrado_biometrico = Column(Boolean, default=False)
    ha_votado = Column(Boolean, default=False, index=True)
    fecha_voto = Column(DateTime, nullable=True)
    verificado_por = Column(Integer, ForeignKey('usuarios.id'), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    centro = relationship("CentroVotacion")
    verificador = relationship("Usuario")
    
    def __repr__(self):
        return f"<Votante(dni='{self.dni}', ha_votado={self.ha_votado})>"


class AlertaConfig(Base):
    """
    Configuration for intelligent alerts.
    """
    __tablename__ = 'alertas_config'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tipo = Column(String(50), nullable=False)  # TASA_RECHAZO_ALTA, ATAQUE_PAD, INACTIVIDAD
    umbral = Column(Float, nullable=True)
    centro_id = Column(Integer, ForeignKey('centros_votacion.id'), nullable=True)
    activo = Column(Boolean, default=True)
    descripcion = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    centro = relationship("CentroVotacion")

