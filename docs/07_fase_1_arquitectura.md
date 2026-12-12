# Fase 1 · Definir los patrones de arquitectura de la solución

**Proyecto:** VetGestión — Sistema de gestión de la Clínica Veterinaria 5 de Abril
**Asignatura:** Taller de Diseño y Desarrollo de Soluciones · TIHI42
**Fase:** 1 de la Ruta de Aprendizaje — Definir los patrones de arquitectura
**Autor:** Sebastián Bardi · Analista Programador
**Docente:** Patricio Araya
**Fecha:** 02/10/2026

---

## 1. Arquitectura seleccionada

VetGestión se define como una **arquitectura en capas de cinco niveles**, construida
sobre el **patrón MVT de Django** — una variante de MVC — y desplegada como
**arquitectura cliente-servidor de dos niveles**.

Las tres etiquetas no son sinónimos, sino tres dimensiones distintas:

| Dimensión | Respuesta | Sección de detalle |
| --- | --- | --- |
| Cómo se organiza el código | Arquitectura en capas | `docs/06_arquitectura.md` §1.1 |
| Qué patrón aplica el framework | MVT de Django, relacionado con MVC | `docs/06_arquitectura.md` §1.2 |
| Cómo se reparte entre equipos | Cliente-servidor de dos niveles | `docs/06_arquitectura.md` §1.3 |

### 1.1 Las cinco capas

| # | Capa | Ubicación real | Responsabilidad |
| --- | --- | --- | --- |
| 1 | **Presentación** | `app/templates/`, `app/static/` | Estructura visual, estilos, navegación y mensajes al usuario. |
| 2 | **Control / Aplicación** | `vetgestion/urls.py`, `vetgestion/views.py`, `vetgestion/forms.py` | Enrutado, sesión, control de acceso por rol, orquestación y validación de entrada. |
| 3 | **Servicios** | `vetgestion/servicios.py` | Reglas de negocio reutilizables y frontera con la base de datos. |
| 4 | **Modelo / Persistencia** | `vetgestion/models.py` y el ORM de Django | Mapeo de las 12 tablas del dominio y sus relaciones. |
| 5 | **Datos** | PostgreSQL 17 y los scripts `bd/*.sql` | Tablas, vistas, procedimientos almacenados, disparadores y permisos. |

**`settings.py` no es una capa.** Es configuración transversal e infraestructura
técnica: instala los middlewares, registra el context processor `datos_comunes`,
declara el motor de base de datos y resuelve las variables de entorno. Todas las
capas la consumen, pero no contiene lógica de negocio ni de presentación, por lo
que queda fuera de la cadena de dependencias.

**Figura 1. Arquitectura en capas de VetGestión.**

![Arquitectura en cinco capas: presentación, control/aplicación, servicios, modelo y persistencia, y datos, con la configuración como elemento transversal](../diagramas/arquitectura_capas.png)

La figura muestra las cinco capas con color propio y deja visibles dos hechos que
no se appreciated en las tablas: que **`models.py` y el ORM pertenecen a la capa 4**
(mientras que las tablas, las vistas, los procedimientos y los disparadores pertenecen
a la capa 5, que es PostgreSQL como motor independiente), y que **el servidor de
aplicación llama a los Servicios, pero también accede al modelo directamente para las
lecturas simples**, por lo que ambas rutas están dibujadas.

### 1.2 MVT y su relación con MVC

Django implementa MVT (*Model Template View*), una variante de MVC. La diferencia
de fondo es que no existe un dispatcher externo que reciba la petición y la
encamine a un controlador: el enrutado y la selección de la vista los resuelve el
propio framework.

| MVC | MVT (Django) | Correspondencia |
| --- | --- | --- |
| Model | `models.py` | Igual: representa los datos y las reglas del dominio. |
| View | `views.py` y `urls.py` | Repartido: `urls.py` hace el enrutado, `views.py` orquesta. |
| Controller | Sin equivalente propio | Lo asumen `urls.py` y el middleware (sesión, CSRF, autenticación). |
| — | `templates/` | La plantilla, que en MVC no tiene contraparte y en MVT es capa de primera clase. |

Dos consecuencias prácticas para este proyecto:

1. **No hay controladores separados.** El papel de controlador está repartido entre
   `urls.py` y `views.py`, motivo por el cual este documento agrupa ambos archivos
   en una sola capa.
2. **La capa de Servicios es una extensión propia.** En MVC y en MVT el flujo
   termina en el modelo; aquí los Servicios se interponen entre Control y Modelo.
   No es un concepto del framework, sino una decisión de diseño de este proyecto.

### 1.3 Cliente-servidor

| Extremo | Componente | Rol |
| --- | --- | --- |
| Cliente | Navegador | Ejecuta el HTML, el CSS y el JavaScript de Bootstrap que entrega el servidor. No contiene lógica de negocio ni accede a la base de datos. |
| Servidor | Django bajo WSGI, con PostgreSQL 17 | Resuelve la solicitud, aplica las reglas y devuelve una página HTML completa. |

El servidor es sin estado entre solicitudes: el estado de sesión se mantiene en la
base de datos mediante `django.contrib.sessions`, y la capa de Control lo lee en
cada petición para resolver el usuario y su rol. La base de datos es el único
componente con estado persistente.

### 1.4 Aclaración terminológica: capas y 4+1

Este proyecto **no** se describe como «4+1». El 4+1 es el modelo de vistas de
Kruchten (lógica, desarrollo, física, procesos y escenarios) y se usa
exclusivamente en la **sección 5 del Informe Sumativa 1**, para representar el
sistema desde cinco perspectivas complementarias.

| | Arquitectura en capas | Modelo de vistas 4+1 |
| --- | --- | --- |
| Qué describe | La organización interna del software | Vistas complementarias de un mismo sistema |
| Pregunta que responde | ¿En qué capa vive esta regla y qué puede llamar? | ¿Cómo se ve el sistema desde el negocio, el software, la infraestructura o los procesos? |

Se documenta la diferencia porque el nombre «4+1» se prestaba a confusión: puede
leerse como «Vista, Controlador, Modelo, Servicio», es decir, como si fuera una
pila de capas, y no lo es.

---

## 2. Justificación

### 2.1 Por qué arquitectura en capas

| Motivo | Detalle |
| --- | --- |
| **Reglas de negocio centralizadas** | La disponibilidad del profesional y el solapamiento de horarios viven en procedimientos almacenados, no en las vistas. Un script de consolidación o un futuro servicio móvil obtiene exactamente la misma validación. |
| **Independencia de la interfaz** | Cambiar el HTML de la agenda no obliga a tocar las reglas de negocio, porque ninguna regla está escrita en una plantilla. |
| **Trazabilidad de la evaluación** | Cada historia de usuario se puede seguir hasta el archivo y la línea que la implementa. |
| **Mantenibilidad por el tamaño real del equipo** | Un proyecto con una persona a cargo no justifica capas artificiales, pero sí necesita que cada archivo tenga una sola razón para cambiar. Las cinco capas coinciden con las cinco razones de cambio reales del código. |

### 2.2 Por qué MVT y no MVC puro

Django no ofrece la separación de controladores que MVC presupone, y reconstruirla
sería duplicar lo que el framework ya resuelve. Se adopta el patrón tal como lo
implementa el framework y se documenta la equivalencia, en lugar de forzar una
estructura que el proyecto no usa.

### 2.3 Por qué cliente-servidor de dos niveles

La clínica opera con equipos propios y sin garantía de salida permanente a
internet. Un despliegue de dos niveles, con Bootstrap 5 servido localmente desde
`app/static/`, permite trabajar sin conexión. La lógica de negocio y la
persistencia quedan en un único servidor, lo que simplifica el despliegue y el
respaldo: basta respaldar PostgreSQL.

### 2.4 Alternativas descartadas

| Alternativa | Motivo del descarte |
| --- | --- |
| MVC estricto con controladores propios | El framework ya resuelve el enrutado; añadir controladores sería duplicar su función. |
| Arquitectura hexagonal con puertos y adaptadores | Adecuada para dominios con múltiples fuentes de datos o proveedores. Aquí hay una sola base de datos; la capa de Servicios cubre la necesidad. |
| Microservicios | El volumen de la clínica no lo justifica: agregaría despliegue, red y observabilidad sin beneficio. |
| API REST con frontend separado | La interfaz es HTML renderizado en el servidor; separar el frontend es una evolución futura, no una necesidad actual. |
| Capa de repositorio intermedia | Ver `docs/06_arquitectura.md` §4: no existe más de una fuente de datos por entidad. |

---

## 3. Componentes y responsabilidades

### 3.1 Inventario

| Componente | Archivo o ruta | Responsabilidad | No debe hacer |
| --- | --- | --- | --- |
| Navegador | — | Presentar y capturar la entrada del usuario | Almacenar reglas de negocio ni decidir permisos |
| Tabla de rutas | `vetgestion/urls.py` | Traducir la URL a una función de vista | Contener lógica de negocio |
| Vistas | `vetgestion/views.py` | Orquestar la solicitud, exigir sesión y rol, elegir plantilla | Escribir SQL ni reglas de negocio |
| Formularios | `vetgestion/forms.py` | Validar y limpiar la entrada del usuario | Escribir en la base de datos por su cuenta |
| Servicios | `vetgestion/servicios.py` | Ejecutar reglas de negocio y llamar procedimientos | Conocer el HTML ni la sesión del navegador |
| Modelos | `vetgestion/models.py` | Describir las 12 entidades y sus relaciones | Contener reglas de interfaz |
| ORM | Django ORM | Traducir operaciones Python a SQL parametrizado | Decidir permisos de negocio |
| Rutinas de datos | `bd/03_procedimientos_almacenados.sql` | 6 funciones `sp_*` y 2 funciones de disparador | Devolver HTML |
| Base de datos | PostgreSQL 17 | 12 tablas, 2 vistas, 10 índices; única fuente de verdad | Aceptar conexiones de un usuario sin rol |
| Configuración | `vetgestion_project/settings.py` | Middlewares, context processors, motor y variables de entorno | Contener lógica de negocio |

### 3.2 Cifras de la aplicación

| Elemento | Cantidad | Ubicación |
| --- | --- | --- |
| Patrones de URL | **20** | `urls.py` |
| Funciones de vista propias | **15** | `views.py` |
| Manejadores de autenticación de Django | **2** (`LoginView`, `LogoutView`) | `urls.py` |
| Funciones de servicio | **6** | `servicios.py` |
| Clases de formulario | **6** | `forms.py` |
| Modelos | **12** | `models.py` |
| Tablas | **12** | `bd/01_esquema.sql` |
| Vistas de base de datos | **2** | `bd/01_esquema.sql` |
| Índices propios | **10** | `bd/01_esquema.sql` |
| Procedimientos almacenados | **6** (`sp_*`) | `bd/03_procedimientos_almacenados.sql` |
| Disparadores | **2** | `bd/03_procedimientos_almacenados.sql` |
| Middlewares | **8** | `settings.py` |

Las 18 rutas restantes a las 2 de autenticación invocan las 15 funciones propias,
porque varias rutas comparten función: `propietario_editar` atiende la creación y la
edición, igual que `mascota_editar` y `cita_crear`.

### 3.3 Funciones de la capa de Servicios

| Función | Rutina que invoca | Capa que consume |
| --- | --- | --- |
| `registrar_cita(...)` | `sp_registrar_cita` | Control / Aplicación |
| `disponibilidad_profesional(...)` | `sp_disponibilidad_profesional` | Control / Aplicación |
| `historial_mascota(...)` | `sp_historial_mascota` | Control / Aplicación |
| `vacunas_por_vencer(...)` | `sp_vacunas_por_vencer` | Control / Aplicación |
| `buscar_mascotas(...)` | `sp_buscar_mascotas` | Control / Aplicación |
| `resumen_clinica(...)` | `sp_resumen_clinica` | Control / Aplicación |

`ErrorNegocio` traduce los mensajes de PostgreSQL a lenguaje natural para que la
vista nunca muestre errores técnicos al usuario.

---

## 4. Flujo de una solicitud

Se documenta el caso **agendar una cita** (`POST /agenda/nueva/`), que atraviesa
las cinco capas.

```
1. Cliente       El usuario completa el formulario y envía POST /agenda/nueva/
                 El token CSRF viaja en el cuerpo de la petición.

2. Servidor      WSGI entrega la petición al middleware de Django:
                 sesión, CSRF y autenticación se resuelven antes de la vista.

3. Control       urls.py localiza cita_crear por el patrón "agenda/nueva/".
                 @login_required descarta la petición si no hay sesión.

4. Control       views.cita_crear valida CitaForm.
                 form.is_valid() normaliza y limpia los datos de entrada.
                 Si el formulario es inválido, no se llega a la capa de datos.

5. Servicios     servicios.registrar_cita(...) abre una transacción y fija la
                 variable de sesión vetgestion.usuario_id, para que el disparador
                 de auditoría sepa qué usuario del sistema realizó la operación.

6. Datos        PostgreSQL ejecuta sp_registrar_cita(...), que valida que la
                 mascota y el profesional estén activos, que la duración sea de al
                 menos 10 minutos y que el intervalo no se solape con otra cita
                 del mismo profesional mediante OVERLAPS.

7. Datos        El INSERT sobre cita dispara trg_bitacora_cita, que escribe el
                 registro en bitacora. La auditoría no puede omitirse desde la
                 interfaz.

8. Modelo        La función devuelve el identificador generado y la transacción
                 confirma. Si el procedimiento lanza una excepción, se revierte
                 la transacción completa.

9. Control       ErrorNegocio, si lo hubo, se captura en la vista y se adjunta al
                 campo hora del formulario; el usuario ve un mensaje en lenguaje
                 natural y sus datos ingressados se conservan.

10. Presentación views.py llama a render(request, "cita_form.html", contexto).
                El context processor datos_comunes agrega rol y listas de apoyo.

11. Cliente       El servidor devuelve HTML completo; el navegador lo pinta con el
                 CSS y el Bootstrap servidos desde app/static/.
```

### 4.1 Los dos caminos hacia los datos

La misma aplicación recorre rutas distintas según la complejidad de la operación:

| Camino | Recorrido | Uso |
| --- | --- | --- |
| Lectura simple | Control → Modelo → Datos | Listados, agenda del día, fichas |
| Regla de negocio | Control → Servicios → Datos | Agendar citas, historial, reportes, búsqueda, vacunas por vencer |

### 4.2 Puntos de control de seguridad

El control de acceso se aplica en tres niveles, y los dos primeros los ejecuta
siempre el servidor:

| Nivel | Mecanismo | Ubicación |
| --- | --- | --- |
| Sesión | `@login_required` en las 15 vistas | `views.py` |
| Rol | `_requiere(usuario, *roles)` | `views.py` |
| Base de datos | El rol `vetgestion_app` no tiene `CREATE` sobre el esquema | `bd/04_permisos.sql` |

El ocultamiento de opciones en `base.html` es solo comodidad visual: la interfaz
nunca ofrece una acción que el servidor vaya a rechazar.

---

## 5. Evidencia de aplicación en el código

Cada afirmación de las secciones anteriores se comprueba en un archivo concreto.

### 5.1 Las capas existen y están separadas

| Capa | Evidencia | Verificado |
| --- | --- | --- |
| Presentación | 12 plantillas en `app/templates/` y `app/static/` con Bootstrap 5 local | `ls app/templates`, `ls app/static/vendor` |
| Control / Aplicación | 20 patrones de URL, 15 vistas propias, 6 formularios | `urls.py`, `views.py`, `forms.py` |
| Servicios | 6 funciones que invocan rutinas `sp_*`, ninguna contiene HTML | `servicios.py` |
| Modelo / Persistencia | 12 clases con `db_table` declarado | `models.py` |
| Datos | 12 tablas, 2 vistas, 10 índices, 6 rutinas, 2 disparadores | `bd/01_esquema.sql`, `bd/03_procedimientos_almacenados.sql` |

### 5.2 La dirección de dependencias se respeta

| Comprobación | Resultado |
| --- | --- |
| ¿Alguna plantilla contiene reglas de negocio? | No. Solo presentación y variables del contexto. |
| ¿`views.py` contiene SQL directo? | No. Consulta por ORM o delega en `servicios.py`. |
| ¿`servicios.py` conoce el HTML o la sesión HTTP? | No. Recibe identificadores y devuelve datos. |
| ¿`models.py` contiene lógica de interfaz? | No. Solo mapeo, `__str__`, `ordering` y propiedades derivadas. |

### 5.3 Las cifras declaradas se comprobaron en el código

| Cifra declarada | Comprobación | Resultado |
| --- | --- | --- |
| 20 patrones de URL | `Select-String "path\(" urls.py` | 20 |
| 15 funciones de vista propias | `Select-String "^@login_required" views.py` | 15 |
| 2 manejadores de autenticación de Django | `LoginView` y `LogoutView` en `urls.py` | 2 |
| 6 funciones de servicio | `Select-String "^def " servicios.py` menos el auxiliar `_vacio` | 6 |
| 12 modelos | `Select-String "^class " models.py` | 12 |
| 6 formularios | `Select-String "^class " forms.py` | 6 |
| 12 tablas | `Select-String "^CREATE TABLE" bd/01_esquema.sql` | 12 |
| 10 índices | `Select-String "^CREATE INDEX" bd/01_esquema.sql` | 10 |
| 6 procedimientos y 2 disparadores | `CREATE OR REPLACE FUNCTION` en `bd/03` | 8 funciones |
| 8 middlewares | `settings.py` | 8 |

### 5.4 El context processor es `datos_comunes`

| Comprobación | Ubicación |
| --- | --- |
| Definición | `context_processors.py`, función `datos_comunes` |
| Registro | `settings.py`, lista `context_processors` |

Entrega `rol_actual`, `es_admin`, `es_veterinario`, `es_recepcion`, `profesionales`
y `estados`. Permite que `base.html` oculte opciones según el rol sin repetir lógica
en cada vista.

### 5.5 La frontera de permisos en la base de datos

`bd/04_permisos.sql` concede al rol `vetgestion_app` conectividad, uso del esquema,
permisos de lectura y escritura sobre las tablas del dominio, y ejecución de las
rutinas declaradas. Le revoca `CREATE` sobre el esquema, de modo que la aplicación
no puede alterar la estructura de la base de datos aunque se introduzca una
inyección de SQL.

---

## 6. Ventajas y limitaciones

### 6.1 Ventajas

| Ventaja | Efecto observable |
| --- | --- |
| Reglas de negocio en un solo lugar | La agenda no admite horarios solapados desde la interfaz, desde un script o desde una futura API, porque la validación está en el motor. |
| Auditoría no evadible | El disparador `auditoria_cita` escribe la bitácora; la aplicación no puede saltársela. |
| Errores en lenguaje natural | `ErrorNegocio` evita que el usuario vea mensajes de PostgreSQL. |
| Permisos aplicados en el servidor | El navegador puede ocultar botones, pero no concede acceso. |
| Despliegue de dos niveles | La clínica opera sin salida a internet porque Bootstrap se sirve localmente. |
| Trazabilidad directa | Cada historia de usuario se sigue hasta archivo y línea. |
| Pruebas sobre el esquema real | La base plantilla `template_vetgestion` contiene el esquema y las rutinas, de modo que las pruebas ejercitan la misma lógica que producción. |

### 6.2 Limitaciones

| Limitación | Consecuencia | Mitigación actual |
| --- | --- | --- |
| Los servicios dependen de PL/pgSQL | La lógica de negocio está partida entre Python y SQL, y un cambio exige revisar ambos lados | Cada función de `servicios.py` tiene una única función `sp_*` como contraparte, documentada en la tabla 3.3 |
| No hay capa de repositorio | Las consultas simples por ORM se escriben directamente en las vistas | Aceptado: una sola fuente de datos por entidad. Decisión registrada en `docs/06_arquitectura.md` §4 |
| Acoplamiento al framework | Cambiar de Django implicaría rehacer Presentación y Control | Riesgo aceptado: el proyecto usa el framework como plataforma, no como biblioteca |
| Lógica de presentación en el contexto | `views.py` arma el diccionario de contexto de cada plantilla | Aceptable con 12 plantillas; si creciera, convendría un view helper por vista |
| Autorización repetida | `_requiere(...)` se invoca al inicio de cada vista sensible | Riesgo de olvidar una llamada; la segunda barrera es el permiso del rol en la base de datos |
| Sin caché ni cola | Cada visita al panel ejecuta consultas de resumen | tolerable con el volumen de una clínica; se mide en el mantenimiento |
| Sin versionado del esquema | El DDL se aplica por scripts, sin migraciones reversibles | `docs/05_mantencion.md` documenta el procedimiento de respaldo previo |

---

## 7. Retroalimentación del docente

> **Sección pendiente.** Se completa después de la revisión de esta fase.

### 7.1 Consultas al docente

| N.º | Consulta | Respuesta de Patricio Araya | Fecha |
| --- | --- | --- | --- |
| 1 | ¿Considera adecuada la separación en cinco capas, o corresponde fusionar Servicios con Modelo por tratarse de un proyecto de alcance acotado? | | |
| 2 | ¿La capa de Servicios debe invocar rutinas almacenadas, o el patrón esperado es que toda la regla se exprese en Python con el ORM? | | |
| 3 | ¿Se requiere una capa de repositorio explícita para evaluar el patrón, aunque exista una sola fuente de datos? | | |
| 4 | ¿La arquitectura cliente-servidor de dos niveles satisface el modelo cliente-servidor de la rúbrica, o se espera un tercer nivel? | | |
| 5 | ¿Debe incorporarse un gateway inverso (Nginx) como capa de infraestructura para el despliegue? | | |

### 7.2 Observaciones del estudiante

| Aspecto | Comentario |
| --- | --- |
| Punto a favor de la decisión actual | |
| Duda o punto débil detectado | |
| Cambio propuesto a partir de la retroalimentación | |

### 7.3 Registro de cambios por retroalimentación

| Fecha | Consulta observada | Cambio realizado | Archivo afectado |
| --- | --- | --- | --- |
| | | | |

---

## 8. Referencias

- Object Management Group. (2017). *OMG Unified Modeling Language (OMG UML), version 2.5.1*. https://www.omg.org/spec/UML/2.5.1
- Fowler, M. (2018). *Patterns of Enterprise Application Architecture*. Addison-Wesley. Referencia para el patrón cliente-servidor y la separación de capas.
- Fielding, R. (2000). *Architectural Styles and the Design of Network-based Software Architectures*. Tesis doctoral, Universidad de California, Irvine. Referencia para la distinción entre arquitectura en capas y arquitectura REST.
- Django Software Foundation. (2024). *The MVT architecture*. Documentación oficial de Django. https://docs.djangoproject.com/en/5.2/topics/templates/mvt/
- INACAP. (s. f.). *Guía de proyecto: Proyecto de software con aplicación de metodologías ágiles* [Material de asignatura].
- Documentos internos: `README.md`, `docs/01_instalacion.md`, `docs/03_base_de_datos.md`, `docs/06_arquitectura.md`, `docs/05_mantencion.md`.
- Diagrama de esta fase: `diagramas/arquitectura_capas.png` (figura renderizada) y `diagramas/arquitectura_capas.puml` (fuente PlantUML equivalente).