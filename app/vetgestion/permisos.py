"""Politica centralizada de roles y privilegios de VetGestion.

Este modulo es la unica fuente de verdad sobre que puede hacer cada rol. Las
vistas se limitan a declarar el recurso que protegen mediante el decorador
`requiere_roles`, y la constante `MATRIZ_PERMISOS` documenta esa misma
decision en las tres columnas del proyecto: administrador, veterinario y
recepcion. Al derivar una de la otra, la documentacion no puede divergir del
comportamiento real del codigo.

La matriz cubre Ver, Crear, Editar, Eliminar y Administrar. Ninguna vista
expone una operacion de borrado, por lo que la columna Eliminar es
uniformemente "No aplica".
"""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

ADMINISTRADOR = "administrador"
VETERINARIO = "veterinario"
RECEPCION = "recepcion"

ROLES = (ADMINISTRADOR, VETERINARIO, RECEPCION)

#: Recursos restringidos a un subconjunto de roles. Todo recurso que no
#: aparezca aqui queda disponible para cualquier usuario autenticado.
PERMISOS_POR_RECURSO = {
    "actividad": frozenset({ADMINISTRADOR}),
    "ficha": frozenset({ADMINISTRADOR, VETERINARIO}),
    "panel_clinico": frozenset({ADMINISTRADOR, VETERINARIO}),
    "atencion": frozenset({ADMINISTRADOR, VETERINARIO}),
    "vacuna": frozenset({ADMINISTRADOR, VETERINARIO}),
    "reporte": frozenset({ADMINISTRADOR}),
    "usuarios": frozenset({ADMINISTRADOR}),
}

#: Todo rol autenticado.
TODOS = frozenset(ROLES)
#: El administrador acumula todas las acciones sobre un recurso.
COMPLETO = "Ver, crear, editar y administrar"
#: Unico recurso con acciones administrativas sobre las cuentas de usuario.
ADMINISTRAR = "Ver y administrar"


def _validar_matriz(filas):
    """Comprueba que cada fila declare las tres columnas de rol del proyecto."""
    for fila in filas:
        faltantes = [rol for rol in ROLES if not str(fila.get(rol, "")).strip()]
        if faltantes:
            raise ValueError(
                f"Fila incompleta en MATRIZ_PERMISOS ({fila.get('recurso')}): "
                f"faltan {', '.join(faltantes)}"
            )


#: Matriz de privilegios documentada. Las tres columnas son
#: administrador, veterinario y recepcion, en ese orden. El campo `recurso_id`
#: enlaza cada fila con su clave en `PERMISOS_POR_RECURSO` para que la
#: documentacion pueda compararse con el comportamiento real en las pruebas.
MATRIZ_PERMISOS = (
    {
        "recurso": "Panel general",
        "recurso_id": "panel",
        "ruta": "/",
        "administrador": "Ver",
        "veterinario": "Ver",
        "recepcion": "Ver",
    },
    {
        "recurso": "Panel · ultimas atenciones y diagnosticos",
        "recurso_id": "panel_clinico",
        "ruta": "/",
        "administrador": "Ver",
        "veterinario": "Ver",
        "recepcion": "No (403)",
    },
    {
        "recurso": "Panel · alertas de vacunas por vencer",
        "recurso_id": "panel_clinico",
        "ruta": "/",
        "administrador": "Ver",
        "veterinario": "Ver",
        "recepcion": "No (403)",
    },
    {
        "recurso": "Bitacora de auditoria",
        "recurso_id": "actividad",
        "ruta": "/actividad/",
        "administrador": "Ver",
        "veterinario": "No (403)",
        "recepcion": "No (403)",
    },
    {
        "recurso": "Propietarios",
        "recurso_id": "propietarios",
        "ruta": "/propietarios/, /propietarios/nuevo/, /propietarios/<pk>/editar/",
        "administrador": COMPLETO,
        "veterinario": COMPLETO,
        "recepcion": COMPLETO,
    },
    {
        "recurso": "Mascotas",
        "recurso_id": "mascotas",
        "ruta": "/mascotas/, /mascotas/nueva/, /mascotas/<pk>/editar/",
        "administrador": COMPLETO,
        "veterinario": COMPLETO,
        "recepcion": COMPLETO,
    },
    {
        "recurso": "Agenda y citas",
        "recurso_id": "agenda",
        "ruta": "/agenda/, /agenda/nueva/, /citas/<pk>/editar/, /citas/<pk>/estado/",
        "administrador": COMPLETO,
        "veterinario": COMPLETO,
        "recepcion": COMPLETO,
    },
    {
        "recurso": "Ficha clinica completa",
        "recurso_id": "ficha",
        "ruta": "/ficha/<pk>/",
        "administrador": "Ver",
        "veterinario": "Ver",
        "recepcion": "No (403)",
    },
    {
        "recurso": "Atenciones clinicas",
        "recurso_id": "atencion",
        "ruta": "/ficha/<mascota_id>/atencion/",
        "administrador": "Crear",
        "veterinario": "Crear",
        "recepcion": "No (403)",
    },
    {
        "recurso": "Vacunas",
        "recurso_id": "vacuna",
        "ruta": "/ficha/<mascota_id>/vacuna/",
        "administrador": "Crear",
        "veterinario": "Crear",
        "recepcion": "No (403)",
    },
    {
        "recurso": "Reportes",
        "recurso_id": "reporte",
        "ruta": "/reportes/",
        "administrador": "Ver",
        "veterinario": "No (403)",
        "recepcion": "No (403)",
    },
    {
        "recurso": "Usuarios y roles",
        "recurso_id": "usuarios",
        "ruta": "/usuarios/",
        "administrador": ADMINISTRAR,
        "veterinario": "No (403)",
        "recepcion": "No (403)",
    },
    {
        "recurso": "Eliminar registros (no implementado)",
        "recurso_id": None,
        "ruta": "-",
        "administrador": "No aplica",
        "veterinario": "No aplica",
        "recepcion": "No aplica",
    },
    {
        "recurso": "Administracion tecnica de Django",
        "recurso_id": None,
        "ruta": "/admin/ (solo con DJANGO_ENABLE_ADMIN)",
        "administrador": "Solo superusuario y con la variable activa",
        "veterinario": "No (403)",
        "recepcion": "No (403)",
    },
)

_validar_matriz(MATRIZ_PERMISOS)


def nombre_rol(usuario):
    """Devuelve el nombre del rol del usuario, o cadena vacia si no tiene."""
    if not usuario.is_authenticated or not usuario.rol_id:
        return ""
    return usuario.rol.nombre


def tiene_rol(usuario, *nombres):
    """Indica si el usuario pertenece al menos a uno de los roles indicados."""
    return nombre_rol(usuario) in nombres


def permitido(usuario, recurso):
    """Indica si el usuario puede operar sobre el recurso indicado."""
    roles = PERMISOS_POR_RECURSO.get(recurso)
    if roles is None:
        return bool(usuario.is_authenticated)
    return nombre_rol(usuario) in roles


def _registrar_denegacion(request, recurso):
    """Deja constancia en la bitacora de un acceso rechazado por rol.

    El detalle solo describe la peticion, nunca datos clinicos ni credenciales.
    """
    from .models import Bitacora

    Bitacora.objects.create(
        usuario=request.user,
        accion="DENEGAR",
        entidad=recurso,
        entidad_id=None,
        detalle=f"{request.method} {request.path} rechazado por rol",
    )


def requiere_roles(*nombres, recurso="operacion"):
    """Exige sesion iniciada y al menos uno de los roles indicados.

    Un usuario no autenticado es redirigido al formulario de ingreso por
    `login_required`. Un usuario autenticado sin el rol recibe 403 Forbidden,
    porque no es un problema de navegacion sino de autorizacion, y el intento
    queda registrado en la bitacora.
    """

    def decorador(vista):
        @login_required
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if not tiene_rol(request.user, *nombres):
                _registrar_denegacion(request, recurso)
                raise PermissionDenied(
                    "El rol activo no tiene permiso para esta operacion."
                )
            return vista(request, *args, **kwargs)

        return envoltura

    return decorador


def requiere_recurso(recurso):
    """Exige los roles declarados en `PERMISOS_POR_RECURSO` para ese recurso.

    Evita que una vista y la matriz documentada se separen: los roles se leen
    de la misma fuente que genera la documentacion.
    """
    return requiere_roles(*sorted(PERMISOS_POR_RECURSO[recurso]), recurso=recurso)