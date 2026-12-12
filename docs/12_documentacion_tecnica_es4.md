# Documentación técnica y de clases ES4

## 1. Arquitectura real

Se preservan las cinco capas: presentación (templates/static), control (urls/views/forms/permisos), servicios (servicios.py), modelo/persistencia (models/ORM) y datos (PostgreSQL). MVT relaciona Model con modelos, Template con presentación y View con coordinación de solicitudes. La configuración es transversal. Las vistas emplean ORM para consultas simples y servicios para funciones SQL; las capas no implican que todas las peticiones deban atravesarlas estrictamente en cadena.

## 2. Clases del dominio

Inventario generado desde Django; las relaciones indican PROTECT/SET_NULL según models.py. Usuario hereda AbstractUser; Profesional está asociado por OneToOne, no por herencia.

### Rol — tabla rol

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| nombre | CharField | NOT NULL UNIQUE máximo 30 |
| descripcion | CharField | NOT NULL máximo 120 |

Comportamiento propio: métodos ORM heredados y representación __str__.

### Usuario — tabla usuario

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| password | CharField | NOT NULL máximo 128 |
| last_login | DateTimeField | NULL  |
| is_superuser | BooleanField | NOT NULL  |
| username | CharField | NOT NULL UNIQUE máximo 150 |
| first_name | CharField | NOT NULL máximo 150 |
| last_name | CharField | NOT NULL máximo 150 |
| email | CharField | NOT NULL máximo 254 |
| is_staff | BooleanField | NOT NULL  |
| is_active | BooleanField | NOT NULL  |
| date_joined | DateTimeField | NOT NULL  |
| telefono | CharField | NOT NULL máximo 20 |
| rol | Rol | NOT NULL → Rol; PROTECT |

Comportamiento propio: iniciales

### Especialidad — tabla especialidad

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| nombre | CharField | NOT NULL UNIQUE máximo 60 |
| descripcion | CharField | NOT NULL máximo 200 |

Comportamiento propio: métodos ORM heredados y representación __str__.

### Propietario — tabla propietario

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| nombre | CharField | NOT NULL máximo 80 |
| apellido | CharField | NOT NULL máximo 80 |
| rut | CharField | NOT NULL UNIQUE máximo 15 |
| telefono | CharField | NOT NULL máximo 20 |
| email | CharField | NULL máximo 254 |
| direccion | CharField | NOT NULL máximo 200 |
| creado_en | DateTimeField | NOT NULL  |

Comportamiento propio: métodos ORM heredados y representación __str__.

### Especie — tabla especie

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| nombre | CharField | NOT NULL UNIQUE máximo 40 |

Comportamiento propio: métodos ORM heredados y representación __str__.

### Mascota — tabla mascota

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| nombre | CharField | NOT NULL máximo 80 |
| especie | Especie | NOT NULL → Especie; PROTECT |
| raza | CharField | NOT NULL máximo 60 |
| fecha_nacimiento | DateField | NULL  |
| sexo | CharField | NOT NULL máximo 12 |
| color | CharField | NOT NULL máximo 40 |
| microchip | CharField | NULL UNIQUE máximo 40 |
| peso_kg | DecimalField | NULL  |
| propietario | Propietario | NOT NULL → Propietario; PROTECT |
| activo | BooleanField | NOT NULL  |

Comportamiento propio: edad_legible

### EstadoCita — tabla estado_cita

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| nombre | CharField | NOT NULL UNIQUE máximo 30 |
| color | CharField | NOT NULL máximo 20 |

Comportamiento propio: métodos ORM heredados y representación __str__.

### Profesional — tabla profesional

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| usuario | Usuario | NULL UNIQUE → Usuario; SET_NULL |
| nombre | CharField | NOT NULL máximo 80 |
| apellido | CharField | NOT NULL máximo 80 |
| especialidad | Especialidad | NULL → Especialidad; SET_NULL |
| telefono | CharField | NOT NULL máximo 20 |
| activo | BooleanField | NOT NULL  |

Comportamiento propio: métodos ORM heredados y representación __str__.

### Cita — tabla cita

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| mascota | Mascota | NOT NULL → Mascota; PROTECT |
| profesional | Profesional | NOT NULL → Profesional; PROTECT |
| fecha | DateField | NOT NULL  |
| hora | TimeField | NOT NULL  |
| duracion_min | PositiveSmallIntegerField | NOT NULL  |
| motivo | CharField | NOT NULL máximo 160 |
| estado | EstadoCita | NOT NULL → EstadoCita; PROTECT |
| observaciones | TextField | NOT NULL  |
| creado_en | DateTimeField | NOT NULL  |

Comportamiento propio: métodos ORM heredados y representación __str__.

### Atencion — tabla atencion

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| mascota | Mascota | NOT NULL → Mascota; PROTECT |
| profesional | Profesional | NOT NULL → Profesional; PROTECT |
| cita | Cita | NULL → Cita; SET_NULL |
| fecha | DateField | NOT NULL  |
| diagnostico | CharField | NOT NULL máximo 200 |
| tratamiento | TextField | NOT NULL  |
| observaciones | TextField | NOT NULL  |

Comportamiento propio: métodos ORM heredados y representación __str__.

### Vacuna — tabla vacuna

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| mascota | Mascota | NOT NULL → Mascota; PROTECT |
| profesional | Profesional | NOT NULL → Profesional; PROTECT |
| nombre | CharField | NOT NULL máximo 80 |
| fecha_aplicacion | DateField | NOT NULL  |
| proxima_dosis | DateField | NULL  |
| lote | CharField | NOT NULL máximo 40 |

Comportamiento propio: métodos ORM heredados y representación __str__.

### Bitacora — tabla bitacora

| Campo | Tipo | Regla/relación |
| --- | --- | --- |
| id | BigAutoField | PK NOT NULL UNIQUE  |
| usuario | Usuario | NULL → Usuario; SET_NULL |
| accion | CharField | NOT NULL máximo 40 |
| entidad | CharField | NOT NULL máximo 40 |
| entidad_id | IntegerField | NULL  |
| detalle | CharField | NOT NULL máximo 300 |
| fecha | DateTimeField | NOT NULL  |

Comportamiento propio: métodos ORM heredados y representación __str__.

## 3. Servicios

| Función | Responsabilidad |
| --- | --- |
| ErrorNegocio | Error previsto de negocio que se muestra al usuario en la interfaz. |
| registrar_cita | Despliega una cita usando el procedimiento almacenado sp_registrar_cita.      La variable de sesion vetgestion.usuario_id permite que el disparador     de auditoria registre que usuario del sistema efectuo la operacion. |
| disponibilidad_profesional | Extrae los horarios libres del profesional para la fecha indicada. |
| historial_mascota | Extrae el historial clinico consolidado de la mascota. |
| vacunas_por_vencer | Extrae las vacunas cuya proxima dosis vence dentro del plazo. |
| buscar_mascotas | Extrae resultados de la busqueda multiple de fichas (HU04). |
| resumen_clinica | Extrae los indicadores del reporte administrativo (HU09). |

## 4. Control, formularios y autorización

PropietarioForm valida RUT módulo 11 y teléfono; MascotaForm valida nombre, fecha, peso y microchip; CitaForm valida fecha/duración y solapamiento al editar; AtencionForm vincula cita a mascota; VacunaForm valida fechas; UsuarioCrearForm aplica UserCreationForm, unicidad y límites del esquema SQL. Recurso usuarios restringe alta y edición a administración. Las escrituras se realizan en transacciones. La cancelación exige POST y confirmación explícita en servidor.

| Recurso | Administrador | Veterinario | Recepción |
| --- | --- | --- | --- |
| Panel general | Ver | Ver | Ver |
| Panel · ultimas atenciones y diagnosticos | Ver | Ver | No (403) |
| Panel · alertas de vacunas por vencer | Ver | Ver | No (403) |
| Bitacora de auditoria | Ver | No (403) | No (403) |
| Propietarios | Ver, crear, editar y administrar | Ver, crear, editar y administrar | Ver, crear, editar y administrar |
| Mascotas | Ver, crear, editar y administrar | Ver, crear, editar y administrar | Ver, crear, editar y administrar |
| Agenda y citas | Ver, crear, editar y administrar | Ver, crear, editar y administrar | Ver, crear, editar y administrar |
| Ficha clinica completa | Ver | Ver | No (403) |
| Atenciones clinicas | Crear | Crear | No (403) |
| Vacunas | Crear | Crear | No (403) |
| Reportes | Ver | No (403) | No (403) |
| Usuarios y roles | Ver y administrar | No (403) | No (403) |
| Eliminar registros (no implementado) | No aplica | No aplica | No aplica |
| Administracion tecnica de Django | Solo superusuario y con la variable activa | No (403) | No (403) |

## 5. Datos, migraciones y contratos

12 tablas del dominio, 2 vistas, 6 funciones de negocio y 3 triggers: auditoría, validación de atención e integridad de agenda. La migración 0002 instala bd/06_integridad_agenda.sql con bloqueo por profesional, intervalos fecha/hora completos y exclusión de Cancelada/No asistió. El alta respeta los límites SQL username 60, nombres 80 y email 120. La migración inicial se registra fake-initial después del esquema; inicializar_bd agrega M2M ausentes. No hay cambios de modelo pendientes según makemigrations --check. Actualizaciones usan migrate con respaldo y rol propietario, no inicializar_bd.

## 6. Configuración y despliegue

Variables y procedimientos detallados en deploy/INSTALACION_VPS.md y .env.production.example. No hay uploads multimedia. Los estáticos se recopilan para Nginx; Django/Gunicorn usan journal. El archivo de entorno local existente no se modifica. El ejemplo Linux configura rol de aplicación sin propiedad de tablas, con bitácora append-only y funciones revocadas a PUBLIC.

## 7. Límites y cambios futuros

Ver sección 9 del cierre: falta validar infraestructura pública y capacidad con datos reales representativos. La carrera de dos conexiones se comprobó localmente. No existen exportación Excel, inventario, facturación ni recordatorios automáticos; no se presentan como funciones implementadas. La recuperación se comprobó localmente, no en Neon/VPS.
