# Cierre técnico ES4 — VetGestión

Estudiante: Sebastián Bardi. Docente: Patricio Araya. Carrera: Analista Programador. Asignatura: Taller de Diseño y Desarrollo de Soluciones. Entrega: 12/12/2026.

## 1. Alcance y fuentes

Se recuperó el plan `09_fase_4_plan_pruebas.md`: conserva **10 historias y 30 criterios**, contrastados con sus tablas HU01–HU10. Se inspeccionaron código Python, modelos, servicios, permisos, formularios, rutas, plantillas, estáticos, migración inicial, SQL, README, documentación, pruebas e informes existentes. El inventario de clases se genera desde los modelos reales; las interfaces y cinco capas se conservaron.

Antes de modificar se ejecutó `git status --short --branch`: había 16 archivos modificados y archivos nuevos de fases anteriores. Se mantuvieron esos cambios y los informes previos. No se hicieron commits ni push. El informe ES4 anterior se guarda con hash en `informes/anteriores/` antes de generar la versión nueva.

La plantilla oficial disponible es `plantillas/Plantilla_Informe_4.docx`; sus objetivos y las cinco referencias de evaluación aportadas por el estudiante se relacionan en este cierre. No se encontró una rúbrica oficial adicional con ponderaciones detalladas: esa parte requiere contraste docente, no se inventa una calificación.

## 2. Hallazgos y correcciones

| ID | Hallazgo | Corrección / evidencia |
| --- | --- | --- |
| HT-RUT-01 | Pesos 2/1 incorrectos | Módulo 11 con ciclo 2..7; vectores 12345678-5, 9876543-3, 6-K y 14-0. |
| H-01 | Agenda abría hoy tras cita futura | Redirección conserva fecha al crear, editar y cambiar estado. |
| H-02 | Cancelación sin confirmación | Pantalla intermedia obligatoria en servidor; volver no modifica la cita. |
| H-03 / RF02 | No existía creación de usuarios | Nuevo formulario administrativo, validadores Django, hash y perfil profesional automático. |
| ES4-01 | Filtros no numéricos podían causar error | Conversión segura en propietarios/agenda. |
| ES4-02 | Desglose de reportes ignoraba período | Citas por estado y atenciones por profesional usan las mismas fechas. |
| ES4-03 | Inicialización SQL eliminaba objetos/datos | Scripts 01/02 ahora rechazan objetos/datos existentes; comando inicial transaccional. |
| ES4-04 | fake-initial omitía tablas de permisos M2M | inicializar_bd crea las relaciones faltantes de AbstractUser. |
| ES4-05 | RUT sintéticos de seed incorrectos | Corregidos los seis verificadores del SQL para bases nuevas; base local existente sin cambios. |
| ES4-06 | Errores SQL podían mostrarse al usuario | Servicio limita mensajes de negocio y usa un aviso genérico para otros errores de BD. |
| ES4-07 | Bitácora de citas copiaba observaciones | El trigger registra ID del estado, sin texto libre. |
| ES4-08 | Sin configuración Linux completa | Gunicorn, proxy TLS, systemd, SSL PostgreSQL, logs y scripts de respaldo. |
| ES4-09 | Nuevo formulario fallaba con duplicado | Regresión detectó None en username; corregido y suite repetida. |
| ES4-10 | Consola navegador detectó favicon 404 | Icono local incluido; recorrido repetido sin errores. |
| ES4-11 | Cuentas demo visibles en producción | Se ocultan con DEBUG=False; instalación productiva no carga usuarios de ejemplo. |
| ES4-12 | Solapamiento concurrente o al reactivar | Migración 0002/trigger: dos sesiones compiten, una sola reserva persistida; regresión de reactivación. |
| ES4-13 | Fecha UTC distinta del día clínico | Fallo real al cruzar medianoche UTC: SQL y Django usan America/Santiago; migración 0003. |

## 3. Ejecución del plan de pruebas (2.1.5)

La línea base descubrió y ejecutó **102 pruebas, todas aprobadas**, en 325,134 s. No detectaba las brechas anteriores porque sus aserciones eran insuficientes (por ejemplo, generaban el RUT esperado con el propio algoritmo erróneo). Se añadieron 27 casos de regresión/aceptación; una ejecución intermedia de 127 tuvo 126 aprobadas y 1 error en el formulario nuevo. Tras corregirla, 127 casos pasaron; se añadieron dos regresiones para reactivación de citas y el estado No asistió. La primera corrida de 129 tuvo 128 aprobadas y un fallo de alertas al cambiar el día UTC; se corrigió la fecha clínica y se repitió. Las salidas intermedias se conservan con sufijo anterior. Resultado final:

| Ejecutadas | Aprobadas | Fallos | Errores | Omitidas | Duración (s) |
| --- | --- | --- | --- | --- | --- |
| 129 | 129 | 0 | 0 | 0 | 158.914 |

| Archivo | Métodos reales |
| --- | --- |
| test_es4.py | 27 |
| test_seguridad.py | 55 |
| test_servicios.py | 20 |
| test_vistas.py | 27 |

La fecha real de ejecución final (UTC) es 2026-12-12T00:18:39.349884+00:00. El archivo JSON lista cada método y el comando. La duración corresponde a esa corrida, no a una estimación. No se mide cobertura de líneas ni se afirma ausencia absoluta de defectos.

## 4. Entorno y aislamiento

Python 3.12.10, Django 5.2.17 y PostgreSQL 17.11 local (Windows). Base automatizada `test_vetgestion_es4_20261211`, creada desde `template_vetgestion_es4_20261211`; Django revierte transacciones y destruye exclusivamente la base `test_` al finalizar. La plantilla ES4 se construye desde esquema/fixtures sintéticos del repositorio, no desde pacientes de operación. El navegador usa otra base `vetgestion_es4_qa_20261211`. Los cambios de UI no alteran la plantilla; la base operacional `vetgestion` se conserva.

Reproducción local: `python tools/preparar_qa.py`, luego `python tools/es4_checks.py final`. Se requiere rol de QA con CREATEDB; no conceder ese privilegio al rol productivo. Para navegador iniciar `python tools/servidor_qa.py` y ejecutar `tools/qa_browser.py` y `tools/qa_formularios.py`; Chromium/Playwright son herramientas de QA, no dependencias del servicio. La ruta de Chromium en esos scripts corresponde a esta estación y debe adaptarse en otra máquina.

## 5. Funcionales, integrales, sistema, seguridad y base de datos

Las pruebas funcionales verifican entradas positivas/negativas, login/logout, propietarios, mascotas, citas futuras, reagendamiento/cancelación, ficha, vacunas, reportes y alta de usuarios. Las integrales usan ORM y funciones reales PostgreSQL: disponibilidad, historial unificado, resumen, búsqueda, auditoría y validación de mascota activa. La edición de mascota conserva los identificadores de atenciones y vacunas.

Seguridad: sesión obligatoria, 403 por rol, CSRF con Client(enforce_csrf_checks=True), vínculo de mascota por URL y profesional por sesión, privacidad clínica de recepción, no auto-desactivación administrativa y mensajes genéricos ante errores de integridad. Se corrigen los casos del RUT que antes validaban resultados incorrectos. La autorización técnica no equivale a una auditoría externa ni a un pentest completo.

La instalación nueva y la restauración se probaron realmente en dos bases locales vacías: `vetgestion_es4_instalacion_tz_20261211` y `vetgestion_es4_restauracion_tz_20261211`. Se comprobaron 3 roles, 6 estados, 5 especies, tablas internas, cero usuarios/pacientes demo, las tres migraciones, tres triggers restaurados y rechazo a reinicializar. `configuracion.json` registra check, migraciones sin cambios de modelo pendientes, collectstatic, backup real y sintaxis Bash. El dump privado no se distribuye.

## 6. Navegador y rendimiento local

Se verificaron 31 respuestas 200 por pantallas/rol y 40 mediciones de ancho. Chromium no registró errores de consola, excepciones de página ni solicitudes fallidas en la ejecución final. Se guardaron capturas reales de la aplicación; seis formularios mostraron errores de servidor y marcas de campo obligatorio. Las respuestas 403 de la suite son resultados esperados, no pantallas que debieran devolver 200.

| Rol | Repeticiones | Mediana ms | p95 ms | Máximo ms |
| --- | --- | --- | --- | --- |
| admin | 20 | 184.5 | 285.4 | 305.2 |
| recepcion | 20 | 181.9 | 241.4 | 273.2 |
| veterinario | 20 | 187.5 | 236.5 | 313.1 |

Tres sesiones autenticadas concurrentes, una por rol, búsqueda `Luna`, una consulta de calentamiento y 20 repeticiones por sesión; dataset inicial de 10 mascotas y 6 propietarios, con citas sintéticas añadidas por el recorrido. El p95 usa rango más próximo (posición 19 de 20). Todas las observaciones locales estuvieron bajo 3000 ms. No es prueba de capacidad VPS ni de grandes volúmenes; debe repetirse con carga/datos representativos antes de fijar SLA.

## 7. Documentación y entrega (2.1.6)

Documento técnico de clases y servicios: `12_documentacion_tecnica_es4.md`. Manual de usuario actualizado: `02_manual_usuario.md`. Instalación Linux de 17 pasos: `deploy/INSTALACION_VPS.md`. Plan de mantención: `13_mantencion_es4.md`. Diagrama del modelo completo en `diagramas/es4_clases.puml` y dos láminas PNG legibles. Se entregan versiones PDF de manuales y el informe DOCX/PDF con portada oficial, índice actualizado y numeración.

## 8. Operación, mantención y exposición (2.1.7–2.1.9)

El plan define correctivo, preventivo, adaptativo y perfectivo; responsables propuestos, frecuencia, prioridad, evidencia y reversión. El protocolo de modificación registra solicitud, impacto, criterios, estimación, versión y aceptación. El guion `14_exposicion_es4.md` organiza una demostración de 10 minutos. La exposición y aceptación formal de la clínica están pendientes y no se presentan como realizadas.

Variables/criterios trazables: rol de usuario, fecha/hora/duración, RUT estándar, vínculo de mascota/profesional, intervalo inclusivo de reportes, alerta 0–30 días, anchos 360/390/768/1440, latencia local y estado de infraestructura. Cada resultado tiene fuente; se mantienen separados los objetivos operacionales y las mediciones reales.

## 9. Despliegue pendiente y límites conocidos

Cris debe configurar Ubuntu, PostgreSQL/Neon, roles separados, dominio, systemd, Nginx y Certbot, programar respaldos, verificar recuperación y entregar URL HTTPS. Se preparó referencia con DEBUG=False, hosts/orígenes explícitos, TLS PostgreSQL y logs. `check --deploy` pasó sin advertencias en un entorno de referencia con HSTS/subdominios/preload activos; el ejemplo operativo inicia HSTS de forma gradual y deja W005/W021 hasta que Cris decida esas opciones. Ninguna advertencia se silencia en el código.

No se han ejecutado apt, Nginx, systemd ni Certbot en Linux; aquí se comprobó sintaxis de scripts, configuración Django y flujos sobre PostgreSQL local. Neon no fue conectado ni contratado. Se agregó la migración 0002 con un tercer trigger que serializa escrituras por profesional y rechaza solapamiento también en edición/reactivación. Dos conexiones PostgreSQL reales compitieron por el mismo bloque: una confirmó y otra fue rechazada, persistiendo una sola reserva (`concurrencia.json`). Esto verifica ese escenario local de concurrencia; no certifica capacidad ni todos los niveles de aislamiento de un proveedor externo.

## 10. Cumplimiento y fuentes de evidencia

| Indicador aportado | Respuesta | Evidencia / condición |
| --- | --- | --- |
| 2.1.5 Plan de pruebas | Ejecutado; 129/129 y regresión documentada | final.txt/json, navegador.json, formularios.json, matriz |
| 2.1.6 Documentación | Técnica, clases, diagramas, instalación y usuario | docs, deploy, manuales PDF e informe |
| 2.1.7 Mantención | Cuatro tipos y protocolo de cambios | 13_mantencion_es4.md |
| 2.1.8 Exposición | Informe y guion preparados; presentación pendiente | 14_exposicion_es4.md; no se inventan asistentes |
| 2.1.9 Información, variables y criterios | 10 HU / 30 CA, entorno, datos y límites explícitos | 11_trazabilidad_es4.md y metadatos |
