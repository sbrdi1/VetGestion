"""Formularios de entrada de datos con validacion en el lado del servidor."""

import re
from datetime import date, datetime, timedelta

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils.timezone import localdate

from .models import Atencion, Cita, Mascota, Propietario, Usuario, Vacuna

# Estados que la base de datos no considera como ocupacion real del agenda.
# Se replican aqui para reproducir exactamente la regla de sp_registrar_cita.
ESTADOS_LIBRES = ("Cancelada", "No asistió", "No asistio")

PATRON_TELEFONO = re.compile(r"^\+?[0-9]{8,15}$")
PATRON_MICROCHIP = re.compile(r"^[A-Z0-9-]{4,40}$")


def digito_verificador_esperado(cuerpo):
    """Calcula el digito verificador de un RUT chileno mediante modulo 11."""
    total = 0
    for indice, digito in enumerate(reversed(cuerpo)):
        total += int(digito) * (2 + indice % 6)
    resto = 11 - (total % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


class EstiloFormulario(forms.ModelForm):
    """Agrega clases de Bootstrap a los campos de los formularios.

    Si se entrega ``mascota`` la mascota pasa a estar fijada por la URL: el
    campo se retira del formulario para que el navegador no pueda elegir
    otra, y las fechas escritas sobre otro registro se rechazan.
    """

    def __init__(self, *args, **kwargs):
        mascota_url = kwargs.pop("mascota", None)
        self.mascota_url = mascota_url
        super().__init__(*args, **kwargs)
        if mascota_url is not None:
            self.fields.pop("mascota", None)
            if "cita" in self.fields:
                self.fields["cita"].queryset = Cita.objects.filter(
                    mascota=mascota_url
                ).order_by("-fecha", "-hora")
        for campo in self.fields.values():
            clase = campo.widget.attrs.get("class", "")
            campo.widget.attrs["class"] = (clase + " form-control").strip()


class PropietarioForm(EstiloFormulario):
    class Meta:
        model = Propietario
        fields = ["nombre", "apellido", "rut", "telefono", "email", "direccion"]
        widgets = {
            "nombre": forms.TextInput(attrs={"placeholder": "Nombre"}),
            "apellido": forms.TextInput(attrs={"placeholder": "Apellido"}),
            "rut": forms.TextInput(attrs={"placeholder": "9.876.543-0"}),
            "telefono": forms.TextInput(attrs={"placeholder": "+56912345678"}),
            "email": forms.EmailInput(attrs={"placeholder": "correo@dominio.cl"}),
            "direccion": forms.TextInput(attrs={"placeholder": "Calle, numero, comuna"}),
        }

    def clean_rut(self):
        rut = self.cleaned_data["rut"].replace(".", "").replace(" ", "").upper()
        cuerpo, _, verificador = rut.rpartition("-")
        if not cuerpo.isdigit() or not verificador:
            raise forms.ValidationError("El RUT debe tener el formato 9.876.543-0")
        if not 1 <= len(cuerpo) <= 8 or len(verificador) != 1 or verificador not in "0123456789K":
            raise forms.ValidationError("El RUT debe tener el formato 9.876.543-0")
        if verificador != digito_verificador_esperado(cuerpo):
            raise forms.ValidationError(
                "El digito verificador del RUT no corresponde a los numeros escritos"
            )
        return rut

    def clean_telefono(self):
        telefono = self.cleaned_data["telefono"].replace(" ", "").replace("-", "")
        if not PATRON_TELEFONO.match(telefono):
            raise forms.ValidationError(
                "El telefono debe tener entre 8 y 15 digitos, con prefijo opcional"
            )
        return telefono


class UsuarioCrearForm(UserCreationForm):
    """Alta administrativa con hash Django y validadores de contraseña."""

    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ("username", "first_name", "last_name", "email", "telefono", "rol")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Limites del esquema SQL original, que pueden ser menores a AbstractUser.
        for nombre, maximo in (("username", 60), ("first_name", 80), ("last_name", 80), ("email", 120)):
            self.fields[nombre].max_length = maximo
            self.fields[nombre].widget.attrs["maxlength"] = maximo
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "form-control"

    def clean(self):
        datos = super().clean()
        for nombre, maximo in (("username", 60), ("first_name", 80), ("last_name", 80), ("email", 120)):
            if len(datos.get(nombre) or "") > maximo:
                self.add_error(nombre, f"El máximo es de {maximo} caracteres")
        return datos


class MascotaForm(EstiloFormulario):
    class Meta:
        model = Mascota
        fields = [
            "nombre",
            "especie",
            "raza",
            "fecha_nacimiento",
            "sexo",
            "color",
            "microchip",
            "peso_kg",
            "propietario",
        ]
        widgets = {
            "nombre": forms.TextInput(attrs={"placeholder": "Nombre de la mascota"}),
            "raza": forms.TextInput(attrs={"placeholder": "Raza"}),
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "color": forms.TextInput(attrs={"placeholder": "Color predominante"}),
            "microchip": forms.TextInput(attrs={"placeholder": "Codigo de microchip (opcional)"}),
            "peso_kg": forms.NumberInput(attrs={"step": "0.01", "placeholder": "0.00"}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        if not nombre:
            raise forms.ValidationError("El nombre de la mascota es obligatorio")
        return nombre

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data.get("fecha_nacimiento")
        if fecha and fecha > localdate():
            raise forms.ValidationError("La fecha de nacimiento no puede ser futura")
        return fecha

    def clean_peso_kg(self):
        peso = self.cleaned_data.get("peso_kg")
        if peso is not None and peso <= 0:
            raise forms.ValidationError("El peso debe ser mayor que cero")
        return peso

    def clean_microchip(self):
        microchip = (self.cleaned_data.get("microchip") or "").strip().upper()
        if not microchip:
            # La columna es unica: guardar cadena vacia haria fallar el alta
            # de la segunda mascota sin microchip.
            return None
        if not PATRON_MICROCHIP.match(microchip):
            raise forms.ValidationError(
                "El microchip solo admite letras, digitos y guiones"
            )
        return microchip


class CitaForm(EstiloFormulario):
    class Meta:
        model = Cita
        fields = ["mascota", "profesional", "fecha", "hora", "duracion_min", "motivo", "observaciones"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "hora": forms.TimeInput(attrs={"type": "time", "step": "300"}),
            "duracion_min": forms.NumberInput(attrs={"min": "10", "max": "240", "step": "5"}),
            "motivo": forms.TextInput(attrs={"placeholder": "Motivo de la atencion"}),
            "observaciones": forms.Textarea(attrs={"rows": 2, "placeholder": "Observaciones (opcional)"}),
        }

    def clean_motivo(self):
        motivo = self.cleaned_data["motivo"].strip()
        if len(motivo) < 5:
            raise forms.ValidationError("Describa el motivo de la atencion")
        return motivo

    def clean_duracion_min(self):
        duracion = self.cleaned_data["duracion_min"]
        if not 10 <= duracion <= 240:
            raise forms.ValidationError("La duracion debe estar entre 10 y 240 minutos")
        return duracion

    def clean(self):
        datos = super().clean()
        fecha = datos.get("fecha")
        hora = datos.get("hora")
        duracion = datos.get("duracion_min")
        profesional = datos.get("profesional")
        editando = bool(self.instance and self.instance.pk)

        if fecha:
            if not editando and fecha < localdate():
                self.add_error("fecha", "No se pueden agendar citas en fechas pasadas")
            elif editando and fecha < localdate() and fecha != self.instance.fecha:
                self.add_error("fecha", "No se puede mover una cita a una fecha pasada")

        # El alta pasa por sp_registrar_cita, que ya rechaza el solapamiento en
        # la base de datos. Aqui se reproduce la misma regla para la edicion,
        # que se resuelve por el ORM y no invoca el procedimiento.
        if editando and fecha and hora and duracion and profesional:
            inicio = datetime.combine(fecha, hora)
            fin = inicio + timedelta(minutes=duracion)
            otras = (
                Cita.objects.filter(profesional=profesional, fecha=fecha)
                .exclude(pk=self.instance.pk)
                .exclude(estado__nombre__in=ESTADOS_LIBRES)
            )
            for otra in otras:
                otro_inicio = datetime.combine(otra.fecha, otra.hora)
                otro_fin = otro_inicio + timedelta(minutes=otra.duracion_min)
                if inicio < otro_fin and otro_inicio < fin:
                    self.add_error(
                        "hora", "El profesional ya tiene una cita en ese horario"
                    )
                    break
        return datos


class AtencionForm(EstiloFormulario):
    class Meta:
        model = Atencion
        fields = ["mascota", "profesional", "cita", "fecha", "diagnostico", "tratamiento", "observaciones"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "diagnostico": forms.TextInput(attrs={"placeholder": "Diagnostico obligatorio"}),
            "tratamiento": forms.Textarea(attrs={"rows": 3, "placeholder": "Tratamiento aplicada"}),
            "observaciones": forms.Textarea(attrs={"rows": 2, "placeholder": "Indicaciones para el propietario"}),
        }

    def clean_diagnostico(self):
        diagnostico = self.cleaned_data["diagnostico"].strip()
        if len(diagnostico) < 5:
            raise forms.ValidationError("El diagnostico es obligatorio")
        return diagnostico

    def clean(self):
        datos = super().clean()
        fecha = datos.get("fecha")
        if fecha and fecha > localdate():
            self.add_error("fecha", "No se pueden registrar atenciones con fecha futura")
        cita = datos.get("cita")
        if cita and self.mascota_url is not None:
            if cita.mascota_id != self.mascota_url.pk:
                self.add_error("cita", "La cita seleccionada pertenece a otra mascota")
        return datos


class VacunaForm(EstiloFormulario):
    class Meta:
        model = Vacuna
        fields = ["mascota", "profesional", "nombre", "fecha_aplicacion", "proxima_dosis", "lote"]
        widgets = {
            "nombre": forms.TextInput(attrs={"placeholder": "Nombre de la vacuna"}),
            "fecha_aplicacion": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "proxima_dosis": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "lote": forms.TextInput(attrs={"placeholder": "Lote del laboratorio"}),
        }

    def clean(self):
        datos = super().clean()
        aplicacion = datos.get("fecha_aplicacion")
        proxima = datos.get("proxima_dosis")
        if aplicacion and aplicacion > localdate():
            self.add_error(
                "fecha_aplicacion", "No se pueden registrar aplicaciones con fecha futura"
            )
        if aplicacion and proxima and proxima < aplicacion:
            self.add_error("proxima_dosis", "La proxima dosis no puede ser anterior a la aplicacion")
        return datos
