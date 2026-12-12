-- =====================================================================
-- VetGestion · Base de datos
-- Script 03: Procedimientos almacenados, funciones y disparadores
-- Motor: PostgreSQL 17 · Esquema: public
--
-- En PostgreSQL los procedimientos almacenados se implementan como
-- funciones (PL/pgSQL). Las funciones de tipo SETOF RETURNS TABLE realizan
-- la extraccion de datos y las funciones RETURNS integer/boolean realizan
-- el despliegue de datos, ambas desde la capa de servicios de la aplicacion.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. sp_registrar_cita: despliegue de datos con validacion de horarios.
--    No permite dos citas del mismo profesional que se solapen en tiempo.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION sp_registrar_cita(
    p_mascota_id     INTEGER,
    p_profesional_id INTEGER,
    p_fecha          DATE,
    p_hora           TIME,
    p_motivo         VARCHAR,
    p_duracion_min   INTEGER DEFAULT 30
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_cita_id   INTEGER;
    v_estado_id INTEGER;
    v_conflicto INTEGER;
BEGIN
    IF p_duracion_min IS NULL OR p_duracion_min < 10 THEN
        RAISE EXCEPTION 'La duracion minima de una atencion es de 10 minutos';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM mascota WHERE id = p_mascota_id AND activo) THEN
        RAISE EXCEPTION 'La mascota % no existe o esta inactiva', p_mascota_id;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM profesional WHERE id = p_profesional_id AND activo) THEN
        RAISE EXCEPTION 'El profesional % no existe o esta inactivo', p_profesional_id;
    END IF;

    SELECT id INTO v_estado_id FROM estado_cita WHERE nombre = 'Agendada';
    IF v_estado_id IS NULL THEN
        RAISE EXCEPTION 'No existe el estado inicial de la cita';
    END IF;

    SELECT COUNT(*) INTO v_conflicto
    FROM cita c
        JOIN estado_cita e ON e.id = c.estado_id
    WHERE c.profesional_id = p_profesional_id
      AND c.fecha = p_fecha
      AND e.nombre NOT IN ('Cancelada', 'No asistió', 'No asistio')
      AND (p_hora, p_hora + (p_duracion_min * INTERVAL '1 minute'))
          OVERLAPS (c.hora, c.hora + (c.duracion_min * INTERVAL '1 minute'));

    IF v_conflicto > 0 THEN
        RAISE EXCEPTION 'El profesional ya tiene una cita en ese horario';
    END IF;

    INSERT INTO cita (mascota_id, profesional_id, fecha, hora, duracion_min, motivo, estado_id)
    VALUES (p_mascota_id, p_profesional_id, p_fecha, p_hora, p_duracion_min, p_motivo, v_estado_id)
    RETURNING id INTO v_cita_id;

    RETURN v_cita_id;
END;
$$;

COMMENT ON FUNCTION sp_registrar_cita(INTEGER, INTEGER, DATE, TIME, VARCHAR, INTEGER) IS
    'Registra una cita validando disponibilidad del profesional. Devuelve el identificador generado.';

-- ---------------------------------------------------------------------
-- 2. sp_disponibilidad_profesional: extraccion de horarios libres.
--    Genera bloques de 30 minutos entre 09:00 y 19:00 sin solapamiento.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION sp_disponibilidad_profesional(
    p_profesional_id INTEGER,
    p_fecha          DATE
)
RETURNS TABLE (hora_disponible TIME)
LANGUAGE sql
STABLE
AS $$
    WITH bloques AS (
        SELECT generate_series(TIMESTAMP '2000-01-01 09:00:00',
                               TIMESTAMP '2000-01-01 18:30:00',
                               INTERVAL '30 minutes')::TIME AS hora
    )
    SELECT b.hora
    FROM bloques b
    WHERE NOT EXISTS (
        SELECT 1
        FROM cita c
            JOIN estado_cita e ON e.id = c.estado_id
        WHERE c.profesional_id = p_profesional_id
          AND c.fecha = p_fecha
          AND e.nombre NOT IN ('Cancelada', 'No asistió', 'No asistio')
          AND (b.hora, b.hora + INTERVAL '30 minutes')
              OVERLAPS (c.hora, c.hora + (c.duracion_min * INTERVAL '1 minute'))
    )
    ORDER BY b.hora;
$$;

COMMENT ON FUNCTION sp_disponibilidad_profesional(INTEGER, DATE) IS
    'Devuelve los horarios disponibles del profesional para la fecha indicada.';

-- ---------------------------------------------------------------------
-- 3. sp_historial_mascota: extraccion del historial clinico consolidado.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION sp_historial_mascota(p_mascota_id INTEGER)
RETURNS TABLE (
    registro_id   INTEGER,
    tipo          VARCHAR,
    fecha         DATE,
    titulo        TEXT,
    detalle       TEXT,
    profesional   TEXT
)
LANGUAGE sql
STABLE
AS $$
    SELECT registro_id, tipo, fecha, titulo, detalle, profesional
    FROM vw_historial_completo
    WHERE mascota_id = p_mascota_id
    ORDER BY fecha DESC, tipo;
$$;

COMMENT ON FUNCTION sp_historial_mascota(INTEGER) IS
    'Devuelve el historial clinico de la mascota: atenciones y vacunas ordenadas por fecha.';

-- ---------------------------------------------------------------------
-- 4. sp_vacunas_por_vencer: extraccion para el control preventivo.
-- ---------------------------------------------------------------------
-- El nombre de la columna de salida se renombra de vaccine a vaccine_nombre,
-- por lo que se elimina la version anterior antes de recrearla.
-- CREATE OR REPLACE conserva los permisos de la firma vigente.

CREATE OR REPLACE FUNCTION sp_vacunas_por_vencer(p_dias INTEGER DEFAULT 30)
RETURNS TABLE (
    mascota_id    INTEGER,
    mascota       TEXT,
    propietario   TEXT,
    telefono      TEXT,
    vaccine_nombre VARCHAR,
    proxima_dosis DATE,
    dias_restantes INTEGER
)
LANGUAGE sql
STABLE
AS $$
    SELECT m.id,
           m.nombre,
           p.nombre || ' ' || p.apellido,
           p.telefono,
           v.nombre AS vaccine_nombre,
           v.proxima_dosis,
           (v.proxima_dosis - (CURRENT_TIMESTAMP AT TIME ZONE 'America/Santiago')::DATE)
    FROM vacuna v
        JOIN mascota m ON m.id = v.mascota_id
        JOIN propietario p ON p.id = m.propietario_id
    WHERE v.proxima_dosis IS NOT NULL
      AND v.proxima_dosis BETWEEN (CURRENT_TIMESTAMP AT TIME ZONE 'America/Santiago')::DATE
          AND (CURRENT_TIMESTAMP AT TIME ZONE 'America/Santiago')::DATE + p_dias
    ORDER BY v.proxima_dosis;
$$;

COMMENT ON FUNCTION sp_vacunas_por_vencer(INTEGER) IS
    'Devuelve las vacunas cuya proxima dosis vence dentro del plazo indicado.';

-- ---------------------------------------------------------------------
-- 5. sp_resumen_clinica: extraccion de indicadores para el reporte
--    administrativo (HU09 Reportes basicos).
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION sp_resumen_clinica(
    p_fecha_inicio DATE DEFAULT NULL,
    p_fecha_fin    DATE DEFAULT NULL
)
RETURNS TABLE (
    total_mascotas     BIGINT,
    total_propietarios BIGINT,
    total_citas        BIGINT,
    total_atencciones  BIGINT,
    total_vacunas      BIGINT
)
LANGUAGE sql
STABLE
AS $$
    SELECT
        (SELECT COUNT(*) FROM mascota WHERE activo),
        (SELECT COUNT(*) FROM propietario),
        (SELECT COUNT(*) FROM cita
          WHERE (p_fecha_inicio IS NULL OR fecha >= p_fecha_inicio)
            AND (p_fecha_fin IS NULL OR fecha <= p_fecha_fin)),
        (SELECT COUNT(*) FROM atencion
          WHERE (p_fecha_inicio IS NULL OR fecha >= p_fecha_inicio)
            AND (p_fecha_fin IS NULL OR fecha <= p_fecha_fin)),
        (SELECT COUNT(*) FROM vacuna
          WHERE (p_fecha_inicio IS NULL OR fecha_aplicacion >= p_fecha_inicio)
            AND (p_fecha_fin IS NULL OR fecha_aplicacion <= p_fecha_fin));
$$;

COMMENT ON FUNCTION sp_resumen_clinica(DATE, DATE) IS
    'Devuelve los totales de mascotas, propietarios, citas, atenciones y vacunas del periodo.';

-- ---------------------------------------------------------------------
-- 6. sp_buscar_mascotas: extraccion para la busqueda multiple (HU04).
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION sp_buscar_mascotas(p_texto VARCHAR)
RETURNS TABLE (
    mascota_id    INTEGER,
    mascota       VARCHAR,
    especie       VARCHAR,
    propietario   TEXT,
    telefono      TEXT,
    ultima_cita   DATE
)
LANGUAGE sql
STABLE
AS $$
    SELECT m.id,
           m.nombre,
           e.nombre,
           p.nombre || ' ' || p.apellido,
           p.telefono,
           (SELECT MAX(c.fecha) FROM cita c WHERE c.mascota_id = m.id)
    FROM mascota m
        JOIN especie e ON e.id = m.especie_id
        JOIN propietario p ON p.id = m.propietario_id
    WHERE m.activo
      AND (
            m.nombre ILIKE '%' || p_texto || '%'
         OR p.nombre ILIKE '%' || p_texto || '%'
         OR p.apellido ILIKE '%' || p_texto || '%'
         OR m.microchip ILIKE '%' || p_texto || '%'
         OR m.raza ILIKE '%' || p_texto || '%'
      )
    ORDER BY m.nombre;
$$;

COMMENT ON FUNCTION sp_buscar_mascotas(VARCHAR) IS
    'Busca mascotas por nombre de mascota, propietario, raza o microchip.';

-- ---------------------------------------------------------------------
-- 7. Disparador de auditoria sobre la tabla cita.
--    Registra en bitacora toda alta, modificacion o anulacion de citas.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_bitacora_cita()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO bitacora (usuario_id, accion, entidad, entidad_id, detalle)
        VALUES (NULLIF(current_setting('vetgestion.usuario_id', TRUE), '')::INTEGER,
                'CREAR', 'cita', NEW.id,
                'Cita agendada para el profesional ' || NEW.profesional_id || ' el ' || NEW.fecha || ' a las ' || NEW.hora);
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO bitacora (usuario_id, accion, entidad, entidad_id, detalle)
        VALUES (NULLIF(current_setting('vetgestion.usuario_id', TRUE), '')::INTEGER,
                'MODIFICAR', 'cita', NEW.id,
                'Cita actualizada: estado ' || NEW.estado_id::TEXT);
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO bitacora (usuario_id, accion, entidad, entidad_id, detalle)
        VALUES (NULLIF(current_setting('vetgestion.usuario_id', TRUE), '')::INTEGER,
                'ELIMINAR', 'cita', OLD.id,
                'Cita eliminada del registro');
    END IF;
    RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS auditoria_cita ON cita;
CREATE TRIGGER auditoria_cita
AFTER INSERT OR UPDATE OR DELETE ON cita
FOR EACH ROW EXECUTE FUNCTION trg_bitacora_cita();

COMMENT ON FUNCTION trg_bitacora_cita() IS
    'Disparador AFTER que registra en la bitacora las operaciones sobre las citas.';

-- ---------------------------------------------------------------------
-- 8. Disparador de validacion del estado de la atencion clinica.
--    Una atencion solo puede registrarse sobre una mascota activa.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_validar_atencion()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM mascota WHERE id = NEW.mascota_id AND activo) THEN
        RAISE EXCEPTION 'No se puede registrar una atencion para una mascota inactiva';
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS validacion_atencion ON atencion;
CREATE TRIGGER validacion_atencion
BEFORE INSERT OR UPDATE ON atencion
FOR EACH ROW EXECUTE FUNCTION trg_validar_atencion();

COMMENT ON FUNCTION trg_validar_atencion() IS
    'Disparador BEFORE que impide registrar atenciones sobre mascotas inactivas.';
