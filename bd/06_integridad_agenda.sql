-- Garantía para INSERT/UPDATE, incluidas reactivaciones y sesiones concurrentes.
-- No borra datos. La migración 0002 instala esta regla como propietario.
CREATE OR REPLACE FUNCTION trg_integridad_agenda()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    -- Ordenar las escrituras de un mismo profesional. Tras esperar, la siguiente
    -- consulta READ COMMITTED observa los cambios confirmados por la otra sesión.
    PERFORM 1 FROM profesional WHERE id = NEW.profesional_id FOR UPDATE;
    IF EXISTS (SELECT 1 FROM estado_cita WHERE id = NEW.estado_id
               AND nombre IN ('Cancelada', 'No asistió', 'No asistio')) THEN
        RETURN NEW;
    END IF;
    IF EXISTS (
        SELECT 1 FROM cita c JOIN estado_cita e ON e.id = c.estado_id
        WHERE c.profesional_id = NEW.profesional_id AND c.id <> NEW.id
          AND e.nombre NOT IN ('Cancelada', 'No asistió', 'No asistio')
          AND (NEW.fecha + NEW.hora) < (c.fecha + c.hora + c.duracion_min * INTERVAL '1 minute')
          AND (c.fecha + c.hora) < (NEW.fecha + NEW.hora + NEW.duracion_min * INTERVAL '1 minute')
    ) THEN
        RAISE EXCEPTION 'El profesional ya tiene una cita en ese horario' USING ERRCODE = '23P01';
    END IF;
    RETURN NEW;
END $$;
CREATE OR REPLACE TRIGGER integridad_agenda
BEFORE INSERT OR UPDATE ON cita
FOR EACH ROW EXECUTE FUNCTION trg_integridad_agenda();
