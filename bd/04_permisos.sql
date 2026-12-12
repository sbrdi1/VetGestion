-- =====================================================================
-- VetGestion · Base de datos
-- Script 04: Privilegios del usuario de aplicacion
-- Motor: PostgreSQL 17 · Esquema: public
--
-- El script se ejecuta al final, con el superusuario, y puede repetirse
-- cuantas veces sea necesario (no crea objetos, solo asigna permisos).
--
-- Principio de minimo privilegio: vetgestion_app no es propietario de las
-- tablas ni de los procedimientos, por lo que no puede modificar la
-- logica de negocio desde la aplicacion, solo consultar y operar datos.
-- =====================================================================

\set ON_ERROR_STOP on

SELECT format('GRANT CONNECT ON DATABASE %I TO vetgestion_app', current_database()) \gexec
GRANT USAGE ON SCHEMA public TO vetgestion_app;

-- Lectura y escritura de las tablas del dominio.
-- REFERENCES se incluye porque Django crea claves foraneas desde sus tablas
-- internas (por ejemplo django_admin_log) hacia la tabla usuario.
GRANT SELECT, INSERT, UPDATE, DELETE, REFERENCES ON
    rol,
    usuario,
    especialidad,
    profesional,
    propietario,
    especie,
    mascota,
    estado_cita,
    cita,
    atencion,
    vacuna
TO vetgestion_app;

-- La bitacora es un registro de solo agregado: la aplicacion inserta cada
-- movimiento, pero no puede alterar ni borrar lo ya escrito.
GRANT SELECT, INSERT, REFERENCES ON bitacora TO vetgestion_app;
REVOKE UPDATE, DELETE, TRUNCATE ON bitacora FROM vetgestion_app;

-- Tablas internas creadas por Django; ejecutar después de inicializar_bd/migrate.
GRANT SELECT, INSERT, UPDATE, DELETE ON django_session, django_admin_log,
    usuario_groups, usuario_user_permissions TO vetgestion_app;
GRANT SELECT ON auth_group, auth_permission, auth_group_permissions,
    django_content_type, django_migrations TO vetgestion_app;

-- Uso de las secuencias (identidad) y de las vistas de apoyo
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO vetgestion_app;
GRANT SELECT ON vw_citas_agenda, vw_historial_completo TO vetgestion_app;

-- Ejecucion de los procedimientos almacenados y funciones de negocio.
-- Se revocan primero a PUBLIC porque PostgreSQL concede EXECUTE a PUBLIC en
-- cada FUNCTION creada; sin esta revocacion cualquier rol podria invocar los
-- procedimientos de negocio.
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO vetgestion_app;

-- Objetos futuros: evita rehacer los permisos si el esquema crece
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE, REFERENCES ON TABLES TO vetgestion_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO vetgestion_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT EXECUTE ON FUNCTIONS TO vetgestion_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;

-- Verificacion: tras aplicar las migraciones, el rol no debe poder crear
-- objetos nuevos en el esquema. Durante la primera migracion este permiso
-- se restituye con: GRANT CREATE ON SCHEMA public TO vetgestion_app;
REVOKE CREATE ON SCHEMA public FROM vetgestion_app;
