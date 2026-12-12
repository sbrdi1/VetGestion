# Manual de instalación y despliegue

> Actualización ES4: para instalaciones nuevas use `python manage.py inicializar_bd` (`--demo` solo en desarrollo) sobre una base vacía. Este comando resuelve las tablas M2M omitidas por `--fake-initial`. Para VPS, permisos y Neon, el manual vigente y completo es [`deploy/INSTALACION_VPS.md`](../deploy/INSTALACION_VPS.md). Los comandos históricos siguientes describen la instalación ES2 y no deben mezclarse con el flujo nuevo. Los scripts 01/02 ahora rechazan bases con objetos/datos para impedir reinicializaciones accidentales.

VetGestión requiere Windows 10/11 o Linux, Python 3.12 y PostgreSQL 17.

---

## 1. Requisitos de hardware

| Recurso | Mínimo | Recomendado |
| --- | --- | --- |
| Procesador | 2 núcleos | 4 núcleos |
| Memoria RAM | 4 GB | 8 GB |
| Disco | 10 GB | 20 GB SSD |
| Red | Broadband para acceso al gestor de bases de datos | — |

Para el desarrollo es suficiente un equipo con 4 GB de RAM; la base de datos de
pruebas ocupa menos de 40 MB.

## 2. Requisitos de software

| Componente | Versión | Motivo |
| --- | --- | --- |
| Python | 3.12 | Versión con soporte activo de Django 5.2 LTS. |
| Django | 5.2.17 | Framework web y ORM. |
| psycopg | 3.2 | Controlador PostgreSQL para Python. |
| python-dotenv | 1.0 | Carga del archivo `.env`. |
| PostgreSQL | 17 | Base de datos con `EXCLUDE`, disparadores y vistas. |
| Bootstrap | 5.3 | Interfaz responsiva, servida localmente. |

## 3. Instalación del entorno local

### 3.1 Preparar el motor de base de datos

```powershell
# Crear el servidor (si aún no existe) e iniciar el servicio
pg_ctl -D "C:\pgsql\17\data" -l "C:\pgsql\17\log\server.log" start

# Crear la base de datos y el rol de la aplicación
psql -h 127.0.0.1 -p 5433 -U postgres -f bd\00_creacion_base.sql
psql -h 127.0.0.1 -p 5433 -U postgres -d vetgestion -f bd\01_esquema.sql
psql -h 127.0.0.1 -p 5433 -U postgres -d vetgestion -f bd\03_procedimientos_almacenados.sql
psql -h 127.0.0.1 -p 5433 -U postgres -d vetgestion -f bd\04_permisos.sql
```

`02_datos_prueba.sql` es opcional: instala los datos de demostración que usa el
plan de pruebas. En producción se ejecuta una base vacía.

Orden obligatorio: **00 → 01 → 03 → 04 → CREATE temporal → migrate --fake-initial → 04 → 02**.

El detalle importa porque el rol `vetgestion_app` es deliberadamente restringido:

- `04_permisos.sql` se aplica **antes** de las migraciones para que el rol tenga
  `REFERENCES` sobre `usuario`; la tabla `django_admin_log` que crea Django la
  referencia desde una clave foránea.
- `04_permisos.sql` también revoca `CREATE` sobre el esquema, así que hay que
  restituirlo temporalmente mientras corren las migraciones.
- `--fake-initial` es obligatorio: el esquema del dominio ya lo crea
  `01_esquema.sql`, y la opción le indica a Django que registre la migración
  inicial sin volver a crear esas tablas.

```powershell
# 1. Permisos de la primera vez
psql -h 127.0.0.1 -p 5433 -U postgres -d vetgestion -c "GRANT CREATE ON SCHEMA public TO vetgestion_app"

# 2. Migraciones (el esquema del dominio ya existe)
cd app
python manage.py migrate --fake-initial

# 3. Cierre de permisos: vuelve a revocarse CREATE
psql -h 127.0.0.1 -p 5433 -U postgres -d vetgestion -f bd\04_permisos.sql
```

Para agregar una migración nueva más adelante se repite el mismo ciclo: se
concede `CREATE`, se ejecuta `python manage.py migrate` y se vuelve a revocarlo
con `04_permisos.sql`.

### 3.2 Preparar Python

```powershell
cd app
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Contenido de `.env`:

```ini
DJANGO_SECRET_KEY=cadena-larga-y-aleatoria
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DJANGO_SSL=False
POSTGRES_DB=vetgestion
POSTGRES_USER=vetgestion_app
POSTGRES_PASSWORD=REEMPLAZAR_CON_SECRETO_PRIVADO
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5433
POSTGRES_TEST_DB=test_vetgestion
POSTGRES_TEST_TEMPLATE=template_vetgestion
```

La zona horaria no se configura por entorno: el proyecto la fija en
`TIME_ZONE = "America/Santiago"` con `USE_TZ = True`, y las columnas que
registran el instante de un evento usan `TIMESTAMPTZ` en el esquema.

### 3.3 Aplicar migraciones y levantar el servicio

```powershell
python manage.py migrate --fake-initial
python manage.py check
python manage.py runserver 127.0.0.1:8001
```

Verificación: <http://127.0.0.1:8001/entrar/> responde `200` y muestra el
formulario de ingreso.

> **Orden importante.** `migrate --fake-initial` debe ejecutarse **antes** de
> `bd/04_permisos.sql`, porque Django necesita `CREATE` sobre el esquema `public`
> para crear sus tablas internas (`django_migrations`, `auth_*`,
> `django_content_type`, `django_session`). El script `00_creacion_base.sql` otorga
> ese permiso de forma temporal y `04_permisos.sql` lo revoca al final. Si se
> invierte el orden, la migración falla con
> `MigrationSchemaMissing: permission denied for schema public`.

> **Puerto.** La aplicación se levantó en el `8001` porque el `8000` ya estaba
> ocupado por otro servidor local. El puerto por defecto de Django es el `8000`:
> basta con `python manage.py runserver` si está libre.

## 4. Base de datos de pruebas

Las pruebas no modifican la base de datos de trabajo: Django crea
`test_vetgestion` a partir de la plantilla `template_vetgestion`, que debe estar
preparada con esquema, procedimientos, permisos y las migraciones aplicadas.

```powershell
# La plantilla es una copia de la base ya migrada y con sus permisos aplicados
psql -h 127.0.0.1 -p 5433 -U postgres -d postgres -c "CREATE DATABASE template_vetgestion WITH TEMPLATE vetgestion OWNER vetgestion_app"

python manage.py test vetgestion -v 2
```

La plantilla debe regenerarse cada vez que cambien el esquema, los
procedimientos o los permisos, porque las pruebas parten de una copia de ella.

`settings.py` declara esta plantilla en `DATABASES['default']['TEST']`:

```python
"TEST": {"TEMPLATE": "template_vetgestion"},
```

## 5. Despliegue en la nube

La arquitectura propuesta separa la aplicación del motor de base de datos:
ambos servicios gestionados, comunicación cifrada y sin exposición pública de
la base de datos.

### 5.1 Base de datos (Supabase o Neon)

1. Crear un proyecto PostgreSQL 17.
2. En *Connection* copiar host, puerto, base de datos, usuario y contraseña.
3. Ejecutar los scripts en orden con el cliente `psql`:
   `00` y `01` con el usuario administrador, luego `03`, luego `04` con el rol de
   la aplicación y finalmente `02` si se requieren datos de demostración.
4. Habilitar el modo *pooled* (Supabase puerto 6543 o PgBouncer) para el
   servidor de aplicaciones.

### 5.2 Aplicación (Render, Railway o un VPS)

```bash
git clone <repositorio> vetgestion && cd vetgestion/app
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export DJANGO_SECRET_KEY="..."
export DJANGO_DEBUG=False
export DJANGO_SSL=True
export DJANGO_ALLOWED_HOSTS="vetgestion.onrender.com"
export DJANGO_CSRF_TRUSTED_ORIGINS="https://vetgestion.onrender.com"
export POSTGRES_HOST="..." POSTGRES_PORT="5432"
export POSTGRES_DB="postgres" POSTGRES_USER="postgres" POSTGRES_PASSWORD="..."
python manage.py migrate
gunicorn vetgestion_project.wsgi:application --bind 0.0.0.0:$PORT --workers 3
```

Los nombres de las variables son los que lee `app/vetgestion_project/settings.py`:
`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_SSL`, `DJANGO_ALLOWED_HOSTS`,
`DJANGO_CSRF_TRUSTED_ORIGINS`, `POSTGRES_DB`, `POSTGRES_USER`,
`POSTGRES_PASSWORD`, `POSTGRES_HOST` y `POSTGRES_PORT`.

Archivo `render.yaml` de referencia:

```yaml
services:
  - type: web
    name: vetgestion
    runtime: python
    plan: free
    buildCommand: pip install -r app/requirements.txt && python app/manage.py migrate
    startCommand: gunicorn --chdir app vetgestion_project.wsgi:application --bind 0.0.0.0:$PORT
    envVars:
      - key: DJANGO_SECRET_KEY
        sync: false
      - key: DJANGO_DEBUG
        value: "False"
      - key: DJANGO_SSL
        value: "True"
      - key: DJANGO_ALLOWED_HOSTS
        sync: false
      - key: DJANGO_CSRF_TRUSTED_ORIGINS
        sync: false
      - key: POSTGRES_HOST
        sync: false
      - key: POSTGRES_PORT
        value: "5432"
      - key: POSTGRES_DB
        sync: false
      - key: POSTGRES_USER
        sync: false
      - key: POSTGRES_PASSWORD
        sync: false
```

### 5.3 Lista de verificación de despliegue

- [ ] `DJANGO_DEBUG=False` y `DJANGO_ALLOWED_HOSTS` con el dominio real.
- [ ] `DJANGO_SSL=True` y `DJANGO_CSRF_TRUSTED_ORIGINS` con el origen `https://` real.
- [ ] `DJANGO_SECRET_KEY` generado, no incluido en el repositorio.
- [ ] `.env` presente en `.gitignore`.
- [ ] HTTPS obligatorio; la base de datos solo acepta conexiones con SSL.
- [ ] Cuentas de demostración eliminadas y usuarios reales con contraseña única.
- [ ] Copia de seguridad programada (`pg_dump` diario con rotación).
- [ ] `python manage.py check --deploy` con `DJANGO_DEBUG=False` y `DJANGO_SSL=True`
      informa `System check identified no issues`. En local, con `DJANGO_DEBUG=True`
      y `DJANGO_SSL=False`, el mismo comando informa 5 advertencias de transporte
      seguro, que son esperadas porque el sitio de desarrollo corre en `http://`.

## 6. Solución de problemas

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| `connection to server at 127.0.0.1 port 5433 failed` | Servicio detenido | `pg_ctl -D C:\pgsql\17\data start` |
| `permission denied for table cita` | Se ejecutó la aplicación con el rol equivocado | Revisar `VETGESTION_DB_USER` en `.env` |
| `permission denied for schema public` | Falta aplicar `04_permisos.sql` o falta `GRANT` temporal | Reaplicar `04_permisos.sql` |
| `relation "sp_agendar_cita" does not exist` | Faltó `03_procedimientos_almacenados.sql` | Ejecutar el script `03` |
| `database "test_vetgestion" already exists` | Corridas de prueba interrumpidas | `dropdb -U vetgestion_app test_vetgestion` |
| `too many connections` | Pools de conexiones sin cerrar | Revisar `CONN_MAX_AGE` y cerrar las conexiones al terminar |
