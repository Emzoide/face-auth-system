-- Create Centros de Votacion table
CREATE TABLE IF NOT EXISTS centros_votacion (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    direccion VARCHAR(200),
    distrito VARCHAR(100),
    provincia VARCHAR(100),
    departamento VARCHAR(100),
    activo BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Usuarios table (Users/Operators)
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(200) NOT NULL,
    nombre_completo VARCHAR(100) NOT NULL,
    rol VARCHAR(20) NOT NULL CHECK (rol IN ('ADMIN', 'SUPERVISOR', 'OPERADOR')),
    centro_id INTEGER REFERENCES centros_votacion(id),
    activo BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Sesiones table (Active Sessions)
CREATE TABLE IF NOT EXISTS sesiones (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES usuarios(id),
    token_hash VARCHAR(200) NOT NULL,
    ip_address VARCHAR(45),
    user_agent VARCHAR(200),
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Extend Personas table
ALTER TABLE personas 
ADD COLUMN IF NOT EXISTS nombres VARCHAR(100),
ALTER TABLE personas ADD COLUMN IF NOT EXISTS apellidos VARCHAR(100),
ALTER TABLE personas ADD COLUMN IF NOT EXISTS fecha_nacimiento DATE,
ALTER TABLE personas ADD COLUMN IF NOT EXISTS direccion VARCHAR(200),
ALTER TABLE personas ADD COLUMN IF NOT EXISTS registrado_por INTEGER REFERENCES usuarios(id);

-- Extend Verificaciones table
ALTER TABLE verificaciones
ADD COLUMN IF NOT EXISTS usuario_id INTEGER REFERENCES usuarios(id),
ALTER TABLE verificaciones ADD COLUMN IF NOT EXISTS centro_id INTEGER REFERENCES centros_votacion(id);

-- Create initial admin user (password: admin123)
-- Hash is for 'admin123' generated with bcrypt
INSERT INTO usuarios (username, password_hash, nombre_completo, rol, activo)
VALUES ('admin', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'Administrador Sistema', 'ADMIN', TRUE)
ON CONFLICT (username) DO NOTHING;
