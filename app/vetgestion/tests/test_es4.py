"""Regresiones ES4 y criterios de aceptación con datos controlados."""
from datetime import date, timedelta
from unittest.mock import patch
from django.db import connection
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from vetgestion import servicios
from vetgestion.forms import AtencionForm, MascotaForm, PropietarioForm, digito_verificador_esperado
from vetgestion.models import Atencion, Bitacora, Cita, EstadoCita, Mascota, Profesional, Propietario, Rol, Usuario, Vacuna


class RutModuloOnce(SimpleTestCase):
    def test_vectores_independientes(self):
        for cuerpo, dv in (("12345678", "5"), ("9876543", "3"), ("6", "K"), ("14", "0")):
            with self.subTest(cuerpo=cuerpo):
                self.assertEqual(digito_verificador_esperado(cuerpo), dv)


class AceptacionES4(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.get(username="admin")
        self.client.force_login(self.admin)
        self.mascota = Mascota.objects.get(nombre="Luna")
        self.profesional = Profesional.objects.first()
        self.futura = date.today() + timedelta(days=90)

    def datos_cita(self):
        return dict(mascota=self.mascota.pk, profesional=self.profesional.pk, fecha=self.futura.isoformat(),
                    hora="13:00", duracion_min=30, motivo="Control de aceptación ES4")

    def test_hu01_ca3_logout_bloquea_acceso(self):
        self.client.post(reverse("logout"))
        self.assertRedirects(self.client.get(reverse("panel")), reverse("login") + "?next=/")

    def test_hu02_ca1_campos_obligatorios(self):
        form = PropietarioForm(dict(nombre="", apellido="Prueba", rut="9876543-3", telefono=""))
        self.assertFalse(form.is_valid())
        self.assertTrue({"nombre", "telefono"} <= set(form.errors))

    def test_hu02_ca2_correo_y_telefono_invalidos(self):
        form = PropietarioForm(dict(nombre="Prueba", apellido="ES4", rut="9876543-3", telefono="abc", email="sin-arroba"))
        self.assertFalse(form.is_valid())
        self.assertTrue({"email", "telefono"} <= set(form.errors))

    def test_hu02_ca3_actualiza_y_consulta(self):
        p = Propietario.objects.first()
        response = self.client.post(reverse("propietario_editar", args=[p.pk]),
                                    dict(nombre="Nombre actualizado ES4", apellido=p.apellido, rut=p.rut, telefono=p.telefono), follow=True)
        self.assertContains(response, "Nombre actualizado ES4")
        p.refresh_from_db()
        self.assertEqual(p.nombre, "Nombre actualizado ES4")

    def test_hu03_ca1_rechaza_propietario_inexistente(self):
        form = MascotaForm(dict(nombre="Paciente", especie=1, sexo="Macho", propietario=999999))
        self.assertFalse(form.is_valid())
        self.assertIn("propietario", form.errors)

    def test_hu03_ca2_campos_obligatorios(self):
        form = MascotaForm({})
        self.assertFalse(form.is_valid())
        self.assertTrue({"nombre", "especie", "propietario"} <= set(form.errors))

    def test_hu03_ca3_edicion_conserva_historial(self):
        atenciones = list(self.mascota.atencion_set.values_list("pk", flat=True))
        vacunas = list(self.mascota.vacuna_set.values_list("pk", flat=True))
        self.assertTrue(atenciones and vacunas)
        response = self.client.post(reverse("mascota_editar", args=[self.mascota.pk]), dict(
            nombre="Luna editada", especie=self.mascota.especie_id, propietario=self.mascota.propietario_id, sexo=self.mascota.sexo))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(list(self.mascota.atencion_set.values_list("pk", flat=True)), atenciones)
        self.assertEqual(list(self.mascota.vacuna_set.values_list("pk", flat=True)), vacunas)

    def test_hu04_ca1_busqueda_nombre_propietario_microchip(self):
        for query in ("Luna", self.mascota.propietario.apellido, self.mascota.microchip):
            with self.subTest(query=query):
                self.assertIn(self.mascota.pk, [r["mascota_id"] for r in servicios.buscar_mascotas(query)])

    def test_hu04_ca3_enlace_resultado_abre_ficha(self):
        url = reverse("ficha", args=[self.mascota.pk])
        self.assertContains(self.client.get(reverse("mascotas"), {"q": "Luna"}), url)
        self.assertContains(self.client.get(url), "Luna")

    def test_hu05_ca1_rechaza_campos_faltantes(self):
        n = Cita.objects.count()
        response = self.client.post(reverse("cita_nueva"), {"motivo": "Control"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue({"mascota", "profesional", "fecha", "hora"} <= set(response.context["form"].errors))
        self.assertEqual(Cita.objects.count(), n)

    def test_hu05_ca3_cita_futura_visible_inmediatamente(self):
        response = self.client.post(reverse("cita_nueva"), self.datos_cita(), follow=True)
        self.assertEqual(response.redirect_chain[0][0], reverse("agenda") + "?fecha=" + self.futura.isoformat())
        self.assertContains(response, "Control de aceptación ES4")

    def test_hu06_ca1_reagenda_y_libera_bloque_anterior(self):
        self.client.post(reverse("cita_nueva"), self.datos_cita())
        cita = Cita.objects.get(fecha=self.futura, motivo=self.datos_cita()["motivo"])
        datos = dict(self.datos_cita(), hora="14:00")
        response = self.client.post(reverse("cita_editar", args=[cita.pk]), datos, follow=True)
        self.assertContains(response, "14:00")
        self.assertIn(__import__('datetime').time(13, 0), servicios.disponibilidad_profesional(self.profesional.pk, self.futura))

    def test_hu06_ca2_ca3_cancelacion_exige_confirmacion_y_muestra_estado(self):
        cita = Cita.objects.filter(estado__nombre="Agendada").first()
        cancelada = EstadoCita.objects.get(nombre="Cancelada")
        url = reverse("cita_estado", args=[cita.pk])
        response = self.client.post(url, {"estado_id": cancelada.pk})
        self.assertContains(response, "Confirmar cancelación")
        cita.refresh_from_db()
        self.assertNotEqual(cita.estado_id, cancelada.pk)
        response = self.client.post(url, {"estado_id": cancelada.pk, "confirmar": "si"}, follow=True)
        cita.refresh_from_db()
        self.assertEqual(cita.estado_id, cancelada.pk)
        self.assertContains(response, "Cancelada")

    def test_hu07_ca2_diagnostico_y_fecha_obligatorios(self):
        form = AtencionForm({"fecha": "", "diagnostico": ""}, mascota=self.mascota)
        self.assertFalse(form.is_valid())
        self.assertTrue({"fecha", "diagnostico"} <= set(form.errors))

    def test_hu08_ca2_datos_vacuna_en_ficha(self):
        vacuna = Vacuna.objects.create(mascota=self.mascota, profesional=self.profesional, nombre="Vacuna control ES4", fecha_aplicacion=date.today())
        self.assertContains(self.client.get(reverse("ficha", args=[self.mascota.pk])), vacuna.nombre)

    def test_hu08_ca3_limites_cero_treinta_treintayuno(self):
        for dias in (0, 30, 31):
            Vacuna.objects.create(mascota=self.mascota, profesional=self.profesional, nombre=f"ES4-limite-{dias}",
                                  fecha_aplicacion=date.today(), proxima_dosis=date.today() + timedelta(days=dias))
        nombres = {r["vacuna"] for r in servicios.vacunas_por_vencer(30)}
        self.assertTrue({"ES4-limite-0", "ES4-limite-30"} <= nombres)
        self.assertNotIn("ES4-limite-31", nombres)

    def test_hu09_ca1_ca2_periodo_y_totales_controlados(self):
        inicio = date(2001, 1, 1)
        for fecha in (inicio, inicio + timedelta(days=1), inicio + timedelta(days=2)):
            Atencion.objects.create(mascota=self.mascota, profesional=self.profesional, fecha=fecha, diagnostico="Prueba rango ES4")
        response = self.client.get(reverse("reportes"), {"desde": inicio.isoformat(), "hasta": (inicio + timedelta(days=1)).isoformat()})
        self.assertEqual(response.context["resumen"]["total_atenciones"], 2)
        self.assertEqual(sum(r["total"] for r in response.context["por_profesional"]), 2)
        self.assertEqual(response.context["resumen"]["total_mascotas"], Mascota.objects.filter(activo=True).count())

    def test_rf02_alta_usuario_hash_y_perfil(self):
        response = self.client.post(reverse("usuario_crear"), dict(username="nuevo_es4", first_name="Nuevo", last_name="Profesional",
            rol=Rol.objects.get(nombre="veterinario").pk, password1="ClaveSintetica!84632", password2="ClaveSintetica!84632"), follow=True)
        self.assertContains(response, "Usuario creado correctamente")
        user = Usuario.objects.get(username="nuevo_es4")
        self.assertTrue(user.check_password("ClaveSintetica!84632"))
        self.assertTrue(user.perfil_profesional.activo)
        self.assertFalse(user.is_superuser)
        self.assertTrue(Bitacora.objects.filter(entidad="usuario", entidad_id=user.pk, accion="CREAR").exists())

    def test_rf02_rechaza_password_debil_y_duplicado(self):
        for username, password in (("admin", "ClaveSintetica!84632"), ("invalido_es4", "123")):
            response = self.client.post(reverse("usuario_crear"), dict(username=username, rol=self.admin.rol_id,
                password1=password, password2=password))
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors)
        self.assertFalse(Usuario.objects.filter(username="invalido_es4").exists())

    def test_rf02_alta_denegada_a_otros_roles(self):
        for username in ("recepcion", "veterinario"):
            self.client.force_login(Usuario.objects.get(username=username))
            self.assertEqual(self.client.post(reverse("usuario_crear"), {}).status_code, 403)

    def test_parametros_invalidos_no_producen_500(self):
        self.assertEqual(self.client.get(reverse("mascotas"), {"propietario": "x"}).status_code, 200)
        self.assertEqual(self.client.get(reverse("agenda"), {"profesional": "x"}).status_code, 200)

    def test_recepcion_no_consulta_servicios_clinicos(self):
        self.client.force_login(Usuario.objects.get(username="recepcion"))
        with patch("vetgestion.views.servicios.vacunas_por_vencer") as vacunas:
            self.client.get(reverse("panel"))
            vacunas.assert_not_called()

    def test_rut_rechaza_verificador_multicaracter(self):
        form = PropietarioForm(dict(nombre="Prueba", apellido="ES4", rut="1-9K", telefono="+56911112222"))
        self.assertFalse(form.is_valid())
        self.assertIn("rut", form.errors)

    def test_base_es_independiente(self):
        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))

    def test_reactivar_cita_no_puede_ocupar_bloque_reservado(self):
        cancelada = EstadoCita.objects.get(nombre="Cancelada")
        agendada = EstadoCita.objects.get(nombre="Agendada")
        first = Cita.objects.create(mascota=self.mascota, profesional=self.profesional, fecha=self.futura,
                                    hora="13:00", duracion_min=30, motivo="Cancelada para reactivar", estado=cancelada)
        Cita.objects.create(mascota=self.mascota, profesional=self.profesional, fecha=self.futura,
                            hora="13:00", duracion_min=30, motivo="Reserva vigente", estado=agendada)
        response = self.client.post(reverse("cita_estado", args=[first.pk]), {"estado_id": agendada.pk}, follow=True)
        self.assertContains(response, "No se pudo actualizar el estado")
        first.refresh_from_db()
        self.assertEqual(first.estado_id, cancelada.pk)

    def test_no_asistio_libera_horario_con_acento(self):
        Cita.objects.create(mascota=self.mascota, profesional=self.profesional, fecha=self.futura,
                            hora="13:00", duracion_min=30, motivo="Ausencia", estado=EstadoCita.objects.get(nombre="No asistió"))
        response = self.client.post(reverse("cita_nueva"), self.datos_cita())
        self.assertEqual(response.status_code, 302)
