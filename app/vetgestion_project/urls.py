"""Rutas raiz del proyecto: incluye la aplicacion VetGestion."""

import os

from django.contrib import admin
from django.urls import include, path

# El panel de administracion de Django queda desactivado salvo que se indique
# DJANGO_ENABLE_ADMIN=True en el entorno. Sigue instalado para que un
# superusuario pueda administrarlo de forma explicita cuando se habilite.
ADMIN_HABILITADO = os.environ.get("DJANGO_ENABLE_ADMIN", "False") == "True"

urlpatterns = []

if ADMIN_HABILITADO:
    urlpatterns.append(path("admin/", admin.site.urls))

urlpatterns.append(path("", include("vetgestion.urls")))