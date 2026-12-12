"""Tabla de rutas de la aplicacion VetGestion."""

from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("entrar/", auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.panel, name="panel"),
    path("actividad/", views.registro_actividad, name="actividad"),
    path("propietarios/", views.propietarios, name="propietarios"),
    path("propietarios/nuevo/", views.propietario_editar, name="propietario_nuevo"),
    path("propietarios/<int:pk>/editar/", views.propietario_editar, name="propietario_editar"),
    path("mascotas/", views.mascotas, name="mascotas"),
    path("mascotas/nueva/", views.mascota_editar, name="mascota_nueva"),
    path("mascotas/<int:pk>/editar/", views.mascota_editar, name="mascota_editar"),
    path("agenda/", views.agenda, name="agenda"),
    path("agenda/nueva/", views.cita_crear, name="cita_nueva"),
    path("agenda/profesional/<int:profesional_id>/nueva/", views.cita_crear, name="cita_nueva_profesional"),
    path("citas/<int:pk>/editar/", views.cita_editar, name="cita_editar"),
    path("citas/<int:pk>/estado/", views.cita_estado, name="cita_estado"),
    path("ficha/<int:pk>/", views.ficha, name="ficha"),
    path("ficha/<int:mascota_id>/atencion/", views.atencion_crear, name="atencion_crear"),
    path("ficha/<int:mascota_id>/vacuna/", views.vacuna_crear, name="vacuna_crear"),
    path("reportes/", views.reportes, name="reportes"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("usuarios/nuevo/", views.usuario_crear, name="usuario_crear"),
]
