# VetGestión — entrega a Cris

**Estado:** código preparado y comprobado localmente. VPS, DNS, TLS público y Neon pendientes de ejecución por Cris. No se ha realizado ninguna conexión a un servidor externo.

Comience por [INSTALACION_VPS.md](INSTALACION_VPS.md). Use Ubuntu 24.04 LTS, Python 3.12, PostgreSQL 17 (local o Neon), Gunicorn, Nginx y systemd como referencia.

## Ya realizado

- Correcciones de RUT, agenda futura, confirmación de cancelación y creación de cuentas con perfiles veterinarios.
- Suite ampliada, instalación en base sintética independiente, revisión Django y navegador. Evidencia en `pruebas/es4/` de la entrega académica.
- Configuración por entorno, proxy HTTPS, estáticos, logs a journal y scripts sin eliminación automática de datos.
- Inicialización protegida: `inicializar_bd` rechaza bases que ya contienen tablas; no reutilizar scripts de instalación para actualizar.

## Debe ejecutar y confirmar Cris

- Elegir VPS, dimensionamiento, dominio y acceso SSH. Referencia inicial: 2 vCPU, 2–4 GB RAM; medir antes de fijar capacidad.
- Confirmar PostgreSQL 17 y cliente `pg_dump` 17 o posterior. Ubuntu 24.04 trae por defecto PostgreSQL 16; instalar 17 desde el repositorio oficial PostgreSQL si la base es 17.
- Crear roles de migración y ejecución separados; asignar secretos privados, dominio y certificados reales.
- Elegir base local o endpoint Neon y comprobar TLS, firewall y restauración.
- Ejecutar instalación, arranque, recorrido por roles y revisión de checklist.
- Entregar URL HTTPS, fecha, salida de comprobaciones y evidencia. Solo entonces podrá declararse desplegado.

## Archivos

`install.sh`: paquetes del SO y directorios. `deploy.sh --initial`: base vacía y estáticos. `deploy.sh --update`: respaldo previo y migraciones. `backup.sh`: dump verificado sin rotación destructiva. `.env.production.example`: valores a reemplazar. `vetgestion.service.example`: arranque y reinicio. `nginx.conf.example`: proxy HTTP inicial; Certbot agrega HTTPS. `gunicorn.conf.py`: servicio solo en loopback.

Los scripts se ejecutan con `bash` (no necesitan bit ejecutable). Se verificó su sintaxis en Git Bash en Windows; systemd, Nginx, Certbot y apt requieren comprobarse en Ubuntu. No se afirma una prueba Linux de extremo a extremo.
