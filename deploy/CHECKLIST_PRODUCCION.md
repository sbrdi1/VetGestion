# Checklist que debe completar Cris

Estado inicial: **pendiente de despliegue**. Las casillas reflejan operación remota, no las comprobaciones locales ya realizadas.

- [ ] VPS/Ubuntu/Python y recursos confirmados; SSH con llave y reglas de firewall revisadas.
- [ ] Dominio real, A/AAAA y DNS comprobados.
- [ ] PostgreSQL y cliente pg_dump compatibles; rol migración propietario separado del rol de ejecución.
- [ ] PostgreSQL privado; rol de ejecución sin superusuario, CREATEDB, CREATE ni propiedad del esquema.
- [ ] Secrets privados fuera del código, archivos 640/600, DEBUG=False y hosts/orígenes exactos.
- [ ] Neon (si se elige): endpoint directo y pooler diferenciados, sslmode verify-full verificado.
- [ ] Inicialización nueva, catálogos y migraciones verificadas; sin datos/cuentas demo.
- [ ] Administrador creado con clave privada, resto de cuentas individuales y perfiles veterinarios.
- [ ] collectstatic; CSS/JS/icono responden 200.
- [ ] systemd-analyze verify, servicio activo, reinicio y arranque automático probados.
- [ ] nginx -t; proxy solo loopback; cabeceras de esquema sustituidas.
- [ ] HTTPS público, cookies Secure, CSRF, certificado y renovación dry-run verificados.
- [ ] Decisión HSTS/subdominios/preload documentada; advertencias check --deploy justificadas o resueltas.
- [ ] Recorrido propietarios → mascota → cita futura → edición → cancelación confirmada.
- [ ] Atención y vacuna por veterinario; ficha y reportes denegados a recepción.
- [ ] Alta de usuarios, reportes y auditoría por administrador comprobados.
- [ ] Logs restringidos, retención y rotación confirmadas.
- [ ] Respaldo diario programado, copia externa cifrada y alertas.
- [ ] Restauración en base nueva, conteos y recorrido comprobados; RPO/RTO medidos.
- [ ] Versión anterior y procedimiento de reversión disponibles.
- [ ] Entregar URL HTTPS, fecha, operador y evidencias de todo lo anterior.

URL real: ____________________ Fecha/hora: ____________________

Responsable: Cris. Observaciones y evidencias: ____________________
