-- =====================================================================
-- VetGestion · Base de datos
-- Script 00: Creacion de la base de datos y del usuario de aplicacion
-- Motor: PostgreSQL 17 · Esquema: public
-- Ejecutar con el superusuario (postgres) una unica vez.
-- =====================================================================

\set ON_ERROR_STOP on

-- Creacion de la base de datos de la aplicacion
SELECT 'CREATE DATABASE vetgestion ENCODING ''UTF8'''
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'vetgestion')
\gexec

-- Creacion del rol de aplicacion con minimo privilegio
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vetgestion_app') THEN
        CREATE ROLE vetgestion_app LOGIN;
    END IF;
END
$$;

-- El usuario de aplicacion necesita poder crear bases de prueba,
-- pero no debe ser superusuario ni crear otros roles
ALTER ROLE vetgestion_app WITH NOSUPERUSER NOCREATEROLE NOBYPASSRLS NOCREATEDB LOGIN;
-- Establecer una contraseña privada con: \password vetgestion_app
-- El rol de aplicación de producción nunca crea bases; QA usa un rol separado.

-- Privilegios sobre la base recien creada
\connect vetgestion

REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE vetgestion TO vetgestion_app;

-- El permiso CREATE es temporal: lo necesita Django para crear sus tablas
-- internas (django_migrations, auth_*, contenttypes_*). El script
-- 04_permisos.sql lo revoca una vez aplicadas las migraciones.
GRANT USAGE, CREATE ON SCHEMA public TO vetgestion_app;
