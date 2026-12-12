# Plan de pruebas y resultados

> Resultados vigentes ES4: [`10_cierre_es4.md`](10_cierre_es4.md), matriz [`11_trazabilidad_es4.md`](11_trazabilidad_es4.md) y salida real `pruebas/es4/final.txt`. Se ejecutaron 129 pruebas, todas aprobadas. Las cifras y recorridos descritos más abajo pertenecen a etapas previas; no sustituyen esta nueva evidencia.

**Comando:** `python manage.py test vetgestion -v 2`
**Resultado:** `Ran 102 tests ... OK`
**Evidencia completa:** [`../pruebas/resultados_pruebas.txt`](../pruebas/resultados_pruebas.txt)

---

## 1. Estrategia

La estrategia combina cuatro niveles de prueba:

| Nivel | Qué verifica | Herramienta |
| --- | --- | --- |
| Unidad | Reglas de una función o vista aislada. | `django.test.SimpleTestCase` |
| Integración | Interacción Django ↔ PostgreSQL: ORM, procedimientos y disparadores. | `django.test.TestCase` |
| Sistema | Flujos completos por rol, de punta a punta sobre la base real. | Clases de pruebas funcionales |
| Aceptación del usuario | Criterios de aceptación del cliente sobre la interfaz. | Recorrido manual con evidencia gráfica |

## 2. Entorno de pruebas

- Las pruebas se ejecutan sobre `test_vetgestion`, creada desde la plantilla
  `template_vetgestion` (declarada en `settings.py`).
- La plantilla contiene el esquema, los procedimientos, los disparadores, los
  permisos y las 19 migraciones aplicadas, de modo que las pruebas arrancan
  siempre desde un estado conocido y reproducible.
- Ninguna prueba modifica la base de datos de trabajo `vetgestion`.
- Cada prueba corre dentro de una transacción que se revierte al terminar.

## 3. Casos de prueba (102)

La suite se organiza en tres archivos: `test_servicios.py` (20), `test_vistas.py`
(27) y `test_seguridad.py` (55).

### 3.1 `PruebaEsquema` — esquema y datos de apoyo (4)

| Caso | Criterio de aceptación |
| --- | --- |
| Existen todas las tablas del dominio | Las 12 tablas están creadas con sus columnas. |
| Existen las vistas de apoyo | `vw_citas_agenda` y `vw_historial_completo` responden. |
| Los datos de prueba están cargados | Hay propietarios, mascotas, citas, atenciones y vacunas. |
| Los tres roles del proyecto existen | `administrador`, `recepcion` y `veterinario` están cargados. |

### 3.2 `PruebaRegistrarCita` — procedimiento de agenda (5)

| Caso | Criterio de aceptación |
| --- | --- |
| Agenda una cita nueva y devuelve su identificador | `sp_registrar_cita` inserta y retorna el `id`. |
| Permite una cita justo al terminar la anterior | Dos citas consecutivas (10:00 y 11:00) coexisten. |
| Rechaza una cita con horario solapado | Excepción: *El profesional ya tiene una cita en ese horario*. |
| Rechaza una duración inferior al mínimo | Excepción: *La duración mínima es de 10 minutos*. |
| Rechaza una cita para una mascota inexistente | Excepción: *La mascota no existe o está inactiva*. |

### 3.3 `PruebaDisponibilidad` — cálculo de horarios (1)

| Caso | Criterio de aceptación |
| --- | --- |
| Omite horarios ocupados por el profesional | `sp_disponibilidad_profesional` no devuelve horas ya usadas. |

### 3.4 `PruebaHistorialYReportes` — consultas de negocio (7)

| Caso | Criterio de aceptación |
| --- | --- |
| El historial consolida atenciones y vacunas | La ficha muestra ambos tipos de registro. |
| El historial de una mascota sin antecedentes | Devuelve vacío sin error. |
| El resumen clínico cuadra con las tablas | Los totales coinciden con un `COUNT` directo. |
| El resumen clínico filtra por período | Respeta las fechas inicial y final. |
| Vacunas por vencer respeta el plazo | Solo incluye las que vencen dentro de los días indicados. |
| La búsqueda de mascotas encuentra por propietario | *Muñoz* devuelve todas sus mascotas. |
| La búsqueda ignora textos muy cortos | Con menos de tres caracteres no consulta. |

### 3.5 `PruebaDisparadores` — auditoría y validación (3)

| Caso | Criterio de aceptación |
| --- | --- |
| El disparador registra la creación de citas | La bitácora guarda la acción `CREAR` con detalle legible. |
| El disparador registra el usuario de la sesión | La bitácora guarda el `usuario_id` leído de `vetgestion.usuario_id`. |
| El disparador rechaza atención en mascota inactiva | Excepción del disparador `validacion_atencion`. |

### 3.6 `PruebaAcceso` — autenticación (3)

| Caso | Criterio de aceptación |
| --- | --- |
| El visitante es derivado al formulario de ingreso | Un usuario anónimo no accede a las vistas. |
| La sesión iniciada llega al panel | Redirección a `/` con contexto de usuario. |
| Credenciales inválidas no inician sesión | Vuelve al formulario con mensaje de error. |

### 3.7 `PruebaPermisos` — matriz de roles (5)

| Caso | Criterio de aceptación |
| --- | --- |
| El administrador accede a los reportes | HTTP 200. |
| Recepción no accede a los reportes | HTTP 403. |
| Recepción no registra una atención clínica | HTTP 403; solo veterinario o administrador. |
| Veterinario no administra los usuarios | HTTP 403; solo el administrador puede. |
| El administrador cambia el rol de un usuario | El rol queda actualizado en la base y queda auditado. |

### 3.8 `PruebaRegistroDeDatos` — formularios de alta (7)

| Caso | Criterio de aceptación |
| --- | --- |
| Registra un propietario desde el formulario | Alta correcta. |
| Rechaza un RUT mal formado | El formato se valida en el formulario. |
| Rechaza un RUT con dígito verificador incorrecto | Se calcula el verificador módulo 11. |
| Registra una mascota | Alta con propietario asociado. |
| Registra una atención clínica como veterinario | Alta con diagnóstico obligatorio. |
| Registra una vacuna con próxima dosis | Alta validando coherencia de fechas. |
| Rechaza una vacuna con próxima dosis anterior | Validación de formulario. |

### 3.9 `PruebaAgenda` — flujo de la agenda (5)

| Caso | Criterio de aceptación |
| --- | --- |
| Agenda una cita disponible | El flujo completo desde la interfaz funciona. |
| Muestra el error de horario ocupado | El mensaje llega al usuario. |
| Cambia el estado de una cita | *Agendada* pasa a *Confirmada* con observación. |
| La agenda muestra las citas de la fecha | Lista todas las citas del día. |
| La agenda ignora una fecha inválida | No genera error 500. |

### 3.10 `PruebaConsultas` — paneles y reportes (7)

| Caso | Criterio de aceptación |
| --- | --- |
| El panel muestra las citas de hoy | La lista contiene la cita creada para la fecha actual. |
| Filtra propietarios por texto | Búsqueda por nombre o RUT. |
| Busca mascotas por nombre de propietario | Resultados correctos. |
| La ficha muestra el historial consolidado | Atenciones y vacunas visibles. |
| Una ficha inexistente responde 404 | Manejo de recurso no encontrado. |
| La bitácora muestra los movimientos | La auditoría es visible para el administrador. |
| El reporte filtra por período | Los indicadores cambian con las fechas. |

### 3.11 `test_seguridad.py` — controles de la Fase 2 (55)

Estas pruebas cubren los estándares de seguridad. El detalle de cada control está
en [`../SEGURIDAD.md`](../SEGURIDAD.md).

| Clase | Casos | Qué verifica |
| --- | --- | --- |
| `PruebaMatrizDePermisos` | 3 | La matriz documentada declara los tres roles y coincide con `PERMISOS_POR_RECURSO`. |
| `PruebaAutorizacionPorRol` | 7 | Cada rol recibe 200 o 403 según la matriz; el intento denegado se audita sin credenciales. |
| `PruebaPaginasDeError` | 4 | 403 y 500 usan plantillas propias y no filtran trazas. |
| `PruebaOcultamientoClinico` | 5 | Recepción no ve diagnósticos, alertas de vacunas ni enlaces a la ficha. |
| `PruebaVinculacionDeMascotaPorUrl` | 6 | La mascota y el profesional los impone la URL y la sesión, no el formulario. |
| `PruebaValidacionesDelServidor` | 13 | RUT, teléfono, peso, microchip, duración, fechas y solapamiento. |
| `PruebaSolapamientoAlEditar` | 3 | La edición reproduce la regla de `sp_registrar_cita`. |
| `PruebaProteccionDeCuentas` | 3 | El administrador no puede autodesconfigurarse. |
| `PruebaErroresDeIntegridad` | 3 | Mensaje genérico ante `IntegrityError`; sin `except Exception` en las vistas. |
| `PruebaProteccionCsrf` | 2 | Un `POST` sin token recibe 403. |
| `PruebaConfiguracionDelProyecto` | 6 | `/admin/` no publicado, `SECRET_KEY` obligatoria, middlewares y cabeceras. |

## 4. Pruebas de sistema y de aceptación

Complementan la suite automatizada:

| Prueba | Resultado |
| --- | --- |
| Recorrido de las 16 rutas con los 3 usuarios | 48 respuestas HTTP 200 sin errores. |
| Validación en navegador (DOM y estilos) | 0 errores de consola, 0 peticiones fallidas. |
| Capturas de pantalla de 16 pantallas | Generadas en [`../capturas/app`](../capturas/app). |
| Vista responsiva a 390 px de ancho | El panel mantiene la navegación utilizable. |
| `python manage.py check` | 0 problemas reportados. |
| `python manage.py check --deploy` con `DJANGO_DEBUG=False` y `DJANGO_SSL=True` | `System check identified no issues`. |
| `python manage.py check --deploy` con los valores locales (`DJANGO_DEBUG=True`, `DJANGO_SSL=False`) | 5 advertencias de transporte seguro (HSTS, redirección HTTPS, cookies seguras y `DEBUG`), esperadas porque el entorno de desarrollo corre en `http://`. |
| Revisión de archivos con SHA256 contra el estado inicial de la fase | Solo cambió lo previsto; ver informe de la fase. |

## 5. Pruebas de seguridad realizadas

Las 55 pruebas de `test_seguridad.py` cubren los controles automatizados:

| Prueba | Resultado |
| --- | --- |
| Usuario anónimo en cada vista protegida | Redirección 302 al ingreso. |
| Usuario con sesión y rol insuficiente | HTTP 403 en cada recurso de la matriz. |
| Recepción intentando registrar atención o vacuna | HTTP 403. |
| Veterinario intentando administrar usuarios, reportes o auditoría | HTTP 403. |
| Intento denegado | Queda registrado en la bitácora con la acción `DENEGAR`. |
| Recepción en el panel | Sin diagnósticos, sin alertas de vacunas y sin enlaces a la ficha. |
| `POST` con identificadores de negocio manipulados | La mascota y el profesional los impone el servidor. |
| RUT, teléfono, peso, microchip, duración y fechas | Validados en el servidor. |
| Solapamiento al editar una cita | Reproduce la regla de `sp_registrar_cita`. |
| `POST` sin token CSRF | HTTP 403. |
| `IntegrityError` simulado | Mensaje genérico; no expone nombres de tablas ni de restricciones. |
| `/admin/` sin `DJANGO_ENABLE_ADMIN` | No está publicado. |
| Arranque sin `DJANGO_SECRET_KEY` | La aplicación no inicia. |
| Permisos SQL del rol de la aplicación | Sin `CREATE` en el esquema; `EXECUTE` solo en las rutinas; `EXECUTE` revocado a `PUBLIC`; `bitacora` sin `UPDATE`/`DELETE`/`TRUNCATE`. |
| Contraseñas almacenadas | Hash `pbkdf2` de Django, nunca en texto plano. |
| Plantillas | Salida escapada por defecto de Django; sin `{% autoescape off %}` en datos de usuario. |
| Consultas SQL | Parámetros en todas las llamadas; sin concatenación de texto del usuario. |

## 6. Defectos encontrados y corregidos durante las pruebas

| Defecto | Causa | Corrección |
| --- | --- | --- |
| `invalid input syntax for type integer: ""` al crear una cita | El disparador convertía una sesión sin usuario en entero. | `NULLIF(current_setting(...), '')::INTEGER` en `trg_bitacora_cita`. |
| RUT con guion no aceptado | El formulario comparaba el formato sin normalizar. | Normalización del RUT antes de validar. |
| Fecha no guardada en los formularios | Campo `DateInput` sin formato ISO. | Widget con `type="date"` y formato `%Y-%m-%d`. |
| Navegación "anterior/siguiente" de la ficha | No se aplicaba el orden de las atenciones. | Orden por fecha descendente con paginación. |
| Mensajes de éxito duplicados | Se mostraban en la vista y en la plantilla. | Se dejó solo el bloque global de `base.html`. |
| `vacuna` sin fecha de próxima dosis en el reporte | Nombre de la columna de salida distinto al esperado. | Salida renombrada a `vaccine_nombre` y actualizada la lectura en `servicios.py`. |
| Tests: estado de cita no cambiaba | El test enviaba el mismo estado inicial. | Se envía explícitamente el estado *Confirmada*. |
| Schema desactualizado tras cambiar `mascota.sexo` | La base conservaba el `VARCHAR(8)`. | `ALTER TABLE ... VARCHAR(12)` y script actualizado. |

### 6.1 Defectos detectados y corregidos en la Fase 2

| Defecto | Causa | Corrección |
| --- | --- | --- |
| Recepción podía abrir la ficha clínica y la auditoría | Las vistas solo exigían sesión iniciada. | Decoradores de rol en `permisos.py`; respuesta 403 y registro del intento. |
| Una atención o vacuna podía guardarse en otra mascota | El formulario aceptaba el campo `mascota`. | La mascota se toma de la URL y el campo se retira del formulario. |
| Un veterinario podía registrar a nombre de otro profesional | El selector `profesional` quedaba disponible. | El servidor lo fija desde el perfil de la sesión. |
| Se podía asociar una cita de otra mascota a una atención | La consulta de citas no estaba filtrada. | Selector limitado a la mascota de la URL y validación en `clean()`. |
| Panic en `/actividad/?pagina=abc` | `int()` sobre texto no numérico. | `_entero_seguro` devuelve `None` en vez de propagar la excepción. |
| Usuario administrador podía desactivarse a sí mismo | No había control sobre el propio `usuario_id`. | Rechazo en la vista y controles deshabilitados en la plantilla. |
| El mismo cambio de estado de cita se auditaba dos veces | La vista y el disparador escribían en la bitácora. | Se deja solo el disparador, que además conoce al usuario. |
| La bitácora de una atención copiaba el diagnóstico | El detalle incluía texto clínico libre. | El detalle solo indica la mascota afectada. |
| Segunda mascota sin microchip fallaba al guardar | `microchip` era único y se guardaba como cadena vacía. | Se guarda como `NULL` cuando no se informa. |
| RUT sin dígito verificador | El formulario solo comparaba el formato. | Cálculo del verificador módulo 11 y normalización. |
| El ejemplo de RUT del formulario era inválido | Copiado de la documentación sin verificar. | Se cambió por `9.876.543-0`, verificado contra el algoritmo. |
| La clave secreta tenía un valor de respaldo en el código | `"clave-de-desarrollo-no-publicar"` en `settings.py`. | `DJANGO_SECRET_KEY` es obligatoria; la aplicación no arranca sin ella. |
| `/admin/` estaba publicado sin condiciones | Ruta siempre incluida en `urls.py`. | Solo se incluye con `DJANGO_ENABLE_ADMIN=True`. |
| La aplicación podía modificar y borrar la bitácora | `GRANT` genérico sobre todas las tablas. | `bitacora` queda con `SELECT, INSERT, REFERENCES` y se revocan `UPDATE`, `DELETE` y `TRUNCATE`. |
| Los datos de prueba tienen RUT con verificador inválido | Se generaron RUT secuenciales sin calcular el dígito. | **No corregido:** se documenta en `SEGURIDAD.md`; se requiere una migración de datos. |
