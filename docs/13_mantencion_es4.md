# Plan de mantención ES4 y control de modificaciones

## 1. Responsables y objetivos

Sebastián Bardi mantiene el código/documentación; Cris ejecuta la operación VPS y los respaldos; la encargada de la clínica prioriza y acepta los cambios. Son responsabilidades propuestas que deben confirmarse al entregar el sistema. No se afirma un contrato de soporte. Disponibilidad objetivo: 99 % en horario de atención; RPO 24 h y RTO 4 h, sujetos a medición en el VPS.

## 2. Mantención correctiva

Registrar incidente, reproducir con datos sintéticos, clasificar capa afectada y severidad. Crítico (sin servicio, pérdida de integridad o acceso indebido): atención objetivo en 24 h; mayor (flujo bloqueado con alternativa): 3 días hábiles; menor: siguiente ciclo acordado. Estos tiempos son objetivos, no resultados observados.

Crear regresión que demuestre el fallo, corregir sin alterar funcionalidades ajenas, ejecutar la prueba afectada y suite pertinente. Antes de publicar: respaldo, versión anterior, impacto de migraciones, ventana de mantenimiento y responsable de reversión. Cerrar con causa, solución, evidencia y validación del solicitante. Nunca reproducir sobre producción ni adjuntar contraseñas o historias clínicas reales al ticket.

## 3. Mantención preventiva

| Tarea | Frecuencia | Responsable propuesto | Evidencia |
| --- | --- | --- | --- |
| Revisar servicio, errores, espacio y certificado | Diaria | Cris | Journal y monitoreo |
| Backup PostgreSQL -Fc, catálogo y alerta si falla | Diaria 02:15 | Cris | Archivo privado y salida |
| Copia cifrada fuera del VPS | Semanal | Cris | Registro de copia/validación |
| Revisar errores de permisos y bitácora | Mensual | Administrador clínica | Acta sin datos clínicos |
| Restaurar en base nueva y medir RTO | Mensual | Cris | Conteos y recorrido real |
| Revisar dependencias y avisos del proveedor | Mensual | Mantenedor | Versiones y evaluación |
| Actualizar dependencias tras regresión en staging | Trimestral o parche crítico | Mantenedor/Cris | Suite y registro de despliegue |
| Revisar usuarios, roles y bajas | Trimestral | Clínica | Listado aprobado |
| Verificar renovación TLS | Tras instalación y cambio | Cris | certbot renew --dry-run |

Retención propuesta: 7 diarios y 4 semanales, copia externa cifrada. Los scripts no eliminan respaldos; acordar rotación después de confirmar recuperación. No aplicar `pip install -U` directamente al servicio activo: fijar versión, verificar compatibilidad y probar primero.

## 4. Mantención adaptativa

Para cambio de Ubuntu, Python, PostgreSQL, Neon, pooler, dominio o TLS: inventariar versiones, revisar compatibilidad y preparar staging equivalente. Migrar copia sintética, validar rutinas, sesiones, zonas horarias y permisos. Medir rendimiento, respaldar, documentar plan de reversión y publicar en ventana acordada. No cambiar un endpoint directo por pooler sin probar las variables de sesión transaccionales de auditoría y deshabilitar cursores de servidor.

## 5. Mantención perfectiva

Registrar mejora con beneficio observable y medida previa (latencia, clics o tiempo de tarea). Ejemplos: filtros adicionales, paginación, navegación móvil más corta y exportación administrativa. Estimar, priorizar con la clínica, mantener MVT/cinco capas, probar accesibilidad y medir resultado posterior con el mismo escenario. Una idea no implementada no se documentará como disponible.

## 6. Protocolo de solicitudes de modificación

Canal propuesto: registro compartido de incidencias o correo acordado con la clínica (dirección pendiente, no inventada). La bitácora de la aplicación es evidencia de operaciones; no es un formulario de solicitudes de soporte.

Cada solicitud contiene ID `SM-AAAA-NNN`, fecha, solicitante, módulo, tipo, descripción, pasos, esperado/obtenido, impacto, adjuntos anonimizados, prioridad propuesta, estimación, responsable y criterios de aceptación. Estados: recibida → analizada → aprobada por negocio → en desarrollo → en pruebas → programada → entregada → aceptada/cerrada. Si se rechaza, registrar motivo.

Plantilla: ID ____ Fecha ____ Solicitante ____ Módulo ____ Tipo ____ Impacto ____ Pasos ____ Esperado ____ Obtenido ____ Criterios ____ Estimación ____ Responsable ____ Versión ____ Backup ____ Evidencia ____ Aceptación ____.

## 7. Control de cambios y reversión

Mantener historial por versión, archivos afectados, scripts/migraciones, evidencia, compatibilidad y decisión. No hacer commits ni publicar sin autorización del responsable. En caso de fallo, suspender el cambio, conservar logs, retornar al código previo compatible o restaurar en una base nueva. Nunca ejecutar automáticamente el SQL de instalación sobre una base existente. Documentar restauración y solicitar validación de los flujos de negocio.
