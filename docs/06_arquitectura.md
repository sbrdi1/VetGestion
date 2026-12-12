# Arquitectura y documentación de clases

> Inventario vigente ES4: [`12_documentacion_tecnica_es4.md`](12_documentacion_tecnica_es4.md), generado desde los modelos actuales. El diagrama actualizado está en `diagramas/es4_clases.puml` y sus dos láminas PNG. Las cinco capas se mantienen; las consultas simples usan ORM directamente desde control y las complejas usan servicios, por lo que no todas las rutas atraviesan cada capa en secuencia estricta.

## 1. Patrón arquitectónico

### 1.1 Arquitectura en capas

VetGestión se organiza en **cinco capas** con responsabilidades separadas y una
dirección de dependencia única: cada capa invoca solo a la que está inmediatamente
debajo y nunca a una que la supere.

| Capa | Ubicación | Responsabilidad |
| --- | --- | --- |
| Presentación | `app/templates/`, `app/static/` | Estructura visual, estilos y mensajes al usuario. |
| Control / Aplicación | `vetgestion/urls.py`, `vetgestion/views.py`, `vetgestion/permisos.py`, `vetgestion/forms.py` | Enrutado, sesión, control de acceso por rol, orquestación y validación de entrada. |
| Servicios | `vetgestion/servicios.py` | Reglas de negocio y frontera con la base de datos. |
| Modelo / Persistencia | `vetgestion/models.py` y el ORM de Django | Mapeo de las tablas del dominio y sus relaciones. |
| Datos | PostgreSQL 17 y los scripts `bd/*.sql` | Tablas, vistas, procedimientos almacenados, disparadores y permisos. |

**`settings.py` no es una capa.** Es configuración transversal e infraestructura
técnica: instala los middlewares, registra el context processor `datos_comunes`,
declara el motor de base de datos y resuelve las variables de entorno. La consumen
todas las capas, pero no contiene lógica de negocio ni de presentación, por lo que
no participa en la cadena de dependencias.

Las cinco capas se aplican a los dos caminos de acceso a datos que usa la
aplicación: las lecturas simples por ORM, que atraviesan Control → Modelo → Datos,
y las reglas críticas, que atraviesan Control → Servicios → Datos.

**Figura. Arquitectura en cinco capas con la configuración como elemento transversal.**

![Arquitectura en cinco capas de VetGestión: presentación, control/aplicación, servicios, modelo y persistencia, y datos](../diagramas/arquitectura_capas.png)

En la figura, `models.py` y el ORM están dentro de la capa **Modelo y Persistencia**,
mientras que las tablas, las vistas, los procedimientos almacenados y los disparadores
están en la capa **Datos**, que corresponde a PostgreSQL como motor independiente y
queda fuera del proceso de Django. `settings.py` aparece aparte, señalado como
configuración transversal.

### 1.2 Patrón MVT de Django y su relación con MVC

Django implementa **MVT** (*Model Template View*), una variante de MVC en la que el
framework invierte una de las piezas: no existe un dispatcher externo que reciba la
petición y la encamine a un controlador, porque el enrutado y la selección de la
vista los resuelve el propio framework.

| MVC | MVT (Django) | Correspondencia |
| --- | --- | --- |
| Model | `models.py` | Igual: representa los datos y las reglas del dominio. |
| View | `views.py` y `urls.py` | Repartido: `urls.py` hace el enrutado y `views.py` orquesta la solicitud. |
| Controller | Sin equivalente propio | Lo asumen `urls.py` (resolver la ruta) y el middleware de Django (sesión, CSRF, autenticación). |
| — | `templates/` | La plantilla, que en MVC no tiene contraparte propia y en MVT es una capa de primera clase. |

Las dos diferencias prácticas para este proyecto:

1. **No hay controladores separados.** El papel de controlador está repartido entre
   `urls.py`, que traduce la ruta en una función, y `views.py`, que orquesta. Por eso
   el documento agrupa ambos archivos en la capa de Control / Aplicación.
2. **La capa de Servicios es una extensión propia.** En MVC y en MVT el flujo
   termina en el modelo; en VetGestión la capa de Servicios se interpone entre
   Control y Modelo para aislar el acceso a datos complejos en rutinas de negocio
   reutilizables. No es un concepto del framework, sino una decisión de diseño de
   este proyecto.

### 1.3 Arquitectura cliente-servidor

La aplicación es **cliente-servidor de dos niveles**, sin capa de aplicación
intermedia desplegada por separado:

| Extremo | Componente | Rol |
| --- | --- | --- |
| Cliente | Navegador | Ejecuta el HTML, el CSS y el JavaScript de Bootstrap que entrega el servidor. No contiene lógica de negocio ni accede a la base de datos. |
| Servidor | Django bajo WSGI, con PostgreSQL 17 | Resuelve la solicitud, aplica las reglas y devuelve una página HTML completa. |

El servidor es sin estado entre solicitudes: el estado de sesión se mantiene en la
base de datos mediante `django.contrib.sessions`, y la capa de control lo lee para
resolver el usuario y su rol en cada petición. La base de datos es el único
componente con estado persistente.

Flujo típico de una petición:

```
Navegador (cliente)
  → WSGI → urls.py (resuelve la ruta)
  → vista (decorator de rol, valida el formulario)
  → servicio (regla de negocio; llama al procedimiento almacenado)
  → PostgreSQL (procedimiento + disparadores)
  → plantilla HTML con el contexto
  → respuesta renderizada al navegador
```

**Por qué un servicio y no acceso directo desde la vista:** las reglas críticas
(disponibilidad de horario, validación de mascota activa, cálculo de reportes)
viven en procedimientos almacenados, de modo que la misma regla se aplica desde
la interfaz, desde un script de consolidation o desde otro sistema, sin
duplicar lógica.

### 1.4 Nota terminológica: capas y 4+1 son cosas distintas

Esta solución se describe como **arquitectura en capas**, y no como «4+1». Los dos
vocablos corresponden a modelos diferentes y conviene no confundirlos:

| | Arquitectura en capas | Modelo de vistas 4+1 |
| --- | --- | --- |
| Qué describe | La organización interna del software | Vistas complementarias de un mismo sistema |
| Pregunta que responde | ¿En qué capa vive esta regla y qué puede llamar? | ¿Cómo se ve el sistema desde el negocio, el software, la infraestructura o los procesos? |
| Dónde se aplica | Este documento y `docs/07_fase_1_arquitectura.md` | Sección 5 del Informe Sumativa 1 |

El 4+1 es el modelo de vistas de Kruchten: cuatro vistas obligatorias (lógica, de
desarrollo, física y de procesos) más una quinta de escenarios. En VetGestión se
usa **solo** en la sección 5 del Informe Sumativa 1, para representar el sistema
desde esas cinco perspectivas, y **no** describe cómo está repartido el código.

Conviene señalarlo porque el nombre «4+1» se prestaba a confusión: se leía como
«Vista, Controlador, Modelo, Servicio», es decir, como si fuera una pila de capas.
No lo es.

## 2. Clases de la aplicación

### 2.1 Modelos (`models.py`)

| Clase | Tabla | Responsabilidad |
| --- | --- | --- |
| `Rol` | `rol` | Catálogo de roles; define las opciones de `Usuario.rol`. |
| `Usuario` | `usuario` | Usuario personalizado sobre `AbstractUser` con `telefono` y `rol_id`. |
| `Especialidad` | `especialidad` | Catálogo de especialidades profesionales. |
| `Profesional` | `profesional` | Veterinario, opcionalmente ligado a un `Usuario`. |
| `Propietario` | `propietario` | Cliente; expone `nombre_completo` y valida el RUT. |
| `Especie` | `especie` | Catálogo de especies. |
| `Mascota` | `mascota` | Animal; calcula `edad` y expone `propietario`. |
| `EstadoCita` | `estado_cita` | Catálogo de estados con color para la agenda. |
| `Cita` | `cita` | Reserva; valida solapamiento en Python y en el procedimiento. |
| `Atencion` | `atencion` | Registro clínico; puede referenciar la `Cita` atendida. |
| `Vacuna` | `vacuna` | Aplicación de vacuna y próxima dosis. |
| `Bitacora` | `bitacora` | Auditoría; solo la escriben los disparadores. |

Cada modelo declara `__str__` para las listas y el panel, y `Meta.ordering`
para que la agenda y la ficha entreguen datos ordenados sin trabajo adicional
en la vista.

### 2.2 Servicio (`servicios.py`)

| Función | Responsabilidad |
| --- | --- |
| `registrar_cita(...)` | Envuelve `sp_registrar_cita`, fija el usuario de la sesión y traduce las excepciones SQL a `ErrorNegocio`. |
| `disponibilidad_profesional(profesional, fecha)` | Devuelve los horarios libres del profesional desde `sp_disponibilidad_profesional`. |
| `historial_mascota(mascota)` | Historial consolidado desde `sp_historial_mascota`. |
| `resumen_clinica(inicio, fin)` | Indicadores del reporte desde `sp_resumen_clinica`. |
| `vacunas_por_vencer(dias)` | Alertas del panel desde `sp_vacunas_por_vencer`. |
| `buscar_mascotas(texto)` | Búsqueda por mascota o propietario desde `sp_buscar_mascotas`. |

`ErrorNegocio` es la excepción que traduce los mensajes de PostgreSQL a lenguaje
natural para la interfaz, de modo que la vista nunca muestra errores técnicos.
El cambio de estado de una cita se resuelve en la vista con el ORM porque es una
actualización simple de `estado_id` más su registro en la bitácora.

### 2.3 Formularios (`forms.py`)

`EstiloFormulario` (clase base que aplica los estilos), `PropietarioForm`,
`MascotaForm`, `CitaForm`, `AtencionForm` y `VacunaForm`. Todos usan los widgets
de fecha en formato ISO (`type="date"`) para evitar las diferencias de formato
del navegador.

La validación del RUT se hace en el formulario y no en la base de datos, porque
el dígito verificador es una regla de interfaz, no una restricción de
integridad referencial. Las demás reglas replican las restricciones `CHECK` del
esquema para que el usuario reciba el error en el formulario y no como una
excepción de la base de datos.

`EstiloFormulario` admite un argumento `mascota` que fija la mascota por la URL:
cuando se entrega, el campo `mascota` se retira del formulario y el selector de
cita se limita a las citas de esa mascota. Así, los identificadores de negocio no
se aceptan desde el cuerpo del formulario.

### 2.4 Permisos (`permisos.py`)

Módulo separado que concentra la política de acceso. Contiene:

- `PERMISOS_POR_RECURSO`: qué roles acceden a cada recurso.
- `MATRIZ_PERMISOS`: la misma decisión en forma documentada, con las tres
  columnas del proyecto (administrador, veterinario y recepción) y un
  `recurso_id` que la enlaza con la tabla anterior.
- `requiere_roles(*nombres)` y `requiere_recurso(recurso)`: los decoradores que
  las vistas aplican.
- `_registrar_denegacion`: escribe en la bitácora el intento rechazado.

La separación permite que las vistas solo declaren *qué* protegen y que la
matriz documentada no pueda divergir del comportamiento real, porque ambas leen
la misma fuente. Las pruebas comparan columna por columna.

### 2.5 Vistas (`views.py`)

| Vista | Ruta | Acceso |
| --- | --- | --- |
| `LoginView` / `LogoutView` de Django | `/entrar/`, `/salir/` | Público |
| `panel` | `/` | Usuario autenticado (resumen clínico solo para veterinario y administrador) |
| `registro_actividad` | `/actividad/` | Administrador |
| `propietarios`, `propietario_editar` | `/propietarios/`, `/propietarios/nuevo/`, `/propietarios/<pk>/editar/` | Usuario autenticado |
| `mascotas`, `mascota_editar` | `/mascotas/`, `/mascotas/nueva/`, `/mascotas/<pk>/editar/` | Usuario autenticado |
| `agenda` | `/agenda/` | Usuario autenticado |
| `cita_crear` | `/agenda/nueva/`, `/agenda/profesional/<profesional_id>/nueva/` | Usuario autenticado |
| `cita_editar` | `/citas/<pk>/editar/` | Usuario autenticado |
| `cita_estado` | `/citas/<pk>/estado/` | Usuario autenticado |
| `ficha` | `/ficha/<pk>/` | Veterinario o administrador |
| `atencion_crear` | `/ficha/<mascota_id>/atencion/` | Veterinario o administrador |
| `vacuna_crear` | `/ficha/<mascota_id>/vacuna/` | Veterinario o administrador |
| `reportes` | `/reportes/` | Administrador |
| `usuarios` | `/usuarios/` | Administrador |

`urls.py` declara **20 patrones de URL**. Dos los resuelve la clase de Django
`LoginView` y `LogoutView`; los 18 restantes invocan las **15 funciones de vista
propias** de `views.py`, ya que varias rutas comparten función: `propietario_editar`
atiende la creación y la edición, igual que `mascota_editar` y `cita_crear`.

El control de acceso tiene tres niveles: el decorador de `permisos.py`, que
combina `@login_required` con la verificación del rol, el ocultamiento en las
plantillas y los privilegios de la base de datos. Los dos primeros los aplica
siempre el servidor; el tercero es solo comodidad visual, de modo que la interfaz
nunca ofrece una acción que el servidor vaya a rechazar.

Un usuario sin sesión es redirigido al ingreso; un usuario con sesión pero sin
el rol recibe **403 Forbidden** con la plantilla `403.html`, porque el problema no
es de navegación sino de autorización.

### 2.6 Contexto y plantillas

El context processor `datos_comunes` (`context_processors.py`), registrado en
`settings.py`, entrega al motor de plantillas el usuario activo, su rol, los
indicadores `es_admin`, `es_veterinario` y `es_recepcion`, y las listas de
profesionales y estados de cita, para que el menú y los avisos se ajusten sin
repetir lógica en cada vista.

## 3. Decisiones técnicas

| Decisión | Alternativa descartada | Motivo |
| --- | --- | --- |
| Django 5.2 LTS | Flask o FastAPI |ORM, sistema de autenticación, formularios y panel administrativo en un solo framework. |
| PostgreSQL 17 | SQLite | `OVERLAPS`, disparadores, vistas y procedimientos disponibles sin emularlos. |
| Procedimientos almacenados | Toda la lógica en Python | Una sola implementación de la regla de agenda, reutilizable y verificable desde el motor. |
| Bootstrap 5 servido localmente | CDN | La clínica puede trabajar sin salida a internet. |
| Contraseñas con el hasher de Django | Contraseñas cifradas a mano | Reutilizar un algoritmo auditado en lugar de uno propio. |
| GUC `vetgestion.usuario_id` | columna `usuario_id` en `cita` | La auditoría la escribe el motor, no la aplicación; imposible saltarla desde la interfaz. |
| Plantilla de base de datos para las pruebas | Reconstruir el esquema en cada corrida | Arranque rápido y estado idéntico al de la clínica. |

## 4. Capa de repositorio

En esta versión la frontera de persistencia está en la capa de servicios: los
modelos se consultan con el ORM de Django y las reglas complejas con
procedimientos almacenados. No se agregó un repositorio intermedio porque no
existe más de una fuente de datos por entidad; se documenta la decisión para que
sea evaluable y se pueda incorporar en una evolución futura sin cambiar las
vistas ni los servicios.
