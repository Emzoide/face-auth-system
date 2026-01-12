-- SQL Script to create a dedicated user for Face Authentication System
-- Run this with a superuser account (e.g., postgres)

-- Create the user with password
CREATE USER face_auth_user WITH PASSWORD 'FaceAuth2024!';

-- Grant permission to create databases
ALTER USER face_auth_user CREATEDB;

-- Create the database
CREATE DATABASE face_auth OWNER face_auth_user;

-- Connect to the face_auth database and grant all privileges
\c face_auth

-- Grant all privileges on the database
GRANT ALL PRIVILEGES ON DATABASE face_auth TO face_auth_user;

-- Grant all privileges on all tables in public schema
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO face_auth_user;

-- Grant all privileges on all sequences in public schema
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO face_auth_user;

-- Grant usage and create on schema
GRANT USAGE, CREATE ON SCHEMA public TO face_auth_user;

-- Set default privileges for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO face_auth_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO face_auth_user;

-- Display success message
\echo 'User face_auth_user created successfully with all permissions!'
\echo 'Database URL: postgresql://face_auth_user:FaceAuth2024!@localhost:5432/face_auth'
