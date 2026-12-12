-- Catálogos sin pacientes ni cuentas con contraseña conocida. Reejecutable.
INSERT INTO rol (nombre, descripcion) VALUES
('administrador', 'Administración de usuarios, reportes y auditoría'),
('recepcion', 'Propietarios, mascotas y agenda'),
('veterinario', 'Atenciones, vacunas e historial clínico') ON CONFLICT (nombre) DO NOTHING;
INSERT INTO especie (nombre) VALUES ('Perro'), ('Gato'), ('Conejo'), ('Ave'), ('Reptil') ON CONFLICT DO NOTHING;
INSERT INTO estado_cita (nombre, color) VALUES
('Agendada','primary'), ('Confirmada','info'), ('En atención','warning'),
('Atendida','success'), ('Cancelada','danger'), ('No asistió','secondary') ON CONFLICT DO NOTHING;
INSERT INTO especialidad (nombre, descripcion) VALUES
('Medicina general','Atención clínica'), ('Cirugía','Cirugía veterinaria'),
('Odontología','Atención dental'), ('Dermatología','Piel y pelaje') ON CONFLICT DO NOTHING;
