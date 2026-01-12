# Documentación de Endpoints

## Registro

### `POST /api/registrar_persona`

Registra una nueva identidad en el sistema.

**Body (JSON):**
```json
{
  "dni": "12345678",
  "imagen": "base64_string..."
}
```

**Respuestas:**
- `200 OK`: Registro exitoso.
- `400 Bad Request`: No se detectó rostro o imagen inválida.
- `409 Conflict`: El DNI ya está registrado.

---

## Verificación

### `POST /api/verificar`

Realiza la autenticación biométrica de una persona.

**Body (JSON):**
```json
{
  "dni": "12345678",
  "imagen": "base64_string..."
}
```

**Respuestas:**
- `200 OK`: Proceso completado.
  ```json
  {
    "dni": "12345678",
    "similarity": 0.8523,
    "pad": "real",
    "decision": "ACCEPT",
    "message": "Verification successful"
  }
  ```
  - `decision`: "ACCEPT" o "REJECT".
  - `pad`: "real" o "fake".

- `404 Not Found`: DNI no registrado.
- `400 Bad Request`: Imagen inválida.

---

## Información

### `GET /api/persona/{dni}`
Obtiene datos básicos de una persona registrada (fecha registro, si tiene foto).

### `GET /api/historial`
Obtiene las últimas verificaciones realizadas.
Parámetro `limit` opcional.

### `GET /api/salud`
Check de estado de conexión a BD y carga de modelos ML.
