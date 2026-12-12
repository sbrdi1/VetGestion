"""Vistas de VetGestion: panel, registro, agenda, ficha clinica y reportes.

La autorizacion por rol vive en `permisos.py`. Cada vista declara el recurso
que protege mediante el decorador `requiere_recurso`, que redirige al ingreso
a quien no tiene sesion y responde 403 a quien tiene sesion pero no el rol.
Las vistas que el proyecto deja abiertas a cualquier rol autenticado siguen
usando `@login_required`.

Los identificadores de negocio nunca se toman del cuerpo del formulario: la
mascota proviene siempre de la URL y el profesional de la sesion, salvo que
el administrador elija explicitamente.
"""

from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, connection, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.formats import date_format
from django.urls import reverse
from django.utils.timezone import localdate

from . import permisos, servicios
from .forms import AtencionForm, CitaForm, MascotaForm, PropietarioForm, UsuarioCrearForm, VacunaForm
from .models import Atencion, Bitacora, Cita, EstadoCita, Mascota, Profesional, Propietario, Rol, Usuario, Vacuna

MENSAJE_GENERICO = "No se pudo guardar el registro. Verifique los datos e intente nuevamente."


def _bitacora(usuario, accion, entidad, entidad_id, detalle):
    """Registra una operacion sensible sin copiar informacion clinica."""
    Bitacora.objects.create(
        usuario=usuario, accion=accion, entidad=entidad, entidad_id=entidad_id, detalle=detalle[:300]
    )


def _marcar_usuario_sql(usuario_id):
    """Fija `vetgestion.usuario_id` para que el disparador atribuya el cambio.

    Debe ejecutarse dentro de la misma transaccion que la escritura, porque
    `set_config(..., TRUE)` es local a la transaccion.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('vetgestion.usuario_id', %s, TRUE)", [str(usuario_id)])


def _profesional_de_sesion(usuario):
    """Devuelve el perfil profesional del usuario, o None si no lo tiene."""
    return getattr(usuario, "perfil_profesional", None)


def _entero_seguro(valor):
    """Convierte a entero devolviendo None en lugar de propagar la excepcion."""
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------- acceso
@login_required
def panel(request):
    hoy = localdate()
    resumen = servicios.resumen_clinica(hoy - timedelta(days=30), hoy + timedelta(days=30))
    citas_hoy = Cita.objects.filter(fecha=hoy).select_related("mascota", "profesional", "estado")
    if permisos.permitido(request.user, "panel_clinico"):
        pendientes = servicios.vacunas_por_vencer(30)[:6]
        ultimas = Atencion.objects.select_related("mascota", "profesional").order_by("-fecha")[:5]
    else:
        # Recepcion no consulta datos clinicos: la vista ni siquiera los pide.
        pendientes = []
        ultimas = []
    return render(
        request,
        "panel.html",
        {
            "resumen": resumen,
            "citas_hoy": citas_hoy,
            "pendientes": pendientes,
            "ultimas_atenciones": ultimas,
            "hoy": hoy,
            "hoy_texto": f"{date_format(hoy, 'l')} {hoy.day} de {date_format(hoy, 'F')} de {hoy.year}",
        },
    )


@permisos.requiere_recurso("actividad")
def registro_actividad(request):
    registros = Bitacora.objects.select_related("usuario")[:40]
    return render(request, "actividad.html", {"registros": registros})


# ----------------------------------------------------------------- propietarios
@login_required
def propietarios(request):
    lista = Propietario.objects.annotate(total_mascotas=Count("mascota", filter=Q(mascota__activo=True)))
    busqueda = request.GET.get("q", "").strip()
    if busqueda:
        lista = lista.filter(
            Q(nombre__icontains=busqueda)
            | Q(apellido__icontains=busqueda)
            | Q(rut__icontains=busqueda)
            | Q(telefono__icontains=busqueda)
        )
    return render(request, "propietarios.html", {"propietarios": lista, "q": busqueda})


@login_required
def propietario_editar(request, pk=None):
    instancia = get_object_or_404(Propietario, pk=pk) if pk else None
    form = PropietarioForm(request.POST or None, instance=instancia)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                propietario = form.save()
        except IntegrityError:
            form.add_error(None, MENSAJE_GENERICO)
            return render(request, "propietario_form.html", {"form": form, "editando": bool(pk)})
        _bitacora(request.user, "ACTUALIZAR" if pk else "CREAR", "propietario", propietario.id, propietario.nombre)
        messages.success(request, "Propietario registrado correctamente" if not pk else "Propietario actualizado")
        return redirect("propietarios")
    return render(request, "propietario_form.html", {"form": form, "editando": bool(pk)})


# -------------------------------------------------------------------- mascotas
@login_required
def mascotas(request):
    resultados = servicios.buscar_mascotas(request.GET.get("q", ""))
    lista = Mascota.objects.select_related("especie", "propietario")
    if request.GET.get("propietario"):
        lista = lista.filter(propietario_id=_entero_seguro(request.GET["propietario"]) or -1)
    return render(
        request,
        "mascotas.html",
        {"mascotas": lista, "resultados": resultados, "q": request.GET.get("q", "")},
    )


@login_required
def mascota_editar(request, pk=None):
    instancia = get_object_or_404(Mascota, pk=pk) if pk else None
    form = MascotaForm(request.POST or None, instance=instancia)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                mascota = form.save()
        except IntegrityError:
            form.add_error(None, MENSAJE_GENERICO)
            return render(request, "mascota_form.html", {"form": form, "editando": bool(pk)})
        _bitacora(request.user, "ACTUALIZAR" if pk else "CREAR", "mascota", mascota.id, mascota.nombre)
        messages.success(request, "Mascota registrada" if not pk else "Ficha actualizada")
        return redirect("mascotas")
    return render(request, "mascota_form.html", {"form": form, "editando": bool(pk)})


# ----------------------------------------------------------------------- agenda
@login_required
def agenda(request):
    fecha = localdate()
    if request.GET.get("fecha"):
        try:
            fecha = date.fromisoformat(request.GET["fecha"])
        except ValueError:
            fecha = localdate()
    citas = Cita.objects.filter(fecha=fecha).select_related("mascota", "profesional", "estado")
    profesional_id = _entero_seguro(request.GET.get("profesional"))
    if profesional_id:
        citas = citas.filter(profesional_id=profesional_id)
    semana = [
        cita
        for cita in Cita.objects.filter(
            fecha__range=[fecha - timedelta(days=fecha.weekday()), fecha + timedelta(days=6 - fecha.weekday())]
        ).select_related("mascota", "estado")
    ]
    return render(
        request,
        "agenda.html",
        {
            "fecha": fecha,
            "dia_anterior": fecha - timedelta(days=1),
            "dia_siguiente": fecha + timedelta(days=1),
            "fin_semana": fecha + timedelta(days=6 - fecha.weekday()),
            "citas": citas,
            "semana": semana,
            "dia_semana": date_format(fecha, "l"),
            "profesionales": Profesional.objects.filter(activo=True),
            "profesional_seleccionado": str(profesional_id) if profesional_id else "",
        },
    )


@login_required
def cita_crear(request, profesional_id=None):
    profesional = get_object_or_404(Profesional, pk=profesional_id) if profesional_id else None
    fecha = localdate()
    hora = None
    if profesional and request.GET.get("fecha"):
        try:
            fecha = date.fromisoformat(request.GET["fecha"])
        except ValueError:
            fecha = localdate()
        libres = servicios.disponibilidad_profesional(profesional.id, fecha)
        hora = libres[0] if libres else None
    inicial = {"fecha": fecha, "hora": hora, "duracion_min": 30}
    if profesional:
        inicial["profesional"] = profesional
    form = CitaForm(request.POST or None, initial=inicial)
    if request.method == "POST" and form.is_valid():
        datos = form.cleaned_data
        try:
            cita_id = servicios.registrar_cita(
                datos["mascota"].id,
                datos["profesional"].id,
                datos["fecha"],
                datos["hora"],
                datos["motivo"],
                datos["duracion_min"],
                usuario_id=request.user.id,
            )
        except servicios.ErrorNegocio as error:
            messages.error(request, str(error))
            form.add_error("hora", str(error))
        else:
            # El alta ya queda auditada por el disparador trg_bitacora_cita,
            # que ademas conoce al usuario gracias a la sesion SQL establecida
            # en servicios.registrar_cita. No se duplica el registro aqui.
            messages.success(request, "Cita agendada correctamente")
            return redirect(f"{reverse('agenda')}?fecha={datos['fecha'].isoformat()}")
    return render(request, "cita_form.html", {"form": form, "profesional": profesional})


@login_required
def cita_editar(request, pk):
    cita = get_object_or_404(Cita, pk=pk)
    form = CitaForm(request.POST or None, instance=cita)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                _marcar_usuario_sql(request.user.id)
                form.save()
        except IntegrityError:
            form.add_error(None, "No se pudo actualizar la cita. Revise la hora y la duracion.")
            return render(request, "cita_form.html", {"form": form, "cita": cita, "editando": True})
        messages.success(request, "Cita actualizada")
        return redirect(f"{reverse('agenda')}?fecha={cita.fecha.isoformat()}")
    return render(request, "cita_form.html", {"form": form, "cita": cita, "editando": True})


@login_required
def cita_estado(request, pk):
    cita = get_object_or_404(Cita, pk=pk)
    if request.method == "POST":
        estado_id = _entero_seguro(request.POST.get("estado_id"))
        if estado_id is None:
            messages.error(request, "Debe indicar un estado valido")
            return redirect("agenda")
        estado = get_object_or_404(EstadoCita, pk=estado_id)
        if estado.nombre == "Cancelada" and request.POST.get("confirmar") != "si":
            return render(request, "cita_confirmar_cancelacion.html", {
                "cita": cita, "estado": estado,
                "observaciones": request.POST.get("observaciones", ""),
            })
        try:
            with transaction.atomic():
                _marcar_usuario_sql(request.user.id)
                cita.estado = estado
                if request.POST.get("observaciones"):
                    cita.observaciones = request.POST["observaciones"]
                cita.save()
        except IntegrityError:
            messages.error(request, "No se pudo actualizar el estado de la cita")
            return redirect("agenda")
        messages.success(request, f"Cita marcada como {estado.nombre.lower()}")
    return redirect(f"{reverse('agenda')}?fecha={cita.fecha.isoformat()}")


# ------------------------------------------------------------------ ficha clinica
@permisos.requiere_recurso("ficha")
def ficha(request, pk):
    mascota = get_object_or_404(Mascota, pk=pk)
    historial = servicios.historial_mascota(mascota.id)
    atenciones = Atencion.objects.filter(mascota=mascota).select_related("profesional")
    vacunas = Vacuna.objects.filter(mascota=mascota).select_related("profesional")
    citas = Cita.objects.filter(mascota=mascota).select_related("estado", "profesional")
    return render(
        request,
        "ficha.html",
        {
            "mascota": mascota,
            "historial": historial,
            "atenciones": atenciones,
            "vacunas": vacunas,
            "citas": citas,
        },
    )


@permisos.requiere_recurso("atencion")
def atencion_crear(request, mascota_id):
    mascota = get_object_or_404(Mascota, pk=mascota_id)
    profesional = _profesional_de_sesion(request.user)
    inicial = {"fecha": localdate()}
    if profesional:
        inicial["profesional"] = profesional
    form = AtencionForm(request.POST or None, initial=inicial, mascota=mascota)
    if profesional:
        # El veterinario queda ligado a su propio perfil; el administrador
        # mantiene el selector para registrar atenciones a nombre de otro.
        form.fields.pop("profesional", None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                atencion = form.save(commit=False)
                atencion.mascota = mascota
                if profesional is not None:
                    atencion.profesional = profesional
                atencion.save()
        except IntegrityError:
            form.add_error(None, "No se pudo registrar la atencion. Verifique los datos e intente nuevamente.")
            return render(request, "atencion_form.html", {"form": form, "mascota": mascota})
        _bitacora(request.user, "CREAR", "atencion", atencion.id, f"Mascota {mascota.id}")
        messages.success(request, "Atencion registrada")
        return redirect("ficha", pk=mascota_id)
    return render(request, "atencion_form.html", {"form": form, "mascota": mascota})


@permisos.requiere_recurso("vacuna")
def vacuna_crear(request, mascota_id):
    mascota = get_object_or_404(Mascota, pk=mascota_id)
    profesional = _profesional_de_sesion(request.user)
    inicial = {"fecha_aplicacion": localdate()}
    if profesional:
        inicial["profesional"] = profesional
    form = VacunaForm(request.POST or None, initial=inicial, mascota=mascota)
    if profesional:
        form.fields.pop("profesional", None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                vacuna = form.save(commit=False)
                vacuna.mascota = mascota
                if profesional is not None:
                    vacuna.profesional = profesional
                vacuna.save()
        except IntegrityError:
            form.add_error(None, "No se pudo registrar la vacuna. Verifique los datos e intente nuevamente.")
            return render(request, "vacuna_form.html", {"form": form, "mascota": mascota})
        _bitacora(request.user, "CREAR", "vacuna", vacuna.id, f"Mascota {mascota.id}")
        messages.success(request, "Vacuna registrada")
        return redirect("ficha", pk=mascota_id)
    return render(request, "vacuna_form.html", {"form": form, "mascota": mascota})


# --------------------------------------------------------------------- reportes
@permisos.requiere_recurso("reporte")
def reportes(request):
    desde = request.GET.get("desde")
    hasta = request.GET.get("hasta")
    try:
        fecha_inicio = date.fromisoformat(desde) if desde else None
        fecha_fin = date.fromisoformat(hasta) if hasta else None
    except ValueError:
        fecha_inicio = fecha_fin = None
        messages.error(request, "Indique fechas válidas para el reporte")
    if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
        messages.error(request, "La fecha inicial no puede ser posterior a la final")
        fecha_inicio = fecha_fin = None
    resumen = servicios.resumen_clinica(fecha_inicio, fecha_fin)
    por_estado = Cita.objects.values("estado__nombre", "estado__color").annotate(total=Count("id")).order_by()
    por_profesional = (
        Atencion.objects.values("profesional__nombre", "profesional__apellido")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    por_especie = Mascota.objects.values("especie__nombre").annotate(total=Count("id")).order_by("-total")
    if fecha_inicio:
        por_estado = por_estado.filter(fecha__gte=fecha_inicio)
        por_profesional = por_profesional.filter(fecha__gte=fecha_inicio)
    if fecha_fin:
        por_estado = por_estado.filter(fecha__lte=fecha_fin)
        por_profesional = por_profesional.filter(fecha__lte=fecha_fin)
    return render(
        request,
        "reportes.html",
        {
            "resumen": resumen,
            "por_estado": por_estado,
            "por_profesional": por_profesional[:6],
            "por_especie": por_especie,
            "desde": desde,
            "hasta": hasta,
        },
    )


# ------------------------------------------------------------------------ admin
@permisos.requiere_recurso("usuarios")
def usuario_crear(request):
    form = UsuarioCrearForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                usuario = form.save()
                if usuario.rol.nombre == "veterinario":
                    Profesional.objects.create(usuario=usuario, nombre=usuario.first_name or usuario.username,
                                               apellido=usuario.last_name, telefono=usuario.telefono)
                _bitacora(request.user, "CREAR", "usuario", usuario.id, "Alta de cuenta por administración")
        except IntegrityError:
            form.add_error(None, MENSAJE_GENERICO)
        else:
            messages.success(request, "Usuario creado correctamente")
            return redirect("usuarios")
    return render(request, "usuario_form.html", {"form": form})


@permisos.requiere_recurso("usuarios")
def usuarios(request):
    if request.method == "POST":
        objetivo_id = _entero_seguro(request.POST.get("usuario_id"))
        if objetivo_id is None:
            messages.error(request, "Debe indicar el usuario a modificar")
            return redirect("usuarios")
        if objetivo_id == request.user.id:
            # Evita que el administrador se quede sin acceso o se autoconfigure.
            messages.error(request, "No puede cambiar su propio rol ni desactivar su cuenta")
            return redirect("usuarios")
        usuario = get_object_or_404(Usuario, pk=objetivo_id)
        rol_seleccionado = Rol.objects.filter(pk=_entero_seguro(request.POST.get("rol_id"))).first()
        if rol_seleccionado:
            usuario.rol = rol_seleccionado
        usuario.is_active = request.POST.get("activo") == "on"
        try:
            with transaction.atomic():
                usuario.save()
                if usuario.rol.nombre == "veterinario":
                    Profesional.objects.get_or_create(usuario=usuario, defaults={
                        "nombre": usuario.first_name or usuario.username, "apellido": usuario.last_name,
                        "telefono": usuario.telefono,
                    })
        except IntegrityError:
            messages.error(request, "No se pudo actualizar el usuario")
            return redirect("usuarios")
        _bitacora(request.user, "MODIFICAR", "usuario", usuario.id, f"Rol: {usuario.rol.nombre}")
        messages.success(request, f"Permisos de {usuario.username} actualizados")
    return render(
        request,
        "usuarios.html",
        {"usuarios": Usuario.objects.select_related("rol"), "roles": Rol.objects.all()},
    )
