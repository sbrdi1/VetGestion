# Base de datos

Motor: **PostgreSQL 17**. Base de datos: `vetgestion`.
Rol de la aplicación: `vetgestion_app`.

Todo lo descrito en este documento fue **verificado consultando el catálogo del
motor** (`information_schema`, `pg_proc`, `pg_constraint`, `pg_indexes`) sobre la
base de datos en ejecución.

Scripts en [`../bd/`](../bd), ejecutables en este orden: `00` → `01` → `03` →
`04` → `GRANT CREATE` temporal → `migrate --fake-initial` → `04` → `02`. El
detalle está en [`01_instalacion.md`](01_instalacion.md).

---

## 1. Tablas del dominio (12)

| Tabla | Columnas | Descripción |
| --- | --- | --- |
| `rol` | id, nombre, descripcion | Catálogo de roles: administrador, recepcion, veterinario. |
| `usuario` | id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, telefono, rol_id | Cuenta de acceso. |
| `especialidad` | id, nombre, descripcion | Medicina general, Cirugía, Odontología, Dermatología. |
| `profesional` | id, usuario_id, nombre, apellido, especialidad_id, telefono, activo | Veterinario de la clínica. |
| `propietario` | id, nombre, apellido, rut, telefono, email, direccion, creado_en | Cliente responsable de las mascotas. |
| `especie` | id, nombre | Perro, Gato, Conejo, Ave, Reptil. |
| `mascota` | id, nombre, especie_id, raza, fecha_nacimiento, sexo, color, microchip, peso_kg, propietario_id, activo | Animal registrado. |
| `estado_cita` | id, nombre, color | Agendada, Confirmada, En atención, Atendida, Cancelada, No asistió. |
| `cita` | id, mascota_id, profesional_id, fecha, hora, duracion_min, motivo, estado_id, observaciones, creado_en | Reserva de atención. |
| `atencion` | id, mascota_id, profesional_id, cita_id, fecha, diagnostico, tratamiento, observaciones, creado_en | Registro clínico de una visita. |
| `vacuna` | id, mascota_id, profesional_id, nombre, fecha_aplicacion, proxima_dosis, lote | Aplicación de vacuna. |
| `bitacora` | id, usuario_id, accion, entidad, entidad_id, detalle, fecha | Auditoría de operaciones. |

Además existen las tablas internas de Django (`django_migrations`,
`django_content_type`, `django_session`, `django_admin_log`, `auth_*`), necesarias
para autenticación y administración.

### 1.1 Uso de la zona horaria

El proyecto opera con `USE_TZ = True` y `TIME_ZONE = "America/Santiago"`, por lo
que el esquema distingue dos familias de columnas:

| Familia | Columnas | Tipo | Motivo |
| --- | --- | --- | --- |
| Instante de un evento | `propietario.creado_en`, `cita.creado_en`, `atencion.creado_en`, `bitacora.fecha`, `usuario.date_joined`, `usuario.last_login` | `TIMESTAMPTZ` | Es un punto en la línea de tiempo; PostgreSQL lo guarda en UTC y Django lo muestra en hora local. |
| Momento del consultorio | `cita.fecha`, `cita.hora`, `atencion.fecha`, `vacuna.fecha_aplicacion` | `DATE` y `TIME` | Son la hora de la agenda en el local, no un instante absoluto; guardarlos con zona horaria las correría si la clínica cambiara de huso. |

Verificado en el motor: las seis columnas de la primera familia son
`timestamp with time zone` y coinciden con las que crea Django en sus propias
tablas.

## 2. Normalización

El esquema cumple la **tercera forma normal**:

- **1FN**: todos los atributos son atómicos. Las listas de atenciones y vacunas
  se resolvieron con tablas hijas, nunca con columnas repetidas ni texto
  concatenado.
- **2FN**: no hay dependencias parciales; las tablas hijas usan clave primaria
  propia y todas sus dependencias son de clave completa.
- **3FN**: no hay dependencias transitivas. Los descriptores que se repetían
  (especialidad del profesional, especie de la mascota, nombre y color del estado
  de cita) están en tablas de catálogo y se referencian por clave foránea.

### Restricciones aplicadas

| Restricción | Definición |
| --- | --- |
| `cita_duracion_valida` | `CHECK (duracion_min >= 10 AND duracion_min <= 240)` |
| `mascota_peso_positivo` | `CHECK (peso_kg IS NULL OR peso_kg > 0)` |
| `mascota_sexo_valido` | `CHECK (sexo IN ('Macho','Hembra','No informado'))` |
| `vacuna_fechas_validas` | `CHECK (proxima_dosis IS NULL OR proxima_dosis >= fecha_aplicacion)` |
| `usuario_rol_obligatorio` | `CHECK (rol_id IS NOT NULL)` |
| `propietario_rut_key`, `propietario_email_key` | `UNIQUE` en RUT y correo de propietarios |
| `mascota_microchip_key` | `UNIQUE` en microchip |
| `usuario_username_key`, `rol_nombre_key` | `UNIQUE` en nombre de usuario y de rol |
| Claves foráneas | 11 relaciones con `ON DELETE RESTRICT` en los datos clínicos: no se puede borrar una mascota con historial. `atencion.cita_id`, `profesional.usuario_id` y `profesional.especialidad_id` usan `ON DELETE SET NULL` para no perder registros. |

### Normalización de la agenda

La regla de no solapamiento **no** se resolvió con una restricción `UNIQUE`
—una clínica puede tener varias citas—así que se implementa dentro del
procedimiento `sp_registrar_cita`, que compara los rangos
`(hora, hora + duración)` con `OVERLAPS` y excluye los estados *Cancelada* y *No
asistió*. Esta decisión está documentada en el diagrama de clases.

## 3. Índices propios (10)

| Índice | Tabla | Consulta que optimiza |
| --- | --- | --- |
| `idx_cita_agenda` | `cita (profesional_id, fecha, hora)` | Agenda diaria y cálculo de disponibilidad. |
| `idx_cita_mascota` | `cita (mascota_id)` | Historial de citas de una mascota. |
| `idx_atencion_mascota` | `atencion (mascota_id, fecha DESC)` | Ficha clínica. |
| `idx_vacuna_vencimiento` | `vacuna (proxima_dosis)` | Alertas de vacunas por vencer. |
| `idx_mascota_nombre` | `mascota (nombre)` | Búsqueda por nombre de mascota. |
| `idx_mascota_propietario` | `mascota (propietario_id)` | Mascotas de un propietario. |
| `idx_propietario_nombre` | `propietario (apellido, nombre)` | Búsqueda y orden alfabético. |
| `idx_usuario_rol` | `usuario (rol_id)` | Filtrado de usuarios por rol. |
| `idx_profesional_especialidad` | `profesional (especialidad_id)` | Reporte por especialidad. |
| `idx_bitacora_fecha` | `bitacora (fecha DESC)` | Auditoría reciente. |

## 4. Vistas de apoyo (2)

- **`vw_citas_agenda`**: une cita, estado, mascota, especie, propietario,
  profesional y especialidad. Es la fuente de la pantalla de agenda y evita
  repetir el `JOIN` en cada vista.
- **`vw_historial_completo`**: `UNION ALL` de atenciones y vacunas por mascota,
  con tipo, fecha, título, detalle y profesional. Es la fuente de la línea de
  tiempo de la ficha clínica.

## 5. Procedimientos almacenados y funciones (6 + 2 disparadores)

| Rutina | Parámetros | Retorna | Uso |
| --- | --- | --- | --- |
| `sp_registrar_cita` | mascota, profesional, fecha, hora, motivo, duración (30) | `SETOF integer` | Valida duración, mascota y profesional activos, y horario libre; inserta en estado *Agendada*. |
| `sp_disponibilidad_profesional` | profesional, fecha | `SETOF time` | Horarios libres del profesional, usado por la agenda. |
| `sp_historial_mascota` | mascota | `SETOF record` | Historial consolidado de la ficha. |
| `sp_resumen_clinica` | fecha_inicio, fecha_fin | `SETOF record` | Indicadores y reportes por período. |
| `sp_vacunas_por_vencer` | días (30) | `SETOF record` | Alertas del panel con `vaccine_nombre` y fecha de próxima dosis. |
| `sp_buscar_mascotas` | texto | `SETOF record` | Búsqueda por nombre de mascota o de propietario. |
| `trg_bitacora_cita` | — | `trigger` | Auditoría de `cita`. |
| `trg_validar_atencion` | — | `trigger` | Validación de mascota activa en `atencion`. |

Todas reciben parámetros y no concatenan texto, por lo que no son susceptibles a
inyección SQL.

## 6. Disparadores (2)

| Disparador | Momento | Acción |
| --- | --- | --- |
| `auditoria_cita` | `AFTER INSERT OR UPDATE OR DELETE` sobre `cita` | Inserta en `bitacora` con acción `CREAR`, `MODIFICAR` o `ELIMINAR` y el usuario tomado de `current_setting('vetgestion.usuario_id', TRUE)`, protegido con `NULLIF(..., '')::INTEGER` para tolerar sesiones sin usuario. |
| `validacion_atencion` | `BEFORE INSERT OR UPDATE` sobre `atencion` | Rechaza con excepción: *No se puede registrar una atención para una mascota inactiva*. |

## 7. Seguridad y permisos

`04_permisos.sql` deja al rol de la aplicación con:

- `CONNECT` sobre la base y `USAGE` sobre el esquema `public`.
- `SELECT, INSERT, UPDATE, DELETE, REFERENCES` sobre las 12 tablas del dominio
  (más las tablas internas de Django, necesarias para sesión y permisos).
- `USAGE, SELECT` sobre las secuencias.
- `SELECT` sobre las dos vistas de apoyo.
- `EXECUTE` **solo** sobre las 8 rutinas, después de revocar `EXECUTE` a
  `PUBLIC` (PostgreSQL lo concede por omisión en cada `CREATE FUNCTION`).
- Sin `CREATE` sobre el esquema: la aplicación no puede crear ni alterar objetos.

Los objetos del motor siguen siendo propiedad del superusuario, de modo que la
lógica de negocio no puede modificarse desde la aplicación. `ALTER DEFAULT
PRIVILEGES` deja cubiertos los objetos futuros, incluidos los procedures nuevos.

## 8. Datos de demostración

`02_datos_prueba.sql` deja la base cargada y lista para exhibits:

| Tabla | Registros |
| --- | --- |
| `rol` | 3 |
| `usuario` | 3 (uno por rol) |
| `especialidad` | 4 |
| `profesional` | 3 |
| `propietario` | 6 |
| `especie` | 5 |
| `mascota` | 10 |
| `estado_cita` | 6 |
| `cita` | 18 |
| `atencion` | 8 |
| `vacuna` | 10 |
| `bitacora` | 18 (generados por el disparador) |

## 9. Respaldo y restauración

```powershell
# Respaldo completo
pg_dump -h 127.0.0.1 -p 5433 -U postgres -Fc -f respaldo_vetgestion.dump vetgestion

# Restauración en una base nueva
createdb -h 127.0.0.1 -p 5433 -U postgres -T template1 vetgestion_restaurada
pg_restore -h 127.0.0.1 -p 5433 -U postgres -d vetgestion_restaurada respaldo_vetgestion.dump

# Copia para las pruebas: la plantilla debe estar vacia antes de restaurar
dropdb  -h 127.0.0.1 -p 5433 -U postgres template_vetgestion
createdb -h 127.0.0.1 -p 5433 -U postgres -O vetgestion_app -T template1 template_vetgestion
pg_restore -h 127.0.0.1 -p 5433 -U vetgestion_app -d template_vetgestion --no-owner --no-privileges respaldo_vetgestion.dump
```

Frecuencia recomendada: `pg_dump` diario con rotación de 7 días y una copia
semanal fuera del servidor de la clínica.
