"""Modelos del dominio VetGestión.

Las tablas se crean con los scripts SQL de la carpeta bd/. Cada modelo declara
su db_table para operar sobre el mismo esquema utilizado en la nube.
"""

from datetime import date

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.timezone import localdate


class Rol(models.Model):
    nombre = models.CharField(max_length=30, unique=True)
    descripcion = models.CharField(max_length=120)

    class Meta:
        db_table = "rol"
        verbose_name = "Rol"
        verbose_name_plural = "Roles"

    def __str__(self):
        return self.nombre


class Usuario(AbstractUser):
    telefono = models.CharField(max_length=20, blank=True)
    rol = models.ForeignKey(Rol, on_delete=models.PROTECT)

    class Meta:
        db_table = "usuario"
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def iniciales(self):
        nombres = (self.first_name or self.username)[:1] + (self.last_name or "")[:1]
        return nombres.upper()


class Especialidad(models.Model):
    nombre = models.CharField(max_length=60, unique=True)
    descripcion = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = "especialidad"
        verbose_name = "Especialidad"
        verbose_name_plural = "Especialidades"

    def __str__(self):
        return self.nombre


class Propietario(models.Model):
    nombre = models.CharField(max_length=80)
    apellido = models.CharField(max_length=80)
    rut = models.CharField(max_length=15, unique=True)
    telefono = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    direccion = models.CharField(max_length=200, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "propietario"
        ordering = ["apellido", "nombre"]
        verbose_name = "Propietario"
        verbose_name_plural = "Propietarios"

    def __str__(self):
        return f"{self.nombre} {self.apellido}"


class Especie(models.Model):
    nombre = models.CharField(max_length=40, unique=True)

    class Meta:
        db_table = "especie"
        verbose_name = "Especie"
        verbose_name_plural = "Especies"

    def __str__(self):
        return self.nombre


class Mascota(models.Model):
    SEXOS = [("Macho", "Macho"), ("Hembra", "Hembra"), ("No informado", "No informado")]

    nombre = models.CharField(max_length=80)
    especie = models.ForeignKey(Especie, on_delete=models.PROTECT)
    raza = models.CharField(max_length=60, blank=True)
    fecha_nacimiento = models.DateField(blank=True, null=True)
    sexo = models.CharField(max_length=12, choices=SEXOS, default="No informado")
    color = models.CharField(max_length=40, blank=True)
    microchip = models.CharField(max_length=40, blank=True, null=True, unique=True)
    peso_kg = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    propietario = models.ForeignKey(Propietario, on_delete=models.PROTECT)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "mascota"
        ordering = ["nombre"]
        verbose_name = "Mascota"
        verbose_name_plural = "Mascotas"

    def __str__(self):
        return self.nombre

    @property
    def edad_legible(self):
        if not self.fecha_nacimiento:
            return "Sin fecha de nacimiento"
        meses = (localdate().year - self.fecha_nacimiento.year) * 12 + (
            localdate().month - self.fecha_nacimiento.month
        )
        if meses < 12:
            return f"{meses} meses"
        return f"{meses // 12} años"


class EstadoCita(models.Model):
    nombre = models.CharField(max_length=30, unique=True)
    color = models.CharField(max_length=20, default="secondary")

    class Meta:
        db_table = "estado_cita"
        verbose_name = "Estado de cita"
        verbose_name_plural = "Estados de cita"

    def __str__(self):
        return self.nombre


class Profesional(models.Model):
    usuario = models.OneToOneField(
        Usuario, on_delete=models.SET_NULL, blank=True, null=True, related_name="perfil_profesional"
    )
    nombre = models.CharField(max_length=80)
    apellido = models.CharField(max_length=80)
    especialidad = models.ForeignKey(
        Especialidad, on_delete=models.SET_NULL, blank=True, null=True
    )
    telefono = models.CharField(max_length=20, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "profesional"
        ordering = ["apellido", "nombre"]
        verbose_name = "Profesional"
        verbose_name_plural = "Profesionales"

    def __str__(self):
        return f"{self.nombre} {self.apellido}"


class Cita(models.Model):
    mascota = models.ForeignKey(Mascota, on_delete=models.PROTECT)
    profesional = models.ForeignKey(Profesional, on_delete=models.PROTECT)
    fecha = models.DateField()
    hora = models.TimeField()
    duracion_min = models.PositiveSmallIntegerField(default=30)
    motivo = models.CharField(max_length=160)
    estado = models.ForeignKey(EstadoCita, on_delete=models.PROTECT)
    observaciones = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cita"
        ordering = ["-fecha", "-hora"]
        verbose_name = "Cita"
        verbose_name_plural = "Citas"

    def __str__(self):
        return f"{self.mascota} · {self.fecha} {self.hora:%H:%M}"


class Atencion(models.Model):
    mascota = models.ForeignKey(Mascota, on_delete=models.PROTECT)
    profesional = models.ForeignKey(Profesional, on_delete=models.PROTECT)
    cita = models.ForeignKey(
        Cita, on_delete=models.SET_NULL, blank=True, null=True, related_name="atenciones"
    )
    fecha = models.DateField(default=localdate)
    diagnostico = models.CharField(max_length=200)
    tratamiento = models.TextField(blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        db_table = "atencion"
        ordering = ["-fecha"]
        verbose_name = "Atencion clinica"
        verbose_name_plural = "Atenciones clinicas"

    def __str__(self):
        return f"{self.mascota} · {self.fecha}"


class Vacuna(models.Model):
    mascota = models.ForeignKey(Mascota, on_delete=models.PROTECT)
    profesional = models.ForeignKey(Profesional, on_delete=models.PROTECT)
    nombre = models.CharField(max_length=80)
    fecha_aplicacion = models.DateField(default=localdate)
    proxima_dosis = models.DateField(blank=True, null=True)
    lote = models.CharField(max_length=40, blank=True)

    class Meta:
        db_table = "vacuna"
        ordering = ["-fecha_aplicacion"]
        verbose_name = "Vacuna"
        verbose_name_plural = "Vacunas"

    def __str__(self):
        return f"{self.nombre} · {self.mascota}"


class Bitacora(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.SET_NULL, blank=True, null=True)
    accion = models.CharField(max_length=40)
    entidad = models.CharField(max_length=40)
    entidad_id = models.IntegerField(blank=True, null=True)
    detalle = models.CharField(max_length=300, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "bitacora"
        ordering = ["-fecha"]
        verbose_name = "Registro de auditoria"
        verbose_name_plural = "Registros de auditoria"
