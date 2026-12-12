-- =====================================================================
-- VetGestion · Base de datos
-- Script 02: Datos de prueba
-- Motor: PostgreSQL 17 · Esquema: public
--
-- Los usuarios se crean con hashes PBKDF2-SHA256 (1.000.000 de
-- iteraciones) compatibles con Django, para que la aplicacion pueda
-- iniciar sesion directamente con los datos de este script.
--
-- Credenciales de acceso de la aplicacion:
--   admin        / Admin2026*          (administrador)
--   recepcion    / Recepcion2026*      (recepcion)
--   veterinario  / Veterinario2026*    (veterinario)
--
-- Las fechas se expresan de forma relativa (CURRENT_DATE) para que el
-- conjunto de datos siga siendo coherente en cualquier fecha de ejecucion.
-- =====================================================================

DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM usuario) OR EXISTS (SELECT 1 FROM rol) THEN
        RAISE EXCEPTION 'Datos de demostracion: solo se permite una base nueva y vacia';
    END IF;
END $$;

-- ---------------------------------------------------------------------
-- Catalogos
-- ---------------------------------------------------------------------
INSERT INTO rol (nombre, descripcion) VALUES
    ('administrador', 'Acceso total: usuarios, reportes y configuración'),
    ('recepcion',     'Registro de propietarios, mascotas y agenda'),
    ('veterinario',   'Consulta de fichas y registro de atenciones clínicas');

INSERT INTO especialidad (nombre, descripcion) VALUES
    ('Medicina general', 'Atención clínica de pacientes'),
    ('Cirugía',          'Intervenciones quirúrgicas'),
    ('Odontología',      'Tratamiento dental animal'),
    ('Dermatología',     'Enfermedades de la piel y el pelaje');

INSERT INTO especie (nombre) VALUES
    ('Perro'), ('Gato'), ('Conejo'), ('Ave'), ('Reptil');

INSERT INTO estado_cita (nombre, color) VALUES
    ('Agendada',     'primary'),
    ('Confirmada',   'info'),
    ('En atención',  'warning'),
    ('Atendida',     'success'),
    ('Cancelada',    'danger'),
    ('No asistió',   'secondary');

-- ---------------------------------------------------------------------
-- Usuarios de la aplicacion
-- ---------------------------------------------------------------------
INSERT INTO usuario (password, username, first_name, last_name, email, is_staff, is_active, telefono, rol_id, is_superuser)
VALUES
    ('pbkdf2_sha256$1000000$89tbESjiCUVZN5zoCVetN1$79fcvRO328l0ganIv9506jW3fEQOYr4BHD3Ev05JzR0=',
     'admin', 'Sebastián', 'Bardi', 's.bardi@vetgestion.cl', TRUE, TRUE, '+56912345678', 1, TRUE),
    ('pbkdf2_sha256$1000000$3vpb3geieugsFEBjOC5ohi$MAB+8k+tRHiLQnnjVhFhYIiA8aAEfD+dwScSF1Advjg=',
     'recepcion', 'Camila', 'Rees', 'c.rees@vetgestion.cl', FALSE, TRUE, '+56987654321', 2, FALSE),
    ('pbkdf2_sha256$1000000$UXLvkDHf41jDU6QO6lxN3l$fxQp8H78h17oSRVoniMjJUZpS+oYEweB5ioTnW+lFPY=',
     'veterinario', 'Francisca', 'Soto', 'f.soto@vetgestion.cl', FALSE, TRUE, '+56944556677', 3, FALSE);

-- ---------------------------------------------------------------------
-- Profesionales de la clinica
-- ---------------------------------------------------------------------
INSERT INTO profesional (usuario_id, nombre, apellido, especialidad_id, telefono) VALUES
    (3, 'Francisca', 'Soto', 1, '+56944556677'),
    (NULL, 'Tomás', 'Pérez', 2, '+56911223344'),
    (NULL, 'Javiera', 'Contreras', 1, '+56955667788');

-- ---------------------------------------------------------------------
-- Propietarios
-- ---------------------------------------------------------------------
INSERT INTO propietario (nombre, apellido, rut, telefono, email, direccion) VALUES
    ('Marita',   'Muñoz',     '12345678-5', '+56961234567', 'marita.munoz@correo.cl',     'Av. 5 de Abril 1234, Barrio Norte'),
    ('Jorge',    'Pérez',     '23456789-6', '+56962345678', 'jorge.perez@correo.cl',     'Calle Los Rosales 45'),
    ('Ana',      'Contreras', '34567890-5', '+56963456789', 'ana.contreras@correo.cl',   'Av. Central 890, Depto 42'),
    ('Luis',     'Tapia',     '45678901-3', '+56964567890', 'luis.tapia@correo.cl',      'Pasaje Los Alerces 21'),
    ('Carmen',   'Vega',      '56789012-0', '+56965678901', 'carmen.vega@correo.cl',     'Av. Los Militares 1500'),
    ('Rodrigo',  'Fuentes',   '67890123-7', '+56966789012', 'rodrigo.fuentes@correo.cl', 'Calle San Martín 77');

-- ---------------------------------------------------------------------
-- Mascotas
-- ---------------------------------------------------------------------
INSERT INTO mascota (nombre, especie_id, raza, fecha_nacimiento, sexo, color, microchip, peso_kg, propietario_id) VALUES
    ('Firulais', 1, 'Golden Retriever',  '2019-05-14', 'Macho',  'Dorado',         'CHIP-0001', 32.50, 1),
    ('Michi',    2, 'Siamés',            '2021-09-02', 'Hembra', 'Crema',          'CHIP-0002',  4.20, 1),
    ('Toby',     1, 'Beagle',            '2018-02-20', 'Macho',  'Tricolor',       'CHIP-0003', 11.80, 2),
    ('Luna',     2, 'Mestiza',           '2022-11-30', 'Hembra', 'Gris',           'CHIP-0004',  5.10, 2),
    ('Nina',     3, 'Angora',            '2020-07-18', 'Hembra', 'Blanca',         NULL,         2.30, 3),
    ('Roco',     4, 'Cotorra',           '2023-03-05', 'Macho',  'Verde',          NULL,         0.30, 3),
    ('Simba',    1, 'Poodle',            '2017-12-01', 'Macho',  'Negro',          'CHIP-0007',  7.60, 4),
    ('Bella',    2, 'British Shorthair', '2021-04-22', 'Hembra', 'Gris azulado',   NULL,         4.80, 4),
    ('Chispa',   1, 'Border Collie',     '2020-09-09', 'Hembra', 'Blanca y negra', 'CHIP-0009', 18.40, 5),
    ('Mango',    5, 'Iguana',            '2021-01-12', 'Macho',  'Verde',          NULL,         1.80, 6);

-- ---------------------------------------------------------------------
-- Agenda: atenciones pasadas y proximas
-- ---------------------------------------------------------------------
INSERT INTO cita (mascota_id, profesional_id, fecha, hora, duracion_min, motivo, estado_id, observaciones) VALUES
    (1,  1, CURRENT_DATE - 21, TIME '10:00', 30, 'Control general yippetaje',      4, 'Se aplicó la vacuna anual'),
    (2,  1, CURRENT_DATE - 14, TIME '11:30', 30, 'Vacunación trianual',            4, 'Sin observaciones'),
    (3,  2, CURRENT_DATE - 12, TIME '16:00', 45, 'Castración quirúrgica',          4, 'Recuperación sin incidentes'),
    (4,  1, CURRENT_DATE - 10, TIME '09:30', 30, 'Dermatitis en el lomo',          4, 'Se indica champú medicinal'),
    (5,  3, CURRENT_DATE - 7,  TIME '12:00', 30, 'Consulta de rutina',             4, ''),
    (7,  1, CURRENT_DATE - 5,  TIME '17:30', 30, 'Control de peso y postura',      4, ''),
    (9,  2, CURRENT_DATE - 3,  TIME '10:30', 30, 'Cojera en extremidad posterior', 4, 'Se solicita radiografía'),
    (10, 3, CURRENT_DATE - 2,  TIME '15:00', 30, 'Revisión de escamas',            4, ''),
    (1,  1, CURRENT_DATE,      TIME '10:00', 30, 'Control postoperatorio',         2, 'Paciente confirmado por teléfono'),
    (3,  1, CURRENT_DATE,      TIME '11:00', 30, 'Revisión de puntos de sutura',   2, ''),
    (6,  3, CURRENT_DATE,      TIME '09:00', 30, 'Corte de plumas',                1, ''),
    (8,  1, CURRENT_DATE + 1,  TIME '10:00', 30, 'Vacunación anual',               1, 'Propietario solicitó recordatorio'),
    (4,  2, CURRENT_DATE + 1,  TIME '16:30', 45, 'Control postoperatorio',         1, ''),
    (2,  3, CURRENT_DATE + 2,  TIME '11:00', 30, 'Consulta preventiva',            1, ''),
    (5,  1, CURRENT_DATE + 3,  TIME '09:30', 30, 'Desparasitación',                1, ''),
    (7,  1, CURRENT_DATE + 3,  TIME '10:30', 30, 'Consulta de visión general',     1, ''),
    (9,  3, CURRENT_DATE + 4,  TIME '15:30', 30, 'Control de piel y pelaje',       1, ''),
    (1,  1, CURRENT_DATE + 7,  TIME '10:00', 30, 'Control periódico',              1, '');

-- ---------------------------------------------------------------------
-- Historial clinico
-- ---------------------------------------------------------------------
INSERT INTO atencion (mascota_id, profesional_id, cita_id, fecha, diagnostico, tratamiento, observaciones) VALUES
    (1, 1, 1,  CURRENT_DATE - 21, 'Control general normal',        'Desparasitación externa',            'Peso estable, sin hallazgos'),
    (2, 1, 2,  CURRENT_DATE - 14, 'Estado sanitario correcto',     'Vacuna trianual aplicada',           'Próxima dosis en 12 meses'),
    (3, 2, 3,  CURRENT_DATE - 12, 'Castración programada',         'Anestesia general y cirugía',        'Dolor controlado con analgesia'),
    (4, 1, 4,  CURRENT_DATE - 10, 'Dermatitis alérgica',          'Champú medicinal y antihistamínico', 'Evitar alimentos con gluten'),
    (7, 1, 6,  CURRENT_DATE - 5,  'Sobrepeso grado I',             'Reducción de ración 10%',            'Control mensual de peso'),
    (9, 2, 7,  CURRENT_DATE - 3,  'Esguince grado I',              'Reposo relativo 7 días',             'Radiografía sin lesión ósea'),
    (1, 1, 9,  CURRENT_DATE,      'Postoperatorio en buen estado', 'Continuación del tratamiento indicado', 'Alta médica en 7 días'),
    (3, 1, 10, CURRENT_DATE,      'Puntos de sutura en buen estado', 'Antiséptico local',                 'Retirar suturas en 10 días');

-- ---------------------------------------------------------------------
-- Control de vacunas
-- ---------------------------------------------------------------------
INSERT INTO vacuna (mascota_id, profesional_id, nombre, fecha_aplicacion, proxima_dosis, lote) VALUES
    (1, 1, 'Rabia',      CURRENT_DATE - 21,  CURRENT_DATE + 344, 'RB-2026-01'),
    (1, 1, 'Parvovirus', CURRENT_DATE - 21,  CURRENT_DATE + 344, 'PV-2026-14'),
    (2, 1, 'Rabia',      CURRENT_DATE - 14,  CURRENT_DATE + 351, 'RB-2026-02'),
    (2, 1, 'Triciclo',   CURRENT_DATE - 14,  CURRENT_DATE + 106, 'TC-2026-07'),
    (3, 1, 'Rabia',      CURRENT_DATE - 200, CURRENT_DATE + 5,   'RB-2025-33'),
    (3, 1, 'Parvovirus', CURRENT_DATE - 200, CURRENT_DATE + 165, 'PV-2025-19'),
    (4, 1, 'Rabia',      CURRENT_DATE - 365, CURRENT_DATE + 12,  'RB-2025-40'),
    (7, 1, 'Rabia',      CURRENT_DATE - 180, CURRENT_DATE + 185, 'RB-2026-05'),
    (8, 1, 'Rabia',      CURRENT_DATE - 100, CURRENT_DATE + 265, 'RB-2026-08'),
    (9, 2, 'Rabia',      CURRENT_DATE - 20,  CURRENT_DATE + 345, 'RB-2026-09');

-- ---------------------------------------------------------------------
-- Verificacion de la carga
-- ---------------------------------------------------------------------
SELECT 'Usuarios'      AS entidad, COUNT(*) AS total FROM usuario
UNION ALL SELECT 'Propietarios',  COUNT(*) FROM propietario
UNION ALL SELECT 'Mascotas',      COUNT(*) FROM mascota
UNION ALL SELECT 'Citas',         COUNT(*) FROM cita
UNION ALL SELECT 'Atenciones',    COUNT(*) FROM atencion
UNION ALL SELECT 'Vacunas',       COUNT(*) FROM vacuna
UNION ALL SELECT 'Auditoría',     COUNT(*) FROM bitacora;
