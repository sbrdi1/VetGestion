# SEGURIDAD.md — Estándares de programación segura

> Vigencia ES4: el cierre y las pruebas actuales están en `docs/10_cierre_es4.md` y `pruebas/es4/`. Se mantiene la política por roles. Se corrigieron módulo 11, seeds nuevos, errores SQL genéricos, bitácora sin observaciones libres y confirmación de cancelación. Las migraciones 0002/0003 agregan integridad de agenda (incluida concurrencia/reactivación) y fecha clínica chilena. Los scripts de inicialización no borran tablas/datos; el rol de ejecución VPS no tiene CREATEDB ni es dueño de objetos. La base local y su .env no se alteraron.

**Proyecto:** VetGestión · Unidad 2 · Ingeniería de Software
**Fase:** 2 — Incluir estándares de programación segura
**Alcance:** aplicación web Django y rol de base de datos `vetgestion_app`

Este documento describe los controles de seguridad implementados en el código,
cómo verificarlos y qué riesgos quedan abiertos. La matriz de permisos no es una
descripción manual: `app/vetgestion/permisos.py` es la única fuente de verdad y
las pruebas comparan la tabla de este documento contra el comportamiento real.

---

## 1. Roles

El proyecto define tres roles, cargados en la tabla `rol` por `bd/02_datos_prueba.sql`:

| Rol | Alcance |
| --- | --- |
| **Administrador** | Acceso total, incluidos reportes, usuarios y auditoría. |
| **Veterinario** | Registro y agenda, más ficha clínica, atenciones y vacunas. |
| **Recepción** | Registro y agenda. Sin acceso a información clínica. |

## 2. Matriz de permisos

Las tres columnas siguen el orden administrador, veterinario y recepción.

| Recurso | Ruta | Administrador | Veterinario | Recepción |
| --- | --- | --- | --- | --- |
| Panel general | `/` | Ver | Ver | Ver |
| Panel · últimas atenciones y diagnósticos | `/` | Ver | Ver | No (403) |
| Panel · alertas de vacunas por vencer | `/` | Ver | Ver | No (403) |
| Bitácora de auditoría | `/actividad/` | Ver | No (403) | No (403) |
| Propietarios | `/propietarios/`, `/propietarios/nuevo/`, `/propietarios/<pk>/editar/` | Ver, crear, editar y administrar | Ver, crear, editar y administrar | Ver, crear, editar y administrar |
| Mascotas | `/mascotas/`, `/mascotas/nueva/`, `/mascotas/<pk>/editar/` | Ver, crear, editar y administrar | Ver, crear, editar y administrar | Ver, crear, editar y administrar |
| Agenda y citas | `/agenda/`, `/agenda/nueva/`, `/citas/<pk>/editar/`, `/citas/<pk>/estado/` | Ver, crear, editar y administrar | Ver, crear, editar y administrar | Ver, crear, editar y administrar |
| Ficha clínica completa | `/ficha/<pk>/` | Ver | Ver | No (403) |
| Atenciones clínicas | `/ficha/<mascota_id>/atencion/` | Crear | Crear | No (403) |
| Vacunas | `/ficha/<mascota_id>/vacuna/` | Crear | Crear | No (403) |
| Reportes | `/reportes/` | Ver | No (403) | No (403) |
| Usuarios y roles | `/usuarios/` | Ver y administrar | No (403) | No (403) |
| Eliminar registros | — | No aplica | No aplica | No aplica |
| Administración técnica de Django | `/admin/` | Solo superusuario y con `DJANGO_ENABLE_ADMIN=True` | No (403) | No (403) |

Ninguna vista expone una operación de borrado, por lo que la columna Eliminar es
uniformemente «No aplica».

## 3. Control de acceso

### 3.1 Dónde se aplica

La autorización se aplica **solo en el servidor**. Las vistas declaran el recurso
que protegen mediante un decorador de `app/vetgestion/permisos.py`:

```python
@permisos.requiere_recurso("ficha")
def ficha(request, pk):
    ...
```

`requiere_recurso` lee los roles permitidos de `PERMISOS_POR_RECURSO`, la misma
fuente que alimenta la matriz, de modo que una vista y su documentación no pueden
separarse.

### 3.2 Respuestas

| Situación | Respuesta |
| --- | --- |
| Sin sesión iniciada | Redirección 302 al formulario de ingreso (`LOGIN_URL`). |
| Con sesión, pero sin el rol | **403 Forbidden** con `templates/403.html`. |
| Con sesión y el rol correcto | La vista se ejecuta. |

El 403 se elige porque no es un problema de navegación sino de autorización: el
usuario existe y su sesión es válida, pero la operación no le corresponde.

### 3.3 Registro del intento denegado

Todo acceso rechazado por rol queda en la bitácora con la acción `DENEGAR`. El
detalle describe la petición (`GET /reportes rechazado por rol`) y nunca incluye
credenciales ni información clínica.

### 3.4 Ocultamiento en la interfaz

El ocultamiento de enlaces (`base.html`, `panel.html`, `agenda.html`,
`mascotas.html`) es **comodidad visual, no seguridad**. Sirve para que la interfaz
no ofrezca una acción que el servidor va a rechazar; si alguien la oculta, la
respuesta real sigue siendo 403.

Para recepción, además de ocultar los enlaces, la vista `panel` **no ejecuta** las
consultas de atenciones ni de vacunas por vencer, de modo que esos datos no llegan
a construirse en memoria para un rol que no puede verlos.

## 4. Validación de entrada

Todas las reglas se comprueban en el servidor, en `app/vetgestion/forms.py`. Los
atributos `min`, `max` o `required` del HTML son ayudas visuales, no controles.

| Campo | Regla |
| --- | --- |
| RUT | Se normaliza (sin puntos ni espacios) y se valida el **dígito verificador módulo 11**. Se acepta `K` como verificador. |
| Teléfono | Entre 8 y 15 dígitos, con prefijo `+` opcional. |
| Peso de mascota | Mayor que cero, replicando `CHECK (peso_kg > 0)`. |
| Microchip | Se normaliza a mayúsculas, admite letras, dígitos y guiones. Si queda vacío se guarda como `NULL`, no como cadena vacía, porque la columna es única. |
| Fecha de nacimiento | No puede ser futura. |
| Duración de cita | Entre 10 y 240 minutos, replicando `CHECK (duracion_min BETWEEN 10 AND 240)`. |
| Fecha de cita | Una cita nueva no puede quedar en el pasado. Editar una cita antigua sigue permitido, y moverla a una fecha pasada no. |
| Solapamiento de citas | Al editar se reproduce exactamente la regla de `sp_registrar_cita`: mismo profesional, misma fecha, estados distintos de *Cancelada* y *No asistio*, e intervalos que se superponen. Dos citas consecutivas que solo se tocan no se consideran solapadas. El alta sigue validándose en la base de datos. |
| Fecha de atención | No puede ser futura. Se permiten atenciones históricas. |
| Fechas de vacuna | La aplicación no puede ser futura y la próxima dosis no puede ser anterior a la aplicación. |

## 5. Manipulación de identificadores (IDOR)

Los identificadores de negocio **nunca se aceptan desde el cuerpo del formulario**:

- La **mascota** de una atención o de una vacuna se toma de la URL. El campo
  `mascota` se retira del formulario, de modo que un `POST` manipulado no puede
  desviar el registro a otra mascota.
- El **profesional** de una atención o vacuna lo impone el servidor a partir del
  perfil del usuario en sesión. Solo el administrador, que actúa en nombre de la
  clínica, conserva el selector.
- La **cita** asociada a una atención se limita a las citas de la mascota de la
  URL, y una cita de otra mascota se rechaza aunque se manipule el `POST`.
- Los identificadores recibidos por GET se convierten con `_entero_seguro`, que
  devuelve `None` en vez de propagar una excepción.

## 6. Errores y filtraciones de información

- `templates/403.html` y `templates/500.html` son páginas propias, sin trazas,
  sin nombres de clases de Python y sin datos del servidor.
- Cuando `DEBUG=True` Django muestra su propia página de error; por eso el valor
  de `DJANGO_DEBUG` debe ser `False` en cualquier entorno real.
- Un `IntegrityError` se captura **solo** alrededor de la operación concreta que
  puede fallar, dentro de `transaction.atomic()`, y se traduce a un mensaje
  genérico. No se capturan excepciones genéricas en `views.py`, porque ocultaría
  fallos reales. El mensaje nunca reproduce el texto del motor de base de datos
  (`duplicate key`, nombres de restricciones, nombres de relación).

## 7. Sesiones, formularios y cookies

- Todas las vistas de escritura usan `@login_required` o un decorador de rol, que
  ya lo incluye.
- `CsrfViewMiddleware` está activo y todos los formularios incluyen
  `{% csrf_token %}`. Las pruebas verifican que un `POST` sin token recibe 403.
- `SESSION_COOKIE_HTTPONLY = True`, `X_FRAME_OPTIONS = "DENY"` y
  `SECURE_CONTENT_TYPE_NOSNIFF = True` están activos en el código.
- `SECRET_KEY` es obligatoria: si falta, la aplicación no arranca
  (`ImproperlyConfigured`). No existe un valor de respaldo en el código.
- Los cuatro validadores de contraseña de Django están activos.

## 8. Privilegios de base de datos

El rol `vetgestion_app` no es propietario del esquema y no puede modificar su
lógica. `bd/04_permisos.sql` define:

| Tabla | Privilegios |
| --- | --- |
| Tablas del dominio | `SELECT, INSERT, UPDATE, DELETE, REFERENCES` |
| `bitacora` | `SELECT, INSERT, REFERENCES` — **sin `UPDATE`, `DELETE` ni `TRUNCATE`** |

La bitácora es un registro de solo agregado: la aplicación escribe cada
movimiento, pero no puede alterar ni borrar lo ya registrado.

Además, `EXECUTE` sobre las rutinas de negocio se revoca a `PUBLIC` antes de
otorgarse a `vetgestion_app`, y `CREATE` sobre el esquema queda revocado.

> **Pendiente de despliegue:** el script debe ejecutarse nuevamente sobre la base
> de datos real. Hasta entonces, el rol conserva los permisos anteriores.

## 9. Administración técnica de Django

`/admin/` **no está publicado** mientras `DJANGO_ENABLE_ADMIN` no valga `True`
(valor por omisión `False`), aunque `django.contrib.admin` siga instalado.

Para habilitarlo localmente, agregar al archivo `.env`:

```
DJANGO_ENABLE_ADMIN=True
```

La cuenta `admin` es superusuario y puede administrarlo cuando la variable esté
activa. En producción conviene mantenerlo deshabilitado y usar los flujos propios
de la aplicación.

## 10. Pruebas

```powershell
cd app
python manage.py test vetgestion -v 2
```

**Resultado actual: 102 pruebas, todas correctas.**

| Archivo | Pruebas | Cobertura |
| --- | --- | --- |
| `tests/test_servicios.py` | 20 | Esquema, procedimientos y disparadores. |
| `tests/test_vistas.py` | 27 | Autenticación, permisos, formularios y flujos. |
| `tests/test_seguridad.py` | 55 | Controles de esta Fase 2. |

Las 55 pruebas de seguridad cubren, entre otros:

- La matriz de permisos coincide con `PERMISOS_POR_RECURSO`, columna por columna.
- Recepción y veterinario reciben 403 en los recursos que les corresponden.
- El intento denegado queda registrado y no guarda credenciales.
- Las pantallas 403 y 500 no filtran detalles técnicos.
- El panel de recepción no muestra diagnósticos ni alertas de vacunas, y el del
  veterinario sí.
- Los enlaces a la ficha clínica no aparecen para recepción.
- La atención y la vacuna se guardan en la mascota de la URL aunque el `POST`
  envíe otra; el profesional lo impone el servidor; una cita de otra mascota se
  rechaza.
- La bitácora no copia el diagnóstico de la atención.
- Validaciones de RUT, teléfono, peso, microchip, duración, fechas y solapamiento.
- Dos mascotas sin microchip se registran sin chocar con la unicidad.
- El administrador no puede cambiar su propio rol ni desactivarse.
- Un `IntegrityError` produce un mensaje genérico y no filtra detalles del motor.
- `views.py` no contiene `except Exception`.
- Un `POST` sin token CSRF recibe 403.
- El panel de Django no está expuesto por omisión y la aplicación no arranca sin
  `SECRET_KEY`.

## 11. Riesgos pendientes

| Riesgo | Estado | Mitigación propuesta |
| --- | --- | --- |
| Sin límite de intentos de ingreso (fuerza bruta) | Abierto | Middleware de limitación por IP y usuario, o bloqueo temporal tras N intentos fallidos. No se implementó en esta fase para no inventar un mecanismo a medias. |
| Unicidad del RUT solo textual | Abierto | Un registro previo guardado como `9.876.543-0` no colisiona con `9876543-0`. Normalizar los RUT existentes y agregar un índice único sobre una expresión o una columna generada. |
| RUT de prueba con dígito verificador inválido | Corregido para instalaciones nuevas | Seeds con verificadores estándar y regresiones independientes. Los registros heredados de una base existente requieren revisión de datos antes de transferirse. |
| `servicios.py` capturaba `except Exception` | Corregido ES4 | Captura DatabaseError y limita los mensajes visibles a errores de negocio conocidos; el resto usa aviso genérico. |
| Sin cabecera de Content-Security-Policy | Abierto | Declarar una CSP restrictiva en la configuración o en el servidor web. |
| Caducidad de sesión no configurada | Abierto | Definir `SESSION_COOKIE_AGE` y la expiración por inactividad según la política de la clínica. |
| Cuentas de demostración activas | Evitadas en instalación productiva nueva | inicializar_bd sin --demo solo crea catálogos. Si se importa una base antigua, revisar/desactivar las cuentas sintéticas antes de publicar. DEBUG=False oculta la ayuda demo del login. |
| Entorno local en HTTP con `DEBUG=True` | Esperado | En producción usar `DJANGO_DEBUG=False` y `DJANGO_SSL=True`. |
| Privilegios de la bitácora sin aplicar | Pendiente | Ejecutar `bd/04_permisos.sql` con el superusuario. |

## 12. Verificación de despliegue

```powershell
python manage.py check --deploy
```

| Escenario | Resultado |
| --- | --- |
| Valores locales (`DJANGO_DEBUG=True`, `DJANGO_SSL=False`) | 5 advertencias: HSTS, redirección HTTPS, cookies seguras y `DEBUG`. Esperadas en desarrollo sobre `http://`. |
| Referencia ES4 con DEBUG=False, SSL=True, HSTS anual, subdominios/preload activos y secreto aleatorio | `System check identified no issues`, evidencia deploy.txt. El ejemplo gradual con subdominios/preload=False conserva W005/W021 hasta que Cris confirme esas opciones. |

## 13. Trazabilidad

| Control | Archivo |
| --- | --- |
| Matriz y decoradores de autorización | `app/vetgestion/permisos.py` |
| Validaciones de entrada | `app/vetgestion/forms.py` |
| Aplicación de los controles en las vistas | `app/vetgestion/views.py` |
| Ocultamiento por rol | `app/templates/base.html`, `panel.html`, `agenda.html`, `mascotas.html`, `usuarios.html` |
| Páginas de error | `app/templates/403.html`, `app/templates/500.html` |
| Clave secreta y transporte | `app/vetgestion_project/settings.py` |
| Publicación de `/admin/` | `app/vetgestion_project/urls.py` |
| Privilegios de la base de datos | `bd/04_permisos.sql` |
| Pruebas | `app/vetgestion/tests/test_seguridad.py` |
