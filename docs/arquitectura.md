# Arquitectura del Sistema

## Descripción General

El sistema sigue una arquitectura de capas modular, separando claramente la lógica de negocio, el acceso a datos y los componentes de Machine Learning.

## Componentes Principales

### 1. API (FastAPI)
- **Routers**: `registrar.py` y `verificar.py` manejan los endpoints HTTP.
- **Services**: Capa intermedia que orquesta la lógica.
  - `face_service.py`: Maneja el flujo de reconocimiento facial.
  - `pad_service.py`: Maneja la detección de ataques.
  - `db_service.py`: Abstrae las operaciones de base de datos.

### 2. Machine Learning Core (`/ml`)
- **ArcFace Loader**: Singleton que gestiona el modelo `buffalo_l` de InsightFace para detección y extracción de características (vector de 512 dimensiones).
- **PAD Model**: Implementación propia basada en análisis de textura (LBP - Local Binary Patterns), distribución de color (YCrCb) y detección de reflejos especulares.
- **Similarity**: Cálculo de similitud coseno para comparación de embeddings.

### 3. Base de Datos (PostgreSQL)
- **Tabla `personas`**: Almacena DNI, embedding (array float) y la imagen de referencia.
- **Tabla `verificaciones`**: Log de auditoría con resultados de similitud, PAD y decisión final.

### 4. Frontend
- Interfaz ligera renderizada desde el servidor (Server-Side Rendering) usando Jinja2.
- JavaScript vanilla para manejo de formularios asíncronos y previsualización de imágenes.

## Flujo de Verificación

1. **Recepción**: API recibe imagen en Base64.
2. **Preprocesamiento**: Decodificación y validación de calidad.
3. **Extracción**: ArcFace detecta el rostro y genera el embedding.
4. **Comparación**: Se calcula la similitud coseno contra el embedding almacenado.
   - Umbral de aceptación: 0.5 (configurable).
5. **Análisis PAD**: Se ejecuta el detector de liveness sobre la imagen.
   - Umbral de realidad: 0.35 (configurable).
6. **Decisión**: Se acepta SOLO si (Similitud > Umbral) Y (PAD == "real").
7. **Persistencia**: Se guarda el resultado en el historial.
