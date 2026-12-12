"""Datos comunes disponibles en todas las plantillas."""

from django.conf import settings
from .models import EstadoCita, Profesional


def datos_comunes(request):
    usuario = request.user
    es_autenticado = usuario.is_authenticated
    return {
        "mostrar_demo": settings.DEBUG,
        "rol_actual": usuario.rol.nombre if es_autenticado and usuario.rol_id else "",
        "es_admin": es_autenticado and usuario.rol_id and usuario.rol.nombre == "administrador",
        "es_veterinario": es_autenticado and usuario.rol_id and usuario.rol.nombre == "veterinario",
        "es_recepcion": es_autenticado and usuario.rol_id and usuario.rol.nombre == "recepcion",
        "profesionales": Profesional.objects.filter(activo=True) if es_autenticado else [],
        "estados": EstadoCita.objects.all() if es_autenticado else [],
    }
