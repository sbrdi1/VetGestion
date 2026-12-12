# Fase 4 — Diseñar el plan de pruebas

> Documento histórico del diseño del plan. Su ejecución y correcciones fueron autorizadas posteriormente para ES4 y están registradas en [`10_cierre_es4.md`](10_cierre_es4.md) y [`11_trazabilidad_es4.md`](11_trazabilidad_es4.md). Las restricciones de solo lectura que siguen describen exclusivamente aquella fase anterior.

**Proyecto:** VetGestión — Sistema de gestión de la Clínica Veterinaria 5 de Abril
**Asignatura:** Taller de Diseño y Desarrollo de Soluciones — TIHI42
**Fase:** 4 de la Ruta de Aprendizaje — Diseñar el plan de pruebas
**Autor:** Sebastián Bardi — Analista Programador
**Docente:** Patricio Araya
**Fecha:** 30/10/2026
**Estado:** Diseño documentado. Ejecución pendiente. No se modificó código, SQL, pruebas ni configuración.

---

## 1. Resumen ejecutivo

Este documento define el plan de pruebas de VetGestión a partir de las diez
historias de usuario de la Sumativa 1. El plan relaciona cada criterio de
aceptación con la funcionalidad que lo resuelve, con la evidencia existente y
con la prueba que debe ejecutarse en una fase posterior.

La revisión es documental y de solo lectura. **No se ejecutó la suite de
pruebas en esta fase**, por lo que no se afirma que las pruebas actuales estén
aprobadas. La última evidencia guardada corresponde a 46 pruebas; el conteo
estático actual es de 102 métodos de prueba. Esa diferencia se explica en la
sección 5.3 y no es el tema central de este plan.

La cobertura de los 30 criterios, según la evidencia existente, queda así:

| Estado | Criterios |
| --- | ---: |
| Cubierto por una prueba existente | 8 |
| Parcial | 13 |
| No cubierto | 6 |
| Brecha funcional | 2 |
| No verificable en esta fase | 1 |
| **Total** | **30** |

> “Cubierto” significa que existe una prueba que aborda directamente el
> criterio; no significa que la prueba haya sido ejecutada en esta fase.

Los hallazgos principales son:

- **HU05:** una cita futura no aparece inmediatamente en la agenda después de
  crearse, porque la vista redirige a la agenda de la fecha actual.
- **HU06:** la cancelación no solicita confirmación en la interfaz.
- **RF02:** no existe una funcionalidad para crear usuarios; solo se pueden
  cambiar rol y estado de usuarios existentes.
- **HT-RUT-01:** la función de dígito verificador del sistema no aplica el
  algoritmo estándar módulo 11. El RUT canónico `12.345.678-5` es válido, pero
  la función actual devuelve `K`. El defecto se registra, no se corrige en esta
  fase.

No se modifican `docs/04_pruebas.md`, `SEGURIDAD.md`, las pruebas, el código, el
SQL, el DOCX, la configuración ni la base local. Las inconsistencias detectadas
se registran como deuda documental o técnica.

---

## 2. Correspondencia con la pauta

| Indicador exigido | Cómo se responde | Secciones |
| --- | --- | --- |
| Criterios de aceptación de cada historia con las funcionalidades que les dan solución | Inventario de las diez historias, tabla de funcionalidades por historia y matriz de 30 criterios con ruta, componente y prueba. | 5.1, 5.2, 6 |
| Estrategia de pruebas funcionales | Criterios por rol, flujos de historia, datos y evidencia funcional. | 8.1 |
| Estrategia de pruebas no funcionales | Seguridad, rendimiento, usabilidad, compatibilidad, continuidad y mantenibilidad. | 8.2 |
| Estrategia de pruebas integrales | Flujos que cruzan propietario, mascota, cita, atención, vacuna, historial y reporte. | 8.3 |
| Estrategia de pruebas de arquitectura | Revisión de capas, dependencias, permisos centralizados, SQL y transacciones. | 8.4 |
| Estrategia de pruebas de sistema | Rutas, roles, navegador, respuestas HTTP y recorridos completos. | 8.5 |
| Nueve tipos de prueba | Unidad, integración, funcionales, sistema, seguridad, base de datos, rendimiento, usabilidad y aceptación. | 8.6 |

---

## 3. Objetivo, alcance y exclusiones

### 3.1 Objetivo

Dejar un plan reproducible para que otra persona pueda ejecutar las pruebas de
VetGestión sin improvisar, con criterios observables, datos definidos, entorno
conocido, evidencia exigible y criterios de término.

### 3.2 Alcance

- Documentar los 30 criterios de aceptación de `HU01` a `HU10`.
- Relacionar cada criterio con la funcionalidad que lo implementa.
- Inventariar las pruebas existentes y su relación con los criterios.
- Definir la estrategia funcional, no funcional, integral, de arquitectura y de
  sistema.
- Definir los nueve tipos de prueba, su entorno, datos, inicio, término y
  evidencia.
- Registrar brechas, riesgos y deuda documental sin corregirlos.
- Dejar una sección de retroalimentación docente completamente en blanco.

### 3.3 Exclusiones

Esta fase **no** incluye:

- ejecutar `python manage.py test` ni ningún otro comando de prueba;
- crear, modificar o eliminar pruebas;
- corregir `HU05`, `HU06`, `RF02`, el validador de RUT o cualquier otro código;
- modificar `models.py`, `views.py`, `forms.py`, `servicios.py`, `permisos.py`,
  `urls.py`, `settings.py` ni plantillas;
- modificar `bd/*.sql`, migraciones, `.env` o la base de datos local;
- modificar `docs/04_pruebas.md`, `SEGURIDAD.md` o
  `pruebas/resultados_pruebas.txt`;
- modificar los informes DOCX;
- afirmar resultados de ejecución que no existan.

---

## 4. Método, fuentes y convenciones

### 4.1 Fuentes revisadas

- `informes/Informe_Sumativa_1_VetGestion_v2.docx`, sección 3: historias,
  criterios, prioridades y puntos; secciones 2.4 y 2.5: RF y RNF.
- `app/vetgestion/urls.py`, `views.py`, `forms.py`, `servicios.py`,
  `permisos.py`, `models.py` y plantillas.
- `app/vetgestion/tests/test_servicios.py`, `test_vistas.py`,
  `test_seguridad.py` y `utilidades.py`.
- `docs/04_pruebas.md`, `SEGURIDAD.md`, `pruebas/resultados_pruebas.txt` y
  `capturas/app/`.
- Configuración de pruebas de `app/vetgestion_project/settings.py`, sin
  modificarla.

### 4.2 Identificadores

- Criterio de aceptación: `HUxx-CAy`.
- Caso planificado: `TC-HUxx-yy`.
- Requisito no funcional: `TC-NFRxx-yy`.
- Arquitectura: `TC-ARQ-xx`.
- Integral: `TC-INT-xx`.
- Sistema: `TC-SYS-xx`.
- Funcionalidad huérfana: `TC-ORG-xx`.
- Evidencia: `EV-xx`.

### 4.3 Estados de cobertura

| Estado | Significado |
| --- | --- |
| Cubierto | Existe una prueba que verifica directamente el criterio. |
| Parcial | Existe evidencia de una parte del criterio, pero faltan condiciones. |
| No cubierto | No existe prueba ni evidencia del criterio. |
| Brecha funcional | El comportamiento observado contradice el criterio. |
| No verificable | Requiere una medición, entorno o acuerdo que aún no existe. |

No se usarán porcentajes de cobertura. Se informarán conteos de criterios y sus
estados.

### 4.4 Verificación del RUT de ejemplo

Se solicitó usar `12.345.678-5` y verificarlo con la función del sistema. La
verificación se ejecutó con `vetgestion.forms.digito_verificador_esperado`:

```text
12.345.678 -> K
```

La función actual devuelve `K`, no `5`. Una verificación independiente del
algoritmo estándar módulo 11, con pesos 2 a 7, devuelve `5` para `12.345.678`.
Por lo tanto:

- `12.345.678-5` es el RUT canónico válido que se usará como referencia.
- `9.876.543-0` **no se usará** como ejemplo válido: su dígito verificador
  estándar es `3`, no `0`.
- **HT-RUT-01:** la función del sistema no implementa el algoritmo estándar y
  rechazará `12.345.678-5`. No se corrige en esta fase.
- Mientras HT-RUT-01 no se corrija, el alta de un propietario con un RUT
  estándar desde el formulario queda bloqueada. Esta es una precondición
  pendiente para ejecutar HU02 y HU03.

---

## 5. Inventario de historias, funcionalidades y pruebas

### 5.1 Historias de usuario

| ID | Historia | Rol | Prioridad | Puntos | Criterios |
| --- | --- | --- | --- | ---: | ---: |
| HU01 | Inicio de sesión | Usuario autorizado | Alta | 3 | 3 |
| HU02 | Gestión de propietarios | Recepcionista | Alta | 5 | 3 |
| HU03 | Gestión de mascotas | Recepcionista | Alta | 5 | 3 |
| HU04 | Búsqueda de mascotas | Usuario de la clínica | Alta | 3 | 3 |
| HU05 | Agendamiento de citas | Recepcionista | Alta | 8 | 3 |
| HU06 | Modificación y cancelación | Recepcionista | Alta | 5 | 3 |
| HU07 | Historial clínico | Veterinario | Alta | 8 | 3 |
| HU08 | Control de vacunas | Veterinario | Media | 5 | 3 |
| HU09 | Reportes básicos | Administradora | Baja | 5 | 3 |
| HU10 | Interfaz responsiva y consistente | Usuario del sistema | Alta | 5 | 3 |

### 5.2 Funcionalidades que resuelven las historias

| HU | Rutas y componentes principales | Funcionalidad que la resuelve |
| --- | --- | --- |
| HU01 | `/entrar/`, `/salir/`, `/`; `LoginView`, `LogoutView`, `permisos.py`, `base.html` | Autenticación, sesión, cierre de sesión y panel inicial. |
| HU02 | `/propietarios/`, `/propietarios/nuevo/`, `/propietarios/<pk>/editar/`; `propietarios`, `propietario_editar`, `PropietarioForm` | Registro, consulta, búsqueda y actualización de propietarios. |
| HU03 | `/mascotas/`, `/mascotas/nueva/`, `/mascotas/<pk>/editar/`; `mascotas`, `mascota_editar`, `MascotaForm` | Registro, consulta, edición y relación de mascotas con propietarios. |
| HU04 | `/mascotas/?q=`, `servicios.buscar_mascotas`, `sp_buscar_mascotas`, `mascotas.html` | Búsqueda por nombre de mascota, propietario, raza o microchip; enlace a ficha. |
| HU05 | `/agenda/`, `/agenda/nueva/`, `/agenda/profesional/<id>/nueva/`; `agenda`, `cita_crear`, `CitaForm`, `sp_registrar_cita`, `sp_disponibilidad_profesional` | Agendamiento con validación de disponibilidad y registro en agenda. |
| HU06 | `/citas/<pk>/editar/`, `/citas/<pk>/estado/`; `cita_editar`, `cita_estado`, `CitaForm`, `agenda.html` | Reagendamiento, cambio de estado, cancelación y actualización de la agenda. |
| HU07 | `/ficha/<pk>/`, `/ficha/<mascota_id>/atencion/`; `ficha`, `atencion_crear`, `AtencionForm`, `sp_historial_mascota` | Consulta del historial y registro de atenciones vinculadas a mascota y profesional. |
| HU08 | `/ficha/<mascota_id>/vacuna/`; `vacuna_crear`, `VacunaForm`, `sp_vacunas_por_vencer`, `ficha.html`, `panel.html` | Registro de vacunas, próxima dosis, visualización y alertas de vencimiento. |
| HU09 | `/reportes/`; `reportes`, `resumen_clinica`, `sp_resumen_clinica`, `reportes.html` | Reporte por período, totales y filtros administrativos. |
| HU10 | `base.html`, `_formulario.html`, `static/css`, Bootstrap 5 y todas las plantillas | Navegación, formularios, mensajes, adaptación a dispositivos y consistencia visual. |

### 5.3 Suite de pruebas actual

La suite contiene tres archivos descubribles por Django:

| Archivo | Clases | Métodos `test_` |
| --- | ---: | ---: |
| `test_servicios.py` | 5 | 20 |
| `test_vistas.py` | 5 | 27 |
| `test_seguridad.py` | 11 | 55 |
| **Total** | **21** | **102** |

`utilidades.py` es un helper de esquema y base de datos, no un archivo de
pruebas. No se encontraron decoradores `@skip` ni `expectedFailure` en los tres
archivos.

La diferencia 102/46 es breve:

- **102 métodos** es el conteo estático actual.
- **46 pruebas** es la última evidencia guardada, del 25/09/2026.
- **No se afirma** que las 102 estén aprobadas: no se ejecutó la suite en esta
  fase.

La evidencia de 46 corresponde a la suite anterior y no fue regenerada después
de incorporar `test_seguridad.py` y una prueba adicional en `test_vistas.py`.

### 5.4 Calidad de la evidencia existente

La suite y los documentos actuales tienen límites que deben considerarse al
diseñar la ejecución:

- `docs/04_pruebas.md:157` afirma “16 rutas × 3 usuarios = 48 respuestas HTTP
  200”; la matriz de permisos implica respuestas 403 y la cifra no es
  reproducible tal como está descrita.
- `docs/04_pruebas.md:160` documenta una vista a 390 px; HU10 exige 360 px.
- No hay un registro de consola y red del navegador guardado junto a las
  capturas; solo existen las imágenes.
- Varias pruebas verifican presencia de encabezados, no el dato de negocio
  completo.
- La prueba de período de reportes es débil: no demuestra que el filtro cambie
  los totales esperados.
- Los datos de demostración usan RUT no válidos; además, la función de
  validación tiene HT-RUT-01.

Estas observaciones no invalidan el trabajo previo; delimitan qué puede
afirmarse y qué debe volver a medirse.

---

## 6. Matriz de trazabilidad de los 30 criterios

La matriz usa los criterios de la Sumativa 1. Las pruebas existentes se indican
con el nombre del método; “—” significa que no hay prueba directa. Los casos
planificados se ejecutarán en una fase posterior.

### 6.1 HU01 a HU05

| ID | Criterio de aceptación | Funcionalidad | Evidencia actual | Estado | Brecha | Caso planificado |
| --- | --- | --- | --- | --- | --- | --- |
| HU01-CA1 | El sistema rechaza credenciales incorrectas. | `LoginView`, `login.html` | `PruebaAcceso.test_credenciales_invalidas_no_inician_sesion` | Cubierto | Ninguna para el criterio. | `TC-HU01-01` funcional/seguridad |
| HU01-CA2 | El usuario válido accede a la pantalla principal. | `LoginView`, `panel` | `PruebaAcceso.test_sesion_iniciada_llega_al_panel` | Cubierto | Ninguna para el criterio. | `TC-HU01-02` funcional |
| HU01-CA3 | Al cerrar sesión, las pantallas privadas dejan de estar disponibles. | `LogoutView`, `login_required` | — | No cubierto | Falta probar el cierre y el acceso posterior. | `TC-HU01-03` funcional/seguridad |
| HU02-CA1 | Nombre y teléfono son obligatorios. | `PropietarioForm`, modelo `Propietario` | — | No cubierto | No hay prueba negativa de campos vacíos. | `TC-HU02-01` unidad/funcional |
| HU02-CA2 | El sistema valida el formato del correo y teléfono. | `PropietarioForm.clean_telefono`, `EmailField` | `PruebaValidacionesDelServidor.test_el_telefono_se_valida` | Parcial | Teléfono cubierto; correo inválido no verificado. | `TC-HU02-02` unidad/funcional |
| HU02-CA3 | La información guardada puede consultarse y actualizarse. | `propietarios`, `propietario_editar` | `PruebaConsultas.test_filtra_propietarios_por_texto`; alta en `PruebaRegistroDeDatos` | Parcial | Consulta cubierta; actualización sin prueba. | `TC-HU02-03` funcional/integración |
| HU03-CA1 | Cada mascota queda asociada a un propietario existente. | `MascotaForm`, FK `propietario` | `PruebaRegistroDeDatos.test_registra_una_mascota` | Parcial | Alta positiva; no se verifica propietario inexistente. | `TC-HU03-01` integración/funcional |
| HU03-CA2 | Nombre, especie y propietario son obligatorios. | `MascotaForm`, modelo `Mascota` | — | No cubierto | No hay prueba de campos obligatorios. | `TC-HU03-02` unidad/funcional |
| HU03-CA3 | La ficha puede editarse sin perder su historial. | `mascota_editar`, `ficha` | — | No cubierto | No hay prueba de edición ni de conservación del historial. | `TC-HU03-03` funcional/integración |
| HU04-CA1 | La búsqueda acepta nombre de mascota, propietario o identificador. | `buscar_mascotas`, `sp_buscar_mascotas` | `PruebaHistorialYReportes.test_busqueda_de_mascotas_encuentra_por_propietario`; `PruebaConsultas.test_busca_mascotas_por_nombre_de_propietario` | Parcial | Solo se prueba propietario; faltan nombre de mascota y microchip. | `TC-HU04-01` integración/funcional |
| HU04-CA2 | Los resultados se muestran en un máximo de tres segundos. | `buscar_mascotas`, `sp_buscar_mascotas`, `mascotas.html` | — | No verificable | No existe medición de latencia ni carga definida. | `TC-HU04-02` rendimiento |
| HU04-CA3 | Desde el resultado se puede abrir la ficha correspondiente. | `mascotas.html`, `ficha` | `PruebaOcultamientoClinico.test_el_administrador_conserva_el_enlace_a_la_ficha` | Parcial | Enlace existe en la lista; no se prueba desde el resultado de búsqueda. | `TC-HU04-03` funcional/sistema |
| HU05-CA1 | La cita incluye mascota, profesional, fecha, hora y motivo. | `CitaForm`, `cita_crear`, `sp_registrar_cita` | `PruebaAgenda.test_agenda_una_cita_disponible`; `PruebaRegistrarCita` | Cubierto | No hay prueba negativa de campos obligatorios. | `TC-HU05-01` funcional/integración |
| HU05-CA2 | No se permiten dos citas para el mismo profesional y horario. | `sp_registrar_cita`, `CitaForm.clean` | `PruebaRegistrarCita.test_rechaza_una_cita_con_horario_solapado`; `PruebaAgenda.test_muestra_el_error_de_horario_ocupado` | Cubierto | Ninguna para el criterio. | `TC-HU05-02` integración/funcional |
| HU05-CA3 | La cita aparece inmediatamente en el calendario. | `cita_crear`, redirección a `agenda` | `PruebaAgenda.test_agenda_una_cita_disponible` solo verifica redirección | Brecha funcional | La redirección abre la agenda de hoy, no la fecha de la cita futura. | `TC-HU05-03` funcional/sistema |

### 6.2 HU06 a HU10

| ID | Criterio de aceptación | Funcionalidad | Evidencia actual | Estado | Brecha | Caso planificado |
| --- | --- | --- | --- | --- | --- | --- |
| HU06-CA1 | Una cita puede reagendarse a un horario disponible. | `cita_editar`, `CitaForm.clean` | `PruebaSolapamientoAlEditar` (tres casos) | Parcial | Se prueba solapamiento, no un reagendamiento completo desde la interfaz. | `TC-HU06-01` funcional/integración |
| HU06-CA2 | La cancelación requiere confirmación. | `cita_estado`, `agenda.html` | — | Brecha funcional | No hay confirmación visible antes de cambiar a “Cancelada”. | `TC-HU06-02` funcional/sistema/aceptación |
| HU06-CA3 | El calendario refleja el nuevo estado de la cita. | `cita_estado`, `agenda.html` | `PruebaAgenda.test_cambia_el_estado_de_una_cita` | Parcial | Verifica base de datos; no verifica la agenda renderizada. | `TC-HU06-03` funcional/sistema |
| HU07-CA1 | El historial se ordena desde la atención más reciente. | `sp_historial_mascota`, `historial_mascota` | `PruebaHistorialYReportes.test_historial_consolida_atenciones_y_vacunas` | Cubierto | Ninguna para el criterio. | `TC-HU07-01` integración |
| HU07-CA2 | Diagnóstico y fecha son obligatorios al registrar una atención. | `AtencionForm`, modelo `Atencion` | `PruebaRegistroDeDatos.test_registra_una_atencion_clinica_como_veterinario` | Parcial | Alta positiva; no hay prueba negativa de diagnóstico o fecha vacíos. | `TC-HU07-02` unidad/funcional |
| HU07-CA3 | Una atención guardada queda vinculada a la mascota y al profesional. | `atencion_crear`, `permisos.py` | `PruebaVinculacionDeMascotaPorUrl.test_la_atencion_se_guarda_en_la_mascota_de_la_url`; `test_el_veterinario_no_puede_registrar_a_nombre_de_otro_profesional` | Cubierto | Ninguna para el criterio. | `TC-HU07-03` integración/seguridad |
| HU08-CA1 | La vacuna registra nombre, fecha de aplicación y próxima dosis. | `VacunaForm`, `vacuna_crear` | `PruebaRegistroDeDatos.test_registra_una_vacuna_con_proxima_dosis` | Cubierto | Ninguna para el criterio. | `TC-HU08-01` funcional/integración |
| HU08-CA2 | La información se muestra dentro de la ficha clínica. | `ficha.html`, `ficha` | `PruebaConsultas.test_la_ficha_muestra_el_historial_consolidado` | Parcial | Verifica encabezado y la palabra “Vacuna”, no el dato concreto. | `TC-HU08-02` funcional |
| HU08-CA3 | El sistema identifica las vacunas próximas a vencer. | `sp_vacunas_por_vencer`, `vacunas_por_vencer` | `PruebaHistorialYReportes.test_vacunas_por_vencer_respeta_el_plazo_indicado` | Parcial | No prueba límites 0, 30 y 31 días ni una vacuna conocida. | `TC-HU08-03` integración/funcional |
| HU09-CA1 | El reporte permite filtrar por periodo. | `reportes`, `sp_resumen_clinica` | `PruebaConsultas.test_el_reporte_filtra_por_periodo`; `PruebaHistorialYReportes.test_resumen_clinica_filtra_por_periodo` | Parcial | Las pruebas no demuestran un cambio de totales con datos controlados. | `TC-HU09-01` integración/funcional |
| HU09-CA2 | Se muestran totales de mascotas y atenciones. | `reportes.html`, `resumen_clinica` | `PruebaHistorialYReportes.test_resumen_clinica_cuadra_con_las_tablas` | Parcial | Verifica mascotas y citas; no atenciones. | `TC-HU09-02` integración/funcional |
| HU09-CA3 | Los resultados no exponen información a usuarios sin permiso. | `permisos.py`, `reportes` | `PruebaPermisos.test_recepcion_no_accede_a_los_reportes`; `PruebaAutorizacionPorRol` | Cubierto | Ninguna para el criterio. | `TC-HU09-03` seguridad |
| HU10-CA1 | Las funciones principales se visualizan correctamente desde 360 px de ancho. | `base.html`, CSS, plantillas | Captura `16_panel_movil.png` a 390 px | No cubierto | No hay evidencia a 360 px ni checklist de desbordamiento. | `TC-HU10-01` usabilidad |
| HU10-CA2 | Los formularios indican claramente los campos obligatorios y errores. | `_formulario.html`, formularios | Pruebas de validación aisladas; plantilla con clases | Parcial | No se verifica etiqueta, marca de obligatorio y error visible en todos los formularios. | `TC-HU10-02` usabilidad/funcional |
| HU10-CA3 | Menús, botones y colores mantienen un patrón visual consistente. | `base.html`, CSS, plantillas | — | No cubierto | No hay checklist visual ni comparación entre pantallas. | `TC-HU10-03` usabilidad |

### 6.3 Resumen de cobertura de criterios

| Estado | Cantidad | Criterios |
| --- | ---: | --- |
| Cubierto | 8 | HU01-CA1, HU01-CA2, HU05-CA1, HU05-CA2, HU07-CA1, HU07-CA3, HU08-CA1, HU09-CA3 |
| Parcial | 13 | HU02-CA2, HU02-CA3, HU03-CA1, HU04-CA1, HU04-CA3, HU06-CA1, HU06-CA3, HU07-CA2, HU08-CA2, HU08-CA3, HU09-CA1, HU09-CA2, HU10-CA2 |
| No cubierto | 6 | HU01-CA3, HU02-CA1, HU03-CA2, HU03-CA3, HU10-CA1, HU10-CA3 |
| Brecha funcional | 2 | HU05-CA3, HU06-CA2 |
| No verificable | 1 | HU04-CA2 |
| **Total** | **30** | |

> Este resumen describe la evidencia existente, no el resultado de una
> ejecución. La aprobación o rechazo de cada caso solo se conocerá al ejecutar
> la suite y los recorridos manuales.

---

## 7. Criterios ambiguos y operacionalización

| Criterio | Ambigüedad | Definición propuesta para ejecutar |
| --- | --- | --- |
| HU01-CA3 | “Dejan de estar disponibles” no define el mecanismo. | Después de cerrar sesión, una URL privada debe redirigir al ingreso y el contenido no debe mostrarse. |
| HU02-CA1 | No se indica el mensaje esperado. | Nombre o teléfono vacío deben impedir el guardado y mostrar un error asociado al campo. |
| HU02-CA2 | “Formato del correo” no tiene casos. | Probar correo válido, sin `@`, sin dominio y teléfono válido, corto y con letras. |
| HU03-CA1 | “Propietario existente” no tiene caso negativo. | Un identificador de propietario inexistente debe ser rechazado sin crear la mascota. |
| HU03-CA3 | “Sin perder su historial” no es medible. | Registrar atención y vacuna, editar datos de la mascota y verificar que los registros e identificadores se conservan. |
| HU04-CA1 | “Distintos criterios” no fija umbral. | Probar nombre de mascota, apellido del propietario y microchip; definir que el mínimo actual es 2 caracteres y registrar la discrepancia con la documentación. |
| HU04-CA2 | “Carga normal” no está definida. | Medir con dataset fijo, tres usuarios concurrentes y 20 repeticiones; reportar mediana y percentil 95. Confirmar el criterio con el cliente. |
| HU05-CA3 | “Inmediatamente” no fija la fecha mostrada. | Después del alta, la agenda de la fecha de la cita debe incluirla en la misma sesión; si la fecha es futura, la redirección debe conservarla. |
| HU06-CA1 | “Reagendar” no define el flujo. | Editar fecha y hora a un bloque libre, guardar y verificar que la cita anterior ya no ocupa el horario anterior. |
| HU06-CA2 | “Requiere confirmación” no define el mecanismo. | Debe existir una confirmación explícita antes de ejecutar el cambio a “Cancelada”; si no se confirma, el estado no cambia. |
| HU07-CA2 | “Obligatorios” no define el mínimo. | Diagnóstico vacío o fecha inválida deben impedir el guardado y mostrar el error en el campo. |
| HU08-CA3 | “Próximas a vencer” no fija el límite. | Probar vacunas a 0, 30 y 31 días; solo las dos primeras deben aparecer para un plazo de 30 días. |
| HU09-CA1 | No se define si los extremos son inclusivos. | El período incluye fecha inicial y final; un registro fuera del rango no debe sumar. |
| HU10-CA1 | “Correctamente” es subjetivo. | A 360 × 800 px no debe existir desplazamiento horizontal; navegación, botones y tablas deben seguir siendo utilizables. |
| HU10-CA3 | “Patrón consistente” es subjetivo. | Checklist de encabezado, menú, botones, colores, mensajes y posición de errores en las pantallas principales. |

---

## 8. Estrategia de pruebas

### 8.1 Pruebas funcionales

**Objetivo:** verificar los 30 criterios de aceptación por rol y por historia.

**Técnica:** casos derivados de `HU01–HU10`; un caso por criterio, más casos
negativos y de límite. Se usarán `django.test.Client`, `reverse`,
`assertContains`, `assertRedirects` y recorridos manuales para lo que dependa de
la interfaz.

**Datos:** base `test_vetgestion` para automatización; base local desechable
para recorridos manuales. Los datos deben incluir los tres roles, propietarios,
mascotas, citas, atenciones y vacunas. No se usarán datos de producción.

**Criterio de inicio:** plan aprobado, entorno disponible y datos de prueba
cargados.

**Criterio de término:** cada criterio tiene resultado observado, evidencia y
defecto asociado si corresponde.

### 8.2 Pruebas no funcionales

**Objetivo:** verificar RNF01–RNF08 y los atributos de calidad que no se
desprenden de un flujo funcional.

| RNF | Atributo | Estrategia | Verificable en entorno local |
| --- | --- | --- | --- |
| RNF01 | Usabilidad | Checklist visual y recorrido por rol. | Sí, manual. |
| RNF02 | Compatibilidad responsiva | 360, 390, tablet y escritorio; sin desbordamiento horizontal. | Sí, manual. |
| RNF03 | Seguridad por rol | Matriz de permisos, 403/302, CSRF, ocultamiento clínico y bitácora. | Sí, automatizada. |
| RNF04 | Rendimiento | Medición de login, panel, búsqueda, agenda y reportes con dataset fijo. | Sí, con reservas por ser entorno local. |
| RNF05 | Calidad de datos | Validaciones de campos, formatos y duplicados. | Sí, automatizada. |
| RNF06 | HTTPS | Revisión de configuración de despliegue y `check --deploy`. | No en local; depende del entorno de producción. |
| RNF07 | Respaldos diarios | Verificación de la política y del proveedor de infraestructura. | No en local; depende de operación. |
| RNF08 | Mantenibilidad | Revisión de arquitectura y dependencias. | Sí, revisión estática. |

### 8.3 Pruebas integrales

**Objetivo:** comprobar que los módulos colaboran y que los datos atraviesan
correctamente las capas.

Flujos mínimos:

1. Login → panel → logout → bloqueo de pantalla privada.
2. Propietario → mascota → búsqueda → ficha.
3. Agenda → cita → reagendamiento → cancelación → estado visible.
4. Ficha → atención → vacuna → historial consolidado.
5. Reporte por período → totales → restricción por rol.
6. Intento denegado → 403 → registro en bitácora sin datos clínicos.
7. Alta/edición de cita → disparador de auditoría → bitácora.

**Técnica:** `TestCase` con base real de pruebas, transacciones revertidas y
verificación en base de datos después de cada flujo.

### 8.4 Pruebas de arquitectura

**Objetivo:** verificar que la solución mantiene la separación de
responsabilidades descrita en la documentación.

Checklist:

- `urls.py` solo enruta; no contiene reglas de negocio.
- `views.py` coordina peticiones, permisos, formularios y servicios.
- `forms.py` concentra validaciones de entrada.
- `servicios.py` concentra el acceso a procedimientos y consultas complejas.
- `models.py` representa el esquema; no contiene lógica de presentación.
- `permisos.py` es la única fuente de la matriz de roles.
- Las plantillas presentan datos; no ejecutan reglas de negocio.
- Las escrituras sensibles usan transacciones.
- Las credenciales no están escritas en el código.
- El SQL está en `bd/*.sql` y en la capa de servicios, no disperso en vistas.

**Técnica:** revisión estática, búsqueda de dependencias, `manage.py check` y
revisión de imports. No se propone refactorización en esta fase.

**Observación:** `servicios.registrar_cita` captura `Exception` y la convierte
en `ErrorNegocio`; `SEGURIDAD.md` ya lo registra como riesgo fuera de alcance.
Se mantiene como deuda técnica, no se corrige aquí.

### 8.5 Pruebas de sistema

**Objetivo:** verificar el sistema completo en un entorno ejecutable.

- Cubrir todas las rutas declaradas en `app/vetgestion/urls.py`, con resultados
  esperados por rol: 200, 302, 403 o 404; ningún 500 inesperado.
- Recorrer las pantallas principales con los tres usuarios.
- Verificar que los formularios guarden, rechacen y muestren errores.
- Revisar consola del navegador y peticiones fallidas.
- Validar 360, 390, tablet y escritorio.
- Comparar las 16 capturas existentes con el estado actual, sin asumir que
  siguen vigentes.

**Técnica:** `Client`/`LiveServerTestCase` para smoke automatizado y navegador
real para validación visual. No se instalarán Selenium, Playwright, Cypress ni
herramientas equivalentes.

### 8.6 Los nueve tipos de prueba y su relación con la pauta

| # | Tipo | Pauta que alimenta | Objetivo | Técnica y datos | Inicio → término | Evidencia |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Unidad | Funcionales y arquitectura | Validar funciones puras y reglas aisladas. | `SimpleTestCase`, `unittest.mock`, librería estándar; sin base. | Código estable → todas pasan sin PostgreSQL. | Salida y nombres de casos. |
| 2 | Integración | Integrales y sistema | Verificar Django, ORM, procedimientos y disparadores. | `TestCase`; `test_vetgestion` desde `template_vetgestion`. | Plantilla disponible → transacciones y resultados correctos. | Salida de pruebas y SQL de apoyo. |
| 3 | Funcionales | Funcionales | Verificar los 30 criterios por rol e historia. | `Client`, `reverse`, asserts; datos de demostración. | Casos preparados → cada criterio con resultado. | Matriz actualizada y salida. |
| 4 | Sistema | Sistema e integrales | Verificar rutas, navegación y flujos completos. | `Client`/`LiveServerTestCase` y navegador real; roles y base desechable. | Entorno levantado → rutas y flujos sin 500. | Capturas, rutas y registro de consola/red. |
| 5 | Seguridad | No funcionales | Verificar autenticación, autorización, CSRF y privacidad. | `Client`, `override_settings`, SQL de privilegios. | Matriz congelada → controles pasan. | `test_seguridad.py` y `SEGURIDAD.md`. |
| 6 | Base de datos | Integrales y arquitectura | Verificar tablas, vistas, índices, funciones, disparadores y restricciones. | `TestCase` y SQL directo; PostgreSQL 17 de pruebas. | Esquema cargado → coincidencia con el diseño. | Resultados SQL y salida. |
| 7 | Rendimiento | No funcionales | Medir tiempos y consultas de operaciones habituales. | `time.perf_counter`, conteo de consultas; dataset fijo. | Entorno estable → mediana/p95 y consultas registradas. | Tabla de tiempos y condiciones. |
| 8 | Usabilidad | No funcionales y sistema | Verificar 360 px, formularios, foco y consistencia. | Navegador real, DevTools y checklist manual. | Build estable → checklist completo. | Capturas y checklist. |
| 9 | Aceptación del usuario | Funcionales y no funcionales | Validar las historias con el cliente. | Guion por rol, base local desechable, observación directa. | Cliente y guion disponibles → aceptación u observaciones. | Checklist firmado y retroalimentación. |

> No se reportará un porcentaje de cobertura de líneas. No hay herramienta de
> cobertura instalada y el plan trabaja por criterio, no por porcentaje.

---

## 9. Datos, entorno y evidencia

### 9.1 Entorno

| Elemento | Definición |
| --- | --- |
| Aplicación | Django 5.2.17, Python 3.12. |
| Base de pruebas | `test_vetgestion`, creada desde `template_vetgestion`. |
| Base local | PostgreSQL 17 en `127.0.0.1:5433`. |
| Aplicación local | `127.0.0.1:8001`. |
| Roles | `admin`, `recepcion`, `veterinario`. |
| Datos base | 3 usuarios, 6 propietarios, 10 mascotas, 18 citas, 8 atenciones y 10 vacunas. |
| Aislamiento | Cada `TestCase` revierte su transacción. |
| Producción | No se usa para pruebas ni para UAT. |

### 9.2 Datos de prueba

- La plantilla `template_vetgestion` debe contener esquema, rutinas, permisos y
  migraciones; si está desactualizada, se regenera antes de ejecutar.
- Para HU02 se debe crear un propietario con RUT válido. El valor canónico de
  referencia es `12.345.678-5`.
- No se usa `9.876.543-0` como ejemplo válido: su dígito verificador estándar es
  `3`.
- Los seis RUT de `bd/02_datos_prueba.sql` no son válidos según el algoritmo
  estándar. No se modifican en esta fase.
- Mientras HT-RUT-01 no se corrija, el formulario actual rechazará
  `12.345.678-5`; el alta de propietarios con RUT estándar queda bloqueada.
- Para rendimiento se usará un conjunto fijo y repetible, con calentamiento
  previo y varias repeticiones; nunca datos reales.
- Para UAT se usará una base local desechable o una copia de demostración.

### 9.3 Evidencia

| Evidencia | Ubicación o formato |
| --- | --- |
| Salida de la suite | `pruebas/resultados_pruebas.txt`, solo después de una ejecución real. |
| Resultado y fecha | Encabezado de la evidencia y `docs/04_pruebas.md`, en una fase posterior. |
| Matriz | Este documento, actualizada con resultado observado. |
| Seguridad | Salida de `test_seguridad.py` y consultas de privilegios. |
| Rendimiento | Tabla de mediana, percentil 95 y consultas. |
| Usabilidad | Capturas 360/390/tablet/escritorio y checklist. |
| Sistema | Rutas, roles, consola y red. |
| Aceptación | Guion firmado y sección de retroalimentación. |

La evidencia no debe contener contraseñas, cadenas de conexión ni datos
clínicos reales.

### 9.4 Comandos previstos

Estos comandos corresponden a la ejecución futura; **no se ejecutaron en esta
fase**:

```powershell
cd app
python manage.py test vetgestion -v 2
python manage.py check
python manage.py runserver 127.0.0.1:8001
```

La validación de despliegue se hará en el entorno correspondiente, con
`DJANGO_DEBUG=False`, `DJANGO_SSL=True` y la clave secreta configurada fuera del
repositorio.

---

## 10. Plan de ejecución

| Etapa | Actividad | Salida | Dependencia |
| ---: | --- | --- | --- |
| 0 | Aprobar este plan y congelar el estado del repositorio. | Plan aprobado y hash de referencia. | Revisión del docente/cliente. |
| 1 | Preparar entorno y regenerar la base de pruebas si corresponde. | `test_vetgestion` disponible. | Acceso local a PostgreSQL. |
| 2 | Ejecutar la suite completa y guardar la salida real. | Resultado por prueba y evidencia. | Etapa 1. |
| 3 | Ejecutar pruebas de base de datos, seguridad y arquitectura. | Checklist y hallazgos. | Etapa 2. |
| 4 | Ejecutar pruebas funcionales y de sistema por rol. | Matriz de 30 criterios con resultado. | Etapa 2. |
| 5 | Ejecutar rendimiento y usabilidad. | Tabla de tiempos y checklist visual. | Entorno estable. |
| 6 | Ejecutar aceptación con el cliente. | Guion firmado y observaciones. | Etapas 4 y 5. |
| 7 | Cerrar evidencias, defectos y deuda documental. | Informe de cierre. | Todas las anteriores. |

Esta fase se detiene en la etapa 0: el documento queda listo y la ejecución
permanece pendiente.

---

## 11. Hallazgos, brechas y deuda documental

### 11.1 Brechas funcionales pendientes

| ID | Hallazgo | Evidencia | Tratamiento en Fase 4 |
| --- | --- | --- | --- |
| H-01 | HU05: la cita futura no aparece inmediatamente en la agenda porque se redirige a la fecha actual. | `views.cita_crear`, `PruebaAgenda.test_agenda_una_cita_disponible` | Registrar como brecha funcional y validar con el cliente antes de corregir. |
| H-02 | HU06: no existe confirmación antes de cancelar una cita. | `agenda.html`, `views.cita_estado` | Registrar como brecha funcional; no modificar el sistema en esta fase. |
| H-03 | RF02: no existe creación de usuarios; solo cambio de rol y estado. | `views.usuarios`, `urls.py`, `docs/02_manual_usuario.md` | Registrar como funcionalidad huérfana/pendiente. No inventar una historia nueva. |

### 11.2 Hallazgo técnico del RUT

| ID | Hallazgo | Evidencia | Tratamiento |
| --- | --- | --- | --- |
| HT-RUT-01 | `digito_verificador_esperado` no aplica el algoritmo estándar módulo 11; devuelve `K` para `12.345.678`, cuando el valor correcto es `5`. | `app/vetgestion/forms.py`; ejecución de la función; verificación independiente. | Documentar como deuda técnica y bloquear la validación de HU02 con RUT estándar hasta que se autorice una corrección. |
| HT-RUT-02 | Los RUT de demostración son inválidos y el sistema acepta `9.876.543-0`, que tampoco es válido. | `bd/02_datos_prueba.sql`; `SEGURIDAD.md:227`; pruebas actuales. | No modificar datos ni pruebas en esta fase; registrar como deuda. |

### 11.3 Deuda documental

- La evidencia de 46 pruebas no corresponde al conteo estático actual de 102.
- La afirmación de 48 respuestas HTTP 200 no es reproducible con la matriz de
  permisos.
- La captura móvil es de 390 px, no de 360 px.
- El manual menciona funciones no implementadas: exportar a Excel, imprimir,
  período por defecto del mes en curso, composición por motivo, campo
  “esterilizada” y creación de usuarios.
- El manual indica un mínimo de tres caracteres para buscar; el código usa dos.
- `docs/07_fase_1_arquitectura.md` no contiene la afirmación de 102; no requiere
  corrección por ese motivo.

### 11.4 Funcionalidades huérfanas o fuera de historia

| Funcionalidad | Estado | Relación |
| --- | --- | --- |
| `/actividad/` y bitácora | Implementada | No tiene historia propia; se relaciona con RNF03 y seguridad. |
| `/usuarios/` y roles | Implementada parcialmente | RF02; no tiene historia propia y no permite crear usuarios. |
| Panel general | Implementado | Composición de información de HU05, HU07, HU08 y HU09. |
| Cambios de estado “Confirmada”, “Atendida” y “No asistió” | Implementados | Extensión de HU06; no todos tienen criterio propio. |
| Reportes por estado, profesional y especie | Implementados | Indicadores complementarios de HU09; no están en los criterios originales. |
| Exportación/impresión de reportes | No implementada | Afirmación del manual; deuda documental. |
| HTTPS y respaldos diarios | Dependen del despliegue | RNF06 y RNF07; no verificables solo con la app local. |

No se crean historias nuevas para cubrir estas funcionalidades. Se registran
para que el cliente o el docente decidan su prioridad.

---

## 12. Riesgos y mitigaciones

| Riesgo | Severidad | Impacto | Mitigación |
| --- | --- | --- | --- |
| HT-RUT-01 bloquea el alta con RUT estándar | Alta | HU02 no puede validarse con `12.345.678-5`. | Corregir el validador en una fase autorizada o acordar un dato de prueba válido; no ocultar la brecha. |
| HU05 no muestra la cita futura inmediatamente | Alta | Criterio de aceptación incumplido. | Registrar y validar con el cliente; corregir redirección/consulta en fase posterior. |
| HU06 sin confirmación de cancelación | Alta | Criterio de aceptación incumplido y riesgo operativo. | Registrar; definir confirmación de interfaz o doble paso antes de ejecutar UAT. |
| RF02 sin creación de usuarios | Alta | Requerimiento funcional no cubierto. | Registrar como pendiente; no inventar una solución ni una historia. |
| RUT de demostración inválidos | Alta | UAT no puede editar propietarios existentes. | Usar base desechable y datos válidos creados para la prueba; no modificar SQL en esta fase. |
| Evidencia 102/46 mal interpretada | Media | Afirmar aprobación inexistente. | Mantener la distinción y no certificar hasta ejecutar. |
| Documentación divergente | Media | Confusión en UAT y auditoría. | Registrar deuda documental; corregir solo con autorización. |
| Plantilla de pruebas desactualizada | Media | Falsos fallos o resultados no reproducibles. | Verificar/regenerar antes de la ejecución. |
| Sin medición de rendimiento | Media | No se puede afirmar RNF04. | Ejecutar prueba básica con dataset fijo y documentar condiciones. |
| Sin automatización de navegador | Media | Evidencia visual depende de ejecución manual. | Checklist, capturas y registro de consola/red; no instalar herramientas nuevas. |
| Sin porcentaje de cobertura de líneas | Baja | No se puede reportar cobertura global. | Informar 30 criterios por estado; no inventar porcentajes. |
| Cliente no disponible para UAT | Media | No se puede cerrar aceptación. | Coordinar agenda y dejar el guion listo. |

---

## 13. Archivos y control de cambios

### 13.1 Archivos de esta fase

| Acción | Archivo | Cambio |
| --- | --- | --- |
| Crear | `docs/09_fase_4_plan_pruebas.md` | Este plan completo. |
| Modificar | `README.md` | Únicamente agregar el enlace a este documento. |

### 13.2 Archivos que no se modifican

- `docs/04_pruebas.md`
- `SEGURIDAD.md`
- `pruebas/resultados_pruebas.txt`
- `app/vetgestion/tests/*`
- `app/vetgestion/models.py`, `views.py`, `forms.py`, `servicios.py`,
  `permisos.py`, `urls.py`
- `app/vetgestion_project/settings.py`, `app/vetgestion_project/urls.py`
- `bd/*.sql`, migraciones y base de datos local
- `informes/*.docx`, incluido `Informe_Sumativa_1_VetGestion_v2.docx`
- `docs/02_manual_usuario.md`
- `docs/07_fase_1_arquitectura.md`
- `capturas/app/*`
- `.env`, `.env.example` y credenciales

`docs/07_fase_1_arquitectura.md` no contiene la afirmación de 102; no se toca.
Las inconsistencias de `docs/04_pruebas.md`, `SEGURIDAD.md`,
`pruebas/resultados_pruebas.txt` y `docs/02_manual_usuario.md` quedan como deuda
documental, no se corrigen en este alcance.

---

## 14. Criterios de finalización de la Fase 4

- [x] Están inventariadas las diez historias, sus roles, prioridades y puntos.
- [x] Están identificados los 30 criterios de aceptación.
- [x] Cada criterio está relacionado con una funcionalidad y una prueba o
  brecha.
- [x] La matriz de trazabilidad contiene 30 filas con estado y caso planificado.
- [x] Están definidas las estrategias funcional, no funcional, integral, de
  arquitectura y de sistema.
- [x] Están definidos los nueve tipos de prueba y su relación con la pauta.
- [x] La diferencia 102/46 está explicada brevemente y sin afirmar aprobación.
- [x] HU05, HU06 y RF02 quedan registradas como hallazgos pendientes.
- [x] HT-RUT-01 y HT-RUT-02 quedan registrados sin ocultar el problema.
- [x] La sección de retroalimentación del docente queda completamente en blanco.
- [x] No se ejecutó la suite de pruebas.
- [x] No se modificó código, SQL, DOCX, pruebas ni configuración.
- [x] Solo se crea este documento y se agrega su enlace en `README.md`.

La Fase 4 queda cerrada como **diseño documentado**. La ejecución de pruebas
permanece pendiente y requiere una autorización posterior.

---

## 15. Anexos

### Anexo A. Checklist de ejecución futura

1. Confirmar autorización para ejecutar pruebas.
2. Verificar `test_vetgestion` y `template_vetgestion`.
3. Registrar fecha, commit y entorno.
4. Ejecutar la suite completa.
5. Guardar la salida real, sin editar los resultados.
6. Ejecutar revisiones de seguridad, base de datos y arquitectura.
7. Ejecutar recorridos funcionales y de sistema.
8. Ejecutar rendimiento y usabilidad.
9. Ejecutar UAT con el cliente.
10. Actualizar la matriz y registrar defectos.

### Anexo B. Evidencia mínima

- Comando, fecha, commit y entorno utilizado.
- Cantidad de pruebas ejecutadas, aprobadas, fallidas y omitidas.
- Salida completa de la suite.
- Resultado por criterio de aceptación.
- Capturas y checklist visual.
- Observaciones de UAT y firma.
- Defectos abiertos y deuda documental.

### Anexo C. Reglas de evidencia

- No editar manualmente la salida de pruebas.
- No declarar “OK” sin ejecución.
- No usar datos de producción.
- No incluir credenciales ni cadenas de conexión.
- No convertir una ausencia de prueba en un aprobado.

---

## 16. Retroalimentación del docente Patricio Araya
