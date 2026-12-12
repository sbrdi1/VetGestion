"""Registro de las entidades en el panel de administracion de Django."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Atencion,
    Bitacora,
    Cita,
    EstadoCita,
    Especialidad,
    Especie,
    Mascota,
    Profesional,
    Propietario,
    Rol,
    Usuario,
    Vacuna,
)

admin.site.register(Rol)
admin.site.register(Especialidad)
admin.site.register(Especie)
admin.site.register(EstadoCita)
admin.site.register(Propietario)
admin.site.register(Mascota)
admin.site.register(Profesional)
admin.site.register(Cita)
admin.site.register(Atencion)
admin.site.register(Vacuna)
admin.site.register(Bitacora)

admin.site.register(Usuario, UserAdmin)
admin.site.site_header = "VetGestión · Administración"
admin.site.site_title = "VetGestión"
