# Manual de instalación VPS — Cris

Referencia: Ubuntu 24.04 LTS, `/srv/vetgestion/code`, usuario de servicio `vetgestion`, venv `/srv/vetgestion/venv`. Sustituir todo texto `REEMPLAZAR_...` por datos confirmados. No hay IP ni dominio asignados en esta entrega.

## 1. Preparación del VPS

**Ejecuta Cris.** Crear usuario SSH con sudo y llave pública. Actualizar el SO según la política del servidor. Permitir SSH antes de habilitar el firewall, y puertos 80/443; mantener PostgreSQL y 8000 sin acceso público. Confirmar reloj, zona horaria y espacio libre. No habilitar UFW sobre un servidor compartido sin revisar sus reglas actuales.

## 2. Dependencias del sistema

Transferir primero el código a una carpeta temporal y ejecutar:

```bash
sudo bash deploy/install.sh
python3 --version
pg_dump --version
nginx -v
```

El script instala Python, venv, cliente PostgreSQL, Nginx y Certbot. **No instala el servidor de base de datos.** Instalar PostgreSQL 17 local desde los paquetes oficiales PGDG si se elige base local. Para Neon basta un cliente compatible con la versión del servidor. No usar `pg_dump` 16 para un servidor 17.

## 3. Transferencia del código

Extraer `VetGestion_Despliegue_VPS_Cris.zip` en `/srv/vetgestion/code`. Deben quedar `app/manage.py`, `bd/` y `deploy/` directamente debajo de `code/`. Para actualizaciones conservar una copia de la versión previa y extraer primero en otra carpeta; no sobrescribir una instalación activa sin respaldo. El script no hace git pull, reset, limpieza ni transferencia remota.

```bash
sudo chown -R root:root /srv/vetgestion/code
sudo chmod -R a+rX /srv/vetgestion/code
```

El usuario del servicio necesita solo lectura del código; la aplicación no recibe cargas multimedia.

## 4. Entorno virtual y dependencias

`install.sh` crea el venv si no existe. Después:

```bash
sudo /srv/vetgestion/venv/bin/python -m pip install -r /srv/vetgestion/code/deploy/requirements-production.txt
```

Gunicorn se instala en Linux; no sustituye al servidor de desarrollo local.

## 5. PostgreSQL local o Neon

### Base local

Como administrador PostgreSQL, crear `vetgestion_migrate` (LOGIN, sin superusuario, propietario de la base) y `vetgestion_app` (LOGIN, NOSUPERUSER, NOCREATEDB, NOCREATEROLE). Utilizar `\password` en `psql` para establecer cada contraseña sin ponerla en la línea de comandos. Crear base UTF8 `vetgestion` propiedad del rol de migración; revocar CREATE a PUBLIC y otorgar USAGE/CREATE sobre `public` al rol de migración. El rol de aplicación no debe ser propietario de tablas ni funciones.

```sql
CREATE ROLE vetgestion_migrate LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE ROLE vetgestion_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE vetgestion OWNER vetgestion_migrate ENCODING 'UTF8';
\connect vetgestion
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO vetgestion_migrate;
```

Estas instrucciones son de primera instalación: si el objeto existe, investigar antes de volver a crearlo. Establecer contraseñas antes de conectarse por TCP. Usar SCRAM en `pg_hba.conf` y escuchar en loopback. `bd/00_creacion_base.sql` queda como referencia local legada, sin contraseña fija; el flujo VPS usa los roles separados anteriores.

### Neon

Cris debe crear/autorizar el proyecto. Usar datos exactos del panel, sin copiar URLs a documentación. `POSTGRES_HOST`, `POSTGRES_DB`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD` se configuran por separado; la aplicación no interpreta `DATABASE_URL`. Establecer `POSTGRES_SSLMODE=verify-full`. Validar CA del sistema y hostname del certificado; no desactivar verificación como solución a un error TLS.

Usar endpoint **directo** para migraciones, `psql` y respaldos. Para la aplicación puede utilizar endpoint directo o pooler; con pooler fijar `POSTGRES_POOLED=True` y `POSTGRES_CONN_MAX_AGE=0`. Crear rol de ejecución `vetgestion_app`, separado del rol propietario. El nombre de la base puede ser el asignado por Neon: `04_permisos.sql` usa la base actual. No ejecutar `00` en Neon. Las variables `set_config(..., TRUE)` de auditoría son locales a la transacción y compatibles con pooling transaccional; verificar este comportamiento en el proveedor antes de publicar.

## 6. Variables de entorno y secretos

Copiar el ejemplo a `/etc/vetgestion/vetgestion.env`; editarlo sin guardarlo dentro del código. Generar clave con `python -c "import secrets; print(secrets.token_urlsafe(64))"`. El resultado es privado. Configurar DEBUG=False, dominio exacto (sin esquema), origen CSRF con https, SSL=True y credenciales del rol de ejecución.

Crear `/etc/vetgestion/migrations.env` con las mismas variables, pero rol propietario y endpoint directo. Este archivo solo será legible por root; el servicio no lo recibe. No exportar credenciales a la shell al ejecutar `deploy.sh`: el archivo de entorno seleccionado debe ser la única fuente de conexión para cada fase.

```bash
sudo chown root:vetgestion /etc/vetgestion/vetgestion.env
sudo chmod 640 /etc/vetgestion/vetgestion.env
sudo chown root:root /etc/vetgestion/migrations.env
sudo chmod 600 /etc/vetgestion/migrations.env
```

Valores con espacios deben ir entre comillas. Los ejemplos son compatibles con el lector Django y con EnvironmentFile de systemd; evitar expansiones de shell y comentarios al final de un valor. HSTS se inicia con 300 segundos; ampliar tras verificar HTTPS. Subdominios y preload son opciones que Cris debe confirmar: `check --deploy` mostrará W005/W021 si se mantienen en False; no son errores del servicio y no se deben ocultar.

## 7. Esquema y migraciones

```bash
sudo bash /srv/vetgestion/code/deploy/deploy.sh --initial
```

Ejecuta `inicializar_bd`: esquema SQL, migraciones `--fake-initial` (incluida 0002 de integridad concurrente), tablas M2M faltantes del esquema legado, procedimientos/disparadores y catálogos de producción. No crea pacientes ni cuentas demo. Después aplica `04_permisos.sql` como propietario. La operación inicial rechaza cualquier base que ya tenga tablas y es transaccional. No ejecutar `02_datos_prueba.sql` en producción.

Crear el administrador mediante shell interactiva con el entorno de ejecución:

```bash
sudo env DJANGO_ENV_FILE=/etc/vetgestion/vetgestion.env /srv/vetgestion/venv/bin/python /srv/vetgestion/code/app/manage.py shell
```

```python
from getpass import getpass
from django.contrib.auth.password_validation import validate_password
from vetgestion.models import Rol, Usuario
nombre = input('Nombre de usuario: ')
clave = getpass('Contraseña privada: ')
validate_password(clave)
Usuario.objects.create_user(username=nombre, password=clave, rol=Rol.objects.get(nombre='administrador'))
```

El rol de negocio administrador no requiere is_superuser ni el panel /admin/. Crear las otras cuentas desde Usuarios y roles → Nuevo usuario. El alta veterinaria crea su perfil profesional.

## 8. Archivos estáticos y multimedia

`deploy.sh` ejecuta `collectstatic --noinput` hacia `app/staticfiles/`. Nginx sirve `/static/`. Bootstrap y scripts se incluyen localmente. No existen formularios de carga ni MEDIA_ROOT en esta versión; no publicar una carpeta media vacía ni inventar una función de adjuntos.

## 9. Gunicorn

Usar `deploy/gunicorn.conf.py`, dos workers iniciales y `127.0.0.1:8000`. Ajustar según memoria/medición. El bind es privado; no exponer el proceso a Internet. La cabecera de esquema se acepta solo desde el proxy en loopback y Nginx la sustituye.

## 10. systemd

```bash
sudo install -m 644 /srv/vetgestion/code/deploy/vetgestion.service.example /etc/systemd/system/vetgestion.service
sudo systemd-analyze verify /etc/systemd/system/vetgestion.service
sudo systemctl daemon-reload
sudo systemctl enable --now vetgestion
sudo systemctl status vetgestion --no-pager
```

Se reinicia automáticamente en caso de fallo. No necesita escribir dentro del código. Verificar que ningún proceso anterior ocupe 8000.

## 11. Nginx

Copiar `nginx.conf.example` a `/etc/nginx/sites-available/vetgestion`, reemplazar dominio y revisar sitios ya habilitados. Crear el enlace en `sites-enabled` si aún no existe; no eliminar configuraciones de otros proyectos.

```bash
sudo nginx -t
sudo systemctl reload nginx
```

La configuración inicial escucha HTTP para la emisión del certificado. Con DJANGO_SSL=True, la aplicación redirige a HTTPS; no considerar operativa la web pública hasta completar Certbot. Los estáticos pueden comprobarse inicialmente por HTTP. Si falla Certbot, corregir DNS/puertos y mantener el servicio sin anunciar.

## 12. Dominio

Configurar registro A con la IP real del VPS. Solo crear AAAA si IPv6 funciona realmente. Confirmar resolución desde fuera del VPS. Registrar en checklist dominio, fecha y resultado; no hay DNS preconfigurado por OpenCode.

## 13. HTTPS

```bash
sudo certbot --nginx -d REEMPLAZAR_DOMINIO_REAL
sudo certbot renew --dry-run
sudo systemctl list-timers certbot.timer
```

Usar un correo operativo privado durante el asistente. Verificar redirección HTTP→HTTPS, cadena y vencimiento del certificado. No activar preload ni incluir subdominios sin revisar todos los hosts. Tras estabilizar, aumentar HSTS a un año y reiniciar.

## 14. Verificación de funcionamiento

```bash
sudo env DJANGO_ENV_FILE=/etc/vetgestion/vetgestion.env /srv/vetgestion/venv/bin/python /srv/vetgestion/code/app/manage.py check --deploy
curl -I https://REEMPLAZAR_DOMINIO_REAL/entrar/
curl -I https://REEMPLAZAR_DOMINIO_REAL/static/css/vetgestion.css
```

Revisar cookies Secure/HttpOnly, login/logout y 403 por rol. Crear propietario con RUT válido, mascota, cita futura, reagendar y cancelar confirmando. Veterinario registra atención/vacuna y ve ficha; recepción no accede a ficha ni reportes. Administrador administra usuarios y consulta bitácora. No utilizar datos reales para el smoke. Archivar evidencias y ejecutar CHECKLIST_PRODUCCION.md.

## 15. Logs

```bash
sudo journalctl -u vetgestion --since today --no-pager
sudo systemctl status nginx --no-pager
```

Gunicorn/Django usan stdout/stderr y journald. Nginx usa sus logs con logrotate del paquete; el formato combined incluye URL y query: tratarlo como dato restringido y limitar retención/acceso. Fijar límite de journal (referencia 200 MB) en la política del servidor y confirmar rotación Nginx. La bitácora de negocio es de solo agregado para el rol de ejecución. No registrar contraseñas ni copiar diagnósticos en observaciones administrativas.

## 16. Respaldos y recuperación

```bash
sudo bash /srv/vetgestion/code/deploy/backup.sh
```

Programar diariamente a las 02:15 con cron de root: `15 2 * * * /bin/bash /srv/vetgestion/code/deploy/backup.sh`. Configurar alertas por salida no cero. Con Neon, usar `DJANGO_ENV_FILE=/etc/vetgestion/backup.env` con endpoint directo y credenciales de lectura suficientes; aplicar permisos 600. Conservar 7 diarios y 4 semanales cifrados, una copia semanal fuera del VPS y realizar prueba mensual de restauración. Los scripts **no borran automáticamente respaldos**: Cris debe implementar rotación tras verificar las copias externas. RPO objetivo 24 h; RTO objetivo 4 h, pendientes de simulacro VPS.

Restaurar en una base NUEVA y vacía, nunca sobre la base activa: `pg_restore --exit-on-error --no-owner --no-privileges -d BASE_RECUPERACION archivo.dump`, usando variables privadas/libpq y el rol propietario. Aplicar permisos `04`, comprobar conteos, migraciones y recorrido; cambiar conexión solo tras validarlo. `pg_restore --list` valida el catálogo pero no demuestra recuperación completa. No se afirma recuperación en el VPS hasta ejecutar el simulacro.

## 17. Actualización y reversión

Preparar versión nueva separada y guardar la anterior. Ejecutar pruebas sobre base independiente antes de transferir. Copiar solo el código de la versión elegida a la ruta configurada en ventana de mantenimiento. `sudo bash deploy/deploy.sh --update` hace backup antes de migrar; no reejecuta esquema, seeds ni rutinas SQL. Los cambios de funciones requieren aplicar explícitamente `03_procedimientos_almacenados.sql` como propietario y luego `04`; revisar compatibilidad de firmas antes de hacerlo. El script usa CREATE OR REPLACE para conservar permisos; no admite sustitución automática de firmas antiguas incompatibles.

Tras validar, reiniciar con `sudo systemctl restart vetgestion` (o `RESTART_SERVICE=True` al invocar el script). Si falla, revisar logs, volver al código anterior cuando la migración sea compatible. Si cambió el esquema de forma incompatible, restaurar backup en base nueva y apuntar a ella. No ejecutar migraciones inversas a ciegas. Registrar versión, backup, operador, resultados y URL en el acta de despliegue.
