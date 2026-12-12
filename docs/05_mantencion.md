# Plan de mantención

## 1. Alcance

Este documento define cómo se sostiene VetGestión después de la entrega:
quién recibe las solicitudes, cómo se clasifican, qué se hace en cada tipo de
mantención y con qué frecuencia se previenen los problemas.

## 2. Recepción de solicitudes

| Canal | Uso | Responsable |
| --- | --- | --- |
| Correo a la cuenta de la unidad | Solicitudes formales de la clínica. | Analista responsable del proyecto. |
| Bitácora de la aplicación | Reportes de errores con fecha, usuario y detalle. | Analista responsable. |
| Reunión de seguimiento | Priorización de cambios del trimestre. | Cliente y responsable técnico. |

Datos mínimos que debe incluir cada solicitud: fecha, usuario que reporta,
pantalla afectada, pasos para reproducir, resultado esperado y resultado
obtenido. Las capturas de pantalla aceleran la reproducción.

Cada solicitud se registra en una tabla de control con: identificador, fecha,
clasificación, estimación, responsable, estado y fecha de entrega.

## 3. Clasificación de los mantenimientos

| Tipo | Definición | Ejemplo | Prioridad |
| --- | --- | --- | --- |
| **Correctivo** | Corrige un error en el sistema ya entregado. | La agenda no muestra la cita creada hace un minuto. | Alta |
| **Preventivo** | Reduce la probabilidad de falla sin corregir un error existente. | Respaldo diario programado y rotación de contraseñas. | Media |
| **Perfectivo** | Mejora el rendimiento, la usabilidad o la calidad de algo que ya funciona. | Agregar un filtro por especie en la agenda. | Media o baja |
| **Adaptativo** | Ajusta el sistema a un cambio del entorno o de la norma. | Actualización de PostgreSQL 17 a 18. | Según impacto |
| **Evolutivo** | Agrega una funcionalidad nueva no contemplada. | Módulo de inventario de insumos. | Según alcance |

## 4. Protocolo de mantención correctiva

1. **Registro**: se anota la solicitud con su evidencia y se reproduce el
   error en el entorno local sobre `template_vetgestion`.
2. **Diagnóstico**: se identifica la capa afectada (interfaz, servicio,
   procedimiento almacenado o esquema).
3. **Corrección**: se escribe primero la prueba que falla, luego el arreglo, de
   modo que el caso quede cubierto de forma permanente.
4. **Validación**: `python manage.py test vetgestion -v 2` debe quedar en `OK`
   y se repite el recorrido manual de las 16 pantallas.
5. **Despliegue**: se aplican los scripts modificados en la base, se genera un
   `pg_dump` previo y se documenta el cambio.
6. **Cierre**: se informa a la clínica el alcance, la causa y la medida
   preventiva acordada.

Tiempos objetivo: correctivo crítico en 24 horas, correctivo mayor en 3 días
hábiles.

## 5. Protocolo de mantención preventiva

| Tarea | Frecuencia | Herramienta |
| --- | --- | --- |
| Respaldo completo de la base | Diaria | `pg_dump -Fc` con rotación de 7 días. |
| Copia semanal externa | Semanal | Almacenamiento fuera del servidor. |
| Restauración de prueba del respaldo | Mensual | `pg_restore` en una base descartable. |
| Actualización de dependencias | Trimestral | `pip list --outdated` y `pip install -U`. |
| Revisión de la bitácora de auditoría | Mensual | Pantalla de actividad. |
| Verificación de la suite de pruebas | Antes de cada entrega | `python manage.py test`. |
| Revisión de cuentas y roles | Trimestral | Pantalla de usuarios. |

## 6. Protocolo de mantención perfectiva y adaptativa

1. Recopilar la necesidad con el cliente y medir su beneficio.
2. Estimar el esfuerzo en horas y clasificar el tipo de mantención.
3. Incorporar el cambio al tablero de trabajo con su historia de usuario.
4. Implementar siguiendo el patrón arquitectónico existente: vista →
   servicio → procedimiento almacenado, con su prueba.
5. Medir el resultado: tiempo de respuesta, cantidad de errores o uso de la
   nueva función.
6. Documentar en el manual de usuario y, si aplica, entregar capacitación al
   personal de la clínica.

Para cambios de infraestructura (adaptativos) se debe mantener el principio de
minimo privilegio del rol `vetgestion_app` y volver a ejecutar
`04_permisos.sql` tras cualquier migración.

## 7. Versionamiento

- Repositorio Git con rama principal y una rama por funcionalidad.
- Mensajes de commit descriptivos: `fix(agenda): corrige el solapamiento de horas`.
- Cada entrega se etiqueta con `v1.0`, `v1.1`, etc., y se adjunta el resumen de
  cambios al informe final.
- Nunca se versionan secretos: `.env` está en `.gitignore` y solo se distribuye
  `.env.example`.

## 8. Operación diaria y monitoreo

| Aspecto | Práctica |
| --- | --- |
| Usuarios de la aplicación | Uno por persona; prohibido compartir credenciales. |
| Usuarios de base de datos | Solo el rol de la aplicación, con contraseña rotada cada 90 días. |
| Archivos estáticos | Servidos localmente; no hay dependencia de CDN. |
| Registros | El servidor y la bitácora de la aplicación son la fuente de auditoría. |
| Disponibilidad objetivo | 99 % en horario de atención (09:00 a 19:00). |
