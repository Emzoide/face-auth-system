"""
FastAPI Main Application
Entry point for the Face Authentication System.
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy import text

from fastapi.middleware.cors import CORSMiddleware

from api.routers import registrar, verificar, auth, centros, usuarios, admin, estadisticas, historial, logs, benchmark
from api.routers import websocket as websocket_router
from api.services.db_service import init_database, get_all_verificaciones, SessionLocal
from api.models.request_models import HealthResponse

# Get base directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup: Initialize database
    print("Initializing database...")
    init_database()
    print("Database initialized.")
    yield
    # Shutdown
    print("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Face Authentication System",
    description="Face verification system with Presentation Attack Detection (PAD)",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_path = os.path.join(BASE_DIR, "frontend", "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")

# Setup templates
templates_path = os.path.join(BASE_DIR, "frontend", "templates")
templates = Jinja2Templates(directory=templates_path) if os.path.exists(templates_path) else None


# Include routers
app.include_router(auth.router)
app.include_router(centros.router)
app.include_router(usuarios.router)
app.include_router(admin.router)
app.include_router(registrar.router)
app.include_router(verificar.router)
app.include_router(estadisticas.router)
app.include_router(historial.router)
app.include_router(logs.router)
app.include_router(benchmark.router)
app.include_router(websocket_router.router)


@app.get("/api/test")
def test_simple():
    """ENDPOINT DE PRUEBA - SI VES ESTO, EL SERVIDOR FUNCIONA"""
    return {"status": "SERVIDOR FUNCIONANDO", "timestamp": "2025-12-11 00:32"}


@app.get("/api/debug_main")
def debug_main():
    return {"message": "Main file is active", "routes": [r.path for r in app.routes if hasattr(r, "path")]}

@app.get("/api/salud", response_model=HealthResponse, tags=["health"])
def health_check():
    """
    Health check endpoint.
    Returns system status.
    """
    # Check database
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        db_status = "connected"
    except Exception:
        db_status = "disconnected"
    
    # Check ML model
    try:
        from ml.arcface_loader import get_face_app
        get_face_app()
        ml_status = "loaded"
    except Exception:
        ml_status = "not_loaded"
    
    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        database=db_status,
        ml_model=ml_status,
        version="1.0.0"
    )


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def root(request: Request):
    """Serve the main panel page."""
    if templates is None:
        return HTMLResponse(content="<h1>Face Auth System</h1><p>API running. Templates not found.</p>")
    
    # Get recent verifications for history table
    try:
        db = SessionLocal()
        verificaciones = get_all_verificaciones(db, limit=20)
        db.close()
    except Exception:
        verificaciones = []
    
    return templates.TemplateResponse(
        "panel.html",
        {
            "request": request,
            "verificaciones": verificaciones
        }
    )




@app.middleware("http")
async def catch_exceptions_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as e:
        import traceback
        from fastapi.responses import JSONResponse
        error_trace = traceback.format_exc()
        print(f"\n\n=== MIDDLEWARE ERROR ===\n{error_trace}")
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={"error": "Internal Server Error", "detail": str(e), "trace": error_trace.split("\n")}
        )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    import traceback
    from fastapi.responses import JSONResponse
    error_trace = traceback.format_exc()
    print(f"\n\n=== GLOBAL EXCEPTION ===\n{error_trace}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal Server Error", "detail": str(exc), "trace": error_trace.split("\n")}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
