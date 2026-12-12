-- Fecha de negocio chilena independiente de la zona horaria de la sesión SQL.
CREATE OR REPLACE FUNCTION sp_vacunas_por_vencer(p_dias INTEGER DEFAULT 30)
RETURNS TABLE (mascota_id INTEGER, mascota TEXT, propietario TEXT, telefono TEXT,
               vaccine_nombre VARCHAR, proxima_dosis DATE, dias_restantes INTEGER)
LANGUAGE sql STABLE AS $$
    SELECT m.id, m.nombre, p.nombre || ' ' || p.apellido, p.telefono,
           v.nombre, v.proxima_dosis,
           v.proxima_dosis - (CURRENT_TIMESTAMP AT TIME ZONE 'America/Santiago')::DATE
    FROM vacuna v JOIN mascota m ON m.id = v.mascota_id
    JOIN propietario p ON p.id = m.propietario_id
    WHERE v.proxima_dosis BETWEEN (CURRENT_TIMESTAMP AT TIME ZONE 'America/Santiago')::DATE
          AND (CURRENT_TIMESTAMP AT TIME ZONE 'America/Santiago')::DATE + p_dias
    ORDER BY v.proxima_dosis;
$$;
