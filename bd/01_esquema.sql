-- =====================================================================
-- VetGestion · Base de datos
-- Script 01: Esquema relacional normalizado (3FN)
-- Motor: PostgreSQL 17 · Esquema: public
--
-- Normalizacion aplicada:
--   1FN  Atributos atomicos, sin grupos repetidos.
--   2FN  Atributos no clave dependen de la clave completa de su tabla.
--   3FN  Sin dependencias transitivas entre atributos no clave.
--
-- Convencion: tablas en singular, claves primarias "id", claves foraneas
-- con el nombre de la tabla referenciada, fechas en formato ISO.
--
-- Marcas de tiempo: las columnas que guardan el instante en que ocurre un
-- evento (creado_en, fecha de bitacora, date_joined, last_login) usan
-- TIMESTAMPTZ porque la aplicacion trabaja con USE_TZ = True. Las fechas y
-- horas de la atencion clinica (cita.fecha, cita.hora, atencion.fecha,
-- vacuna.fecha_aplicacion) son DATE y TIME porque describen el momento
--lector del consultorio, no un instante absoluto.
-- =====================================================================

-- Solo instalación inicial. Una base existente se actualiza por migraciones.
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM pg_tables WHERE schemaname = 'public') THEN
        RAISE EXCEPTION 'Instalacion abortada: el esquema public no esta vacio';
    END IF;
END $$;

-- ---------------------------------------------------------------------
-- Tabla: rol
-- Catálogo de perfiles de acceso definidos en el proyecto.
-- ---------------------------------------------------------------------
CREATE TABLE rol (
    id          SERIAL PRIMARY KEY,
    nombre      VARCHAR(30) NOT NULL UNIQUE,
    descripcion VARCHAR(120) NOT NULL
);

COMMENT ON TABLE rol IS 'Perfiles de acceso de la aplicacion';

-- ---------------------------------------------------------------------
-- Tabla: usuario
-- Cuentas de acceso. El hash de contrasena se genera con el algoritmo
-- PBKDF2-SHA256 de Django (iteraciones y sal por usuario).
-- ---------------------------------------------------------------------
CREATE TABLE usuario (
    id              SERIAL PRIMARY KEY,
    password        VARCHAR(128) NOT NULL,
    last_login      TIMESTAMPTZ NULL,
    is_superuser    BOOLEAN NOT NULL DEFAULT FALSE,
    username        VARCHAR(60) NOT NULL UNIQUE,
    first_name      VARCHAR(80) NOT NULL DEFAULT '',
    last_name       VARCHAR(80) NOT NULL DEFAULT '',
    email           VARCHAR(120) NOT NULL DEFAULT '',
    is_staff        BOOLEAN NOT NULL DEFAULT FALSE,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    date_joined     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    telefono        VARCHAR(20) NOT NULL DEFAULT '',
    rol_id          INTEGER NOT NULL REFERENCES rol(id) ON DELETE RESTRICT,
    CONSTRAINT usuario_rol_obligatorio CHECK (rol_id IS NOT NULL)
);

CREATE INDEX idx_usuario_rol ON usuario(rol_id);

COMMENT ON TABLE usuario IS 'Cuentas de acceso al sistema con su rol asignado';

-- ---------------------------------------------------------------------
-- Tabla: especialidad
-- Especialidad profesional de los veterinarios.
-- ---------------------------------------------------------------------
CREATE TABLE especialidad (
    id          SERIAL PRIMARY KEY,
    nombre      VARCHAR(60) NOT NULL UNIQUE,
    descripcion VARCHAR(200) NOT NULL DEFAULT ''
);

-- ---------------------------------------------------------------------
-- Tabla: profesional
-- Veterinarios y profesionales de la clinica. Puede o no tener cuenta.
-- ---------------------------------------------------------------------
CREATE TABLE profesional (
    id              SERIAL PRIMARY KEY,
    usuario_id      INTEGER NULL UNIQUE REFERENCES usuario(id) ON DELETE SET NULL,
    nombre          VARCHAR(80) NOT NULL,
    apellido        VARCHAR(80) NOT NULL,
    especialidad_id INTEGER NULL REFERENCES especialidad(id) ON DELETE SET NULL,
    telefono        VARCHAR(20) NOT NULL DEFAULT '',
    activo          BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_profesional_especialidad ON profesional(especialidad_id);

-- ---------------------------------------------------------------------
-- Tabla: propietario
-- Dueños de las mascotas registradas en la clinica.
-- ---------------------------------------------------------------------
CREATE TABLE propietario (
    id          SERIAL PRIMARY KEY,
    nombre      VARCHAR(80) NOT NULL,
    apellido    VARCHAR(80) NOT NULL,
    rut         VARCHAR(15) NOT NULL UNIQUE,
    telefono    VARCHAR(20) NOT NULL,
    email       VARCHAR(120) NULL UNIQUE,
    direccion   VARCHAR(200) NOT NULL DEFAULT '',
    creado_en   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_propietario_nombre ON propietario(apellido, nombre);

-- ---------------------------------------------------------------------
-- Tabla: especie
-- Catálogo de especies atendidas.
-- ---------------------------------------------------------------------
CREATE TABLE especie (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(40) NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- Tabla: mascota
-- Cada mascota pertenece a un propietario registrado.
-- ---------------------------------------------------------------------
CREATE TABLE mascota (
    id              SERIAL PRIMARY KEY,
    nombre          VARCHAR(80) NOT NULL,
    especie_id      INTEGER NOT NULL REFERENCES especie(id) ON DELETE RESTRICT,
    raza            VARCHAR(60) NOT NULL DEFAULT '',
    fecha_nacimiento DATE NULL,
    sexo            VARCHAR(12) NOT NULL DEFAULT 'No informado',
    color           VARCHAR(40) NOT NULL DEFAULT '',
    microchip       VARCHAR(40) NULL UNIQUE,
    peso_kg         NUMERIC(5,2) NULL,
    propietario_id  INTEGER NOT NULL REFERENCES propietario(id) ON DELETE RESTRICT,
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT mascota_peso_positivo CHECK (peso_kg IS NULL OR peso_kg > 0),
    CONSTRAINT mascota_sexo_valido CHECK (sexo IN ('Macho', 'Hembra', 'No informado'))
);

CREATE INDEX idx_mascota_propietario ON mascota(propietario_id);
CREATE INDEX idx_mascota_nombre ON mascota(nombre);

-- ---------------------------------------------------------------------
-- Tabla: estado_cita
-- Estados permitidos en el ciclo de vida de una cita.
-- ---------------------------------------------------------------------
CREATE TABLE estado_cita (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(30) NOT NULL UNIQUE,
    color   VARCHAR(20) NOT NULL DEFAULT 'secondary'
);

-- ---------------------------------------------------------------------
-- Tabla: cita
-- Agendamiento entre una mascota y un profesional en una fecha y hora.
-- El bloqueo de horarios se valida en el procedimiento sp_registrar_cita.
-- ---------------------------------------------------------------------
CREATE TABLE cita (
    id              SERIAL PRIMARY KEY,
    mascota_id      INTEGER NOT NULL REFERENCES mascota(id) ON DELETE RESTRICT,
    profesional_id  INTEGER NOT NULL REFERENCES profesional(id) ON DELETE RESTRICT,
    fecha           DATE NOT NULL,
    hora            TIME NOT NULL,
    duracion_min    INTEGER NOT NULL DEFAULT 30,
    motivo          VARCHAR(160) NOT NULL,
    estado_id       INTEGER NOT NULL REFERENCES estado_cita(id) ON DELETE RESTRICT,
    observaciones   TEXT NOT NULL DEFAULT '',
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT cita_duracion_valida CHECK (duracion_min BETWEEN 10 AND 240)
);

CREATE INDEX idx_cita_agenda ON cita(profesional_id, fecha, hora);
CREATE INDEX idx_cita_mascota ON cita(mascota_id);

-- ---------------------------------------------------------------------
-- Tabla: atencion
-- Registro clínico de una atencion veterinaria.
-- ---------------------------------------------------------------------
CREATE TABLE atencion (
    id              SERIAL PRIMARY KEY,
    mascota_id      INTEGER NOT NULL REFERENCES mascota(id) ON DELETE RESTRICT,
    profesional_id  INTEGER NOT NULL REFERENCES profesional(id) ON DELETE RESTRICT,
    cita_id         INTEGER NULL REFERENCES cita(id) ON DELETE SET NULL,
    fecha           DATE NOT NULL DEFAULT CURRENT_DATE,
    diagnostico     VARCHAR(200) NOT NULL,
    tratamiento     TEXT NOT NULL DEFAULT '',
    observaciones   TEXT NOT NULL DEFAULT '',
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_atencion_mascota ON atencion(mascota_id, fecha DESC);

-- ---------------------------------------------------------------------
-- Tabla: vacuna
-- Control de vacunas y proximas dosis.
-- ---------------------------------------------------------------------
CREATE TABLE vacuna (
    id                  SERIAL PRIMARY KEY,
    mascota_id          INTEGER NOT NULL REFERENCES mascota(id) ON DELETE RESTRICT,
    profesional_id      INTEGER NOT NULL REFERENCES profesional(id) ON DELETE RESTRICT,
    nombre              VARCHAR(80) NOT NULL,
    fecha_aplicacion    DATE NOT NULL DEFAULT CURRENT_DATE,
    proxima_dosis       DATE NULL,
    lote                VARCHAR(40) NOT NULL DEFAULT '',
    CONSTRAINT vacuna_fechas_validas CHECK (proxima_dosis IS NULL OR proxima_dosis >= fecha_aplicacion)
);

CREATE INDEX idx_vacuna_vencimiento ON vacuna(proxima_dosis);

-- ---------------------------------------------------------------------
-- Tabla: bitacora
-- Registro de auditoria de las operaciones criticas (RF de seguridad).
-- Se alimenta mediante el disparador trg_bitacora_cita.
-- ---------------------------------------------------------------------
CREATE TABLE bitacora (
    id          SERIAL PRIMARY KEY,
    usuario_id  INTEGER NULL REFERENCES usuario(id) ON DELETE SET NULL,
    accion      VARCHAR(40) NOT NULL,
    entidad     VARCHAR(40) NOT NULL,
    entidad_id  INTEGER NULL,
    detalle     VARCHAR(300) NOT NULL DEFAULT '',
    fecha       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_bitacora_fecha ON bitacora(fecha DESC);

-- ---------------------------------------------------------------------
-- Vistas de apoyo a los reportes y a la agenda
-- ---------------------------------------------------------------------

-- Agenda con los datos de mascota, propietario y profesional, usada por la
-- vista de calendario y por los reportes de la aplicacion.
CREATE VIEW vw_citas_agenda AS
SELECT c.id                AS cita_id,
       c.fecha,
       c.hora,
       c.duracion_min,
       c.motivo,
       c.observaciones,
       e.nombre            AS estado,
       e.color             AS estado_color,
       m.id                AS mascota_id,
       m.nombre            AS mascota,
       me.nombre           AS especie,
       p.id                AS propietario_id,
       p.nombre            AS propietario,
       pr.id               AS profesional_id,
       pr.nombre           AS profesional,
       pr.apellido         AS profesional_apellido,
       esp.nombre          AS especialidad
FROM cita c
    JOIN estado_cita e ON e.id = c.estado_id
    JOIN mascota m ON m.id = c.mascota_id
    JOIN especie me ON me.id = m.especie_id
    JOIN propietario p ON p.id = m.propietario_id
    JOIN profesional pr ON pr.id = c.profesional_id
    LEFT JOIN especialidad esp ON esp.id = pr.especialidad_id;

COMMENT ON VIEW vw_citas_agenda IS 'Vista de la agenda con datos de mascota, propietario y profesional';

-- Historial clínico unificado: atenciones y vacunas de cada mascota.
CREATE VIEW vw_historial_completo AS
SELECT a.mascota_id,
       a.id          AS registro_id,
       'Atencion'::VARCHAR(20) AS tipo,
       a.fecha       AS fecha,
       a.diagnostico AS titulo,
       a.tratamiento AS detalle,
       pr.nombre || ' ' || pr.apellido AS profesional
FROM atencion a
    JOIN profesional pr ON pr.id = a.profesional_id
UNION ALL
SELECT v.mascota_id,
       v.id,
       'Vacuna',
       v.fecha_aplicacion,
       v.nombre,
       COALESCE('Proxima dosis: ' || v.proxima_dosis::TEXT, 'Sin proxima dosis registrada'),
       pr.nombre || ' ' || pr.apellido
FROM vacuna v
    JOIN profesional pr ON pr.id = v.profesional_id;

COMMENT ON VIEW vw_historial_completo IS 'Historial de la mascota con atenciones clinicas y vacunas';

-- Los privilegios del usuario de aplicacion se aplican al final, en el
-- script 04_permisos.sql, para incluir los procedimientos almacenados.
