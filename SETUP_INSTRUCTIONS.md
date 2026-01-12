# Database Setup Instructions

## ✅ UnicodeDecodeError Fixed!

El problema de encoding ha sido resuelto exitosamente.

## Opción 1: Crear Usuario Dedicado (Recomendado)

### Paso 1: Ejecutar el script SQL

Abre **pgAdmin** o **psql** con el usuario **postgres** (superusuario) y ejecuta:

```bash
psql -U postgres -f create_db_user.sql
```

O copia y pega el contenido de `create_db_user.sql` en pgAdmin.

### Paso 2: Actualizar configuración

Actualiza el archivo `.env` con las nuevas credenciales:

```env
DATABASE_URL=postgresql://face_auth_user:FaceAuth2024!@localhost:5432/face_auth
```

### Paso 3: Inicializar tablas

```bash
python init_tables.py
```

---

## Opción 2: Usar Usuario Enrique

### Paso 1: Crear la base de datos manualmente

Ejecuta con un superusuario (postgres):

```sql
CREATE DATABASE face_auth OWNER Enrique;
GRANT ALL PRIVILEGES ON DATABASE face_auth TO Enrique;
```

### Paso 2: Inicializar tablas

```bash
python init_tables.py
```

---

## Verificar Instalación

```bash
# Probar conexión
python test_db_connection.py

# Iniciar servidor
python -m uvicorn api.main:app --reload
```

Accede a: http://localhost:8000
