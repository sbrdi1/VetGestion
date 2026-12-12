# Registro de avance por fases — ES4

## Fase 1. Auditoría — realizada

Se ejecutó git status antes de modificar. Existían cambios previos sin confirmar en README, plantillas, formularios, vistas, configuración, SQL y documentación; se conservaron. Se recuperaron el plan anterior, sus 10 historias/30 criterios, la plantilla Informe 4 y las pruebas. La suite inicial tenía 102 métodos, frente a evidencia histórica de 46. La pauta completa con ponderaciones no está en el repositorio; se trabajó con los objetivos de la plantilla y los cinco indicadores aportados.

## Fase 2. Finalización — realizada y comprobada en bases aisladas

Corregidos RUT, agenda futura, cancelación confirmada, creación de usuarios/perfiles, parámetros inválidos, período de reportes, mensajes SQL, datos sintéticos, inicialización protegida, tablas internas omitidas y ayuda demo en producción. Se agregaron migraciones 0002 (integridad/concurrencia/reactivación de agenda) y 0003 (fecha clínica Chile). Los controles de roles previos se preservaron y volvieron a probarse.

## Fase 3. Pruebas — realizada

102 pruebas de línea base, luego 27 adicionales: ejecución final 129/129, cero fallos/errores/omisiones. Se conservan salidas de los dos defectos detectados durante las repeticiones (formulario duplicado y diferencia UTC/Chile). Navegador por tres roles, 40 verificaciones de ancho y seis formularios con errores reales. Dos conexiones compitieron por una reserva: solo una persistió. Se probó instalación sin usuarios demo, rechazo de reinicialización y restauración en otra base local nueva. Además se recuperó la base QA completa: conteos y huellas de datos idénticos en las 12 tablas del dominio (`recuperacion_datos.json`). Se contrastó directamente el DOCX de Sumativa 1: diez tablas de historias, tres criterios por historia (`fuentes_requisitos.json`). Fuentes: `pruebas/es4/`.

## Fases 4 y 5. Preparación VPS y entrega a Cris — archivos preparados

Carpeta deploy con todos los archivos solicitados, más requirements de Linux y helper de backup. Guía de 17 pasos, roles de ejecución/migración separados, variables privadas, compatibilidad Neon, Gunicorn loopback, Nginx, systemd, Certbot, logs, respaldo y reversión. Se comprobó Django, collectstatic, backup real, modelo/migraciones y sintaxis Bash. La ejecución en Ubuntu y los servicios remotos permanecen pendientes de Cris.

## Fase 6. Documentación académica — realizada

Documentación técnica/clases, dos láminas y modelo completo PlantUML, usuario, instalación, plan de mantención de cuatro tipos, protocolo de modificación, guion de exposición, cierre y trazabilidad actualizados. Las cifras se derivan de inventario y evidencia, no de una calificación esperada. Exposición y aceptación formal de clínica/docente pendientes de ocurrir.

## Fase 7. Informe final — generado y revisado

Informe DOCX y PDF con la plantilla oficial, portada institucional, datos del estudiante/docente, fecha 12/12/2026, índice paginado, papel carta, márgenes de 2,5 cm, Calibri 11, títulos 14 y subtítulos 12 en negrita. Se revisaron texto extraído y páginas renderizadas. Siete manuales/documentos PDF en docs/pdf. La versión ES4 que ya existía se conserva con hash en informes/anteriores.

## Fase 8. Paquetes y verificación final

`tools/empaquetar_es4.py` genera los dos ZIP en dist mediante lista permitida, normaliza texto para Linux, excluye secretos reales, .env, Git, cachés, venv, dumps y logs; revisa integridad ZIP y hashes de cada archivo. El resultado y SHA-256 de cada paquete se registran en `dist/VERIFICACION_ENTREGABLES.json`. Se extrajeron ambos en carpetas temporales y sus copias distribuidas aprobaron check --deploy sin errores ni advertencias; evidencia en `pruebas/es4/paquetes.json`. Los archivos de demostración se identifican como datos sintéticos de pruebas, nunca pacientes de producción.

## Entorno habitual preservado

No se cambió app/.env ni se migró la base habitual vetgestion. Las nuevas migraciones se ejecutaron y validaron en las bases aisladas de ES4. Para actualizar una instancia existente, su **propietario PostgreSQL** debe aplicar migrate y luego 04_permisos.sql; el rol local vetgestion_app no es propietario de las funciones originales. Mientras tanto se puede ejecutar la versión verificada con `python tools/servidor_qa.py`, que selecciona expresamente la base sintética QA sin editar .env. Para una instalación nueva, el flujo productivo está probado con inicializar_bd.

No hubo compras, conexiones a Neon/VPS, commits, push ni eliminación de la base de operación. Cris debe completar el checklist, verificar Linux/DNS/HTTPS/respaldos y entregar URL/evidencias antes de declarar el despliegue operativo.
