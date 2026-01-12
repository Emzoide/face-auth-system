# Sistema de Autenticación Facial Biométrica

Sistema completo de verificación de identidad mediante reconocimiento facial con detección de ataques de presentación (PAD - Presentation Attack Detection).

## 🎯 Características

- ✅ **Reconocimiento Facial** con ArcFace (99.8% precisión)
- ✅ **Detección Anti-Spoofing (PAD)** - Rechaza fotos en pantalla, impresiones
- ✅ **API REST** con FastAPI
- ✅ **Frontend Web** con React + TypeScript
- ✅ **App Móvil** con React Native + Expo
- ✅ **Base de Datos** PostgreSQL
- ✅ **Auditoría Completa** - Historial detallado de verificaciones
- ✅ **Multi-rol** - Admin, Supervisor, Operador

## 📋 Requisitos del Sistema

### Hardware Mínimo
- **CPU:** Intel i5 o equivalente (recomendado: i7 o superior)
- **RAM:** 8 GB (recomendado: 16 GB)
- **GPU:** Opcional pero recomendado para mejor rendimiento
- **Almacenamiento:** 5 GB libres

### Software
- **Python:** 3.9 - 3.11
- **Node.js:** 18.x o superior
- **PostgreSQL:** 14.x o superior
- **Git:** 2.x

## 🚀 Instalación

### 1. Clonar el Repositorio

```bash
git clone https://github.com/TU_USUARIO/face-auth-system.git
cd face-auth-system
```

### 2. Backend (FastAPI)

```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno virtual
# Windows:
.\venv\Scripts\Activate.ps1
# Linux/Mac:
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Descargar modelos de ML (si no están incluidos)
# Los modelos se descargan automáticamente en el primer uso
```

### 3. Base de Datos PostgreSQL

```bash
# Crear base de datos
createdb face_auth_db

# O usando psql:
psql -U postgres
CREATE DATABASE face_auth_db;
\q
```

**Configurar variables de entorno:**

Crear archivo `.env` en la raíz del proyecto:

```env
# Database
DATABASE_URL=postgresql://postgres:tu_password@localhost:5432/face_auth_db

# Security
SECRET_KEY=tu_clave_secreta_muy_larga_y_segura_aqui
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS (ajustar según tu dominio)
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:19006
```

**Inicializar base de datos:**

```bash
python -m api.init_db
```

Esto creará:
- Todas las tablas necesarias
- Usuario admin por defecto (usuario: `admin`, contraseña: `admin123`)

### 4. Frontend Web (React)

```bash
cd electoral-frontend

# Instalar dependencias
npm install

# Configurar API URL
# Editar src/services/api.ts y ajustar baseURL si es necesario

# Iniciar en desarrollo
npm run dev
```

Acceder a: `http://localhost:3000`

### 5. App Móvil (React Native + Expo)

```bash
cd face_auth_mobile

# Instalar dependencias
npm install

# Configurar API URL
# Editar src/services/api.ts y cambiar API_URL a la IP de tu servidor

# Iniciar Expo
npm start
```

Escanear el código QR con la app Expo Go en tu móvil.

## 🔧 Configuración Avanzada

### Ajustar Umbrales de Verificación

Editar `api/routers/verificar.py`:

```python
SIMILARITY_THRESHOLD = 0.5  # Umbral de similitud facial (0-1)
PAD_THRESHOLD = 0.55        # Umbral anti-spoofing (0-1)
```

### Pesos del Modelo PAD

Editar `ml/pad_model.py` línea ~220:

```python
final_score = (
    0.15 * texture_score +
    0.10 * color_score +
    0.05 * reflection_score + 
    0.10 * lbp_score +
    0.30 * moire_score +      # Detecta píxeles de pantalla
    0.30 * border_score       # Detecta marcos de dispositivos
)
```

## 🏃 Ejecución en Producción

### Backend

```bash
# Activar entorno virtual
.\venv\Scripts\Activate.ps1

# Iniciar con Uvicorn
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Frontend Web

```bash
cd electoral-frontend
npm run build
# Servir con nginx o similar
```

### Configurar HTTPS (Recomendado)

Usar nginx como reverse proxy con Let's Encrypt para SSL.

## 📊 Estructura del Proyecto

```
face_auth_system/
├── api/                    # Backend FastAPI
│   ├── models/            # Modelos de BD y Pydantic
│   ├── routers/           # Endpoints de la API
│   ├── services/          # Lógica de negocio
│   └── main.py            # Aplicación principal
├── ml/                     # Modelos de Machine Learning
│   ├── pad_model.py       # Detección anti-spoofing
│   └── face_recognition.py # Reconocimiento facial
├── storage/               # Almacenamiento de imágenes
│   ├── capturas/          # Imágenes de verificación
│   └── registros/         # Imágenes de registro
├── electoral-frontend/    # Frontend web React
└── face_auth_mobile/      # App móvil React Native
```

## 🔄 Actualizar desde Git

```bash
# Obtener últimos cambios
git fetch origin
git pull origin main

# Actualizar dependencias backend
pip install -r requirements.txt

# Actualizar dependencias frontend
cd electoral-frontend && npm install
cd ../face_auth_mobile && npm install

# Reiniciar servicios
```

## 🐛 Solución de Problemas

### Error: "No module named 'insightface'"

```bash
pip install insightface onnxruntime
```

### Error: "Database connection failed"

Verificar que PostgreSQL esté corriendo y las credenciales en `.env` sean correctas.

### Error: "PAD model not found"

Los modelos se descargan automáticamente. Si falla, verificar conexión a internet.

### Rostros reales siendo rechazados

Ajustar `PAD_THRESHOLD` en `api/routers/verificar.py` (bajar a 0.50-0.52).

### Fotos en pantalla siendo aceptadas

Ajustar `PAD_THRESHOLD` (subir a 0.58-0.60) o revisar pesos en `ml/pad_model.py`.

## 📝 Credenciales por Defecto

**Admin:**
- Usuario: `admin`
- Contraseña: `admin123`

⚠️ **IMPORTANTE:** Cambiar la contraseña del admin inmediatamente después de la instalación.

## 🔐 Seguridad

- Cambiar `SECRET_KEY` en `.env` a un valor único y seguro
- Usar HTTPS en producción
- Configurar CORS apropiadamente
- Cambiar contraseñas por defecto
- Mantener dependencias actualizadas

## 📄 Licencia

Proyecto de tesis - Uso académico

## 👥 Autor

Desarrollado como parte de proyecto de tesis

## 📞 Soporte

Para problemas o preguntas, crear un issue en GitHub.
