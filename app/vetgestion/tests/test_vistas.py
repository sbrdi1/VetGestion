"""Pruebas de las vistas: acceso, permisos, formularios y flujos de negocio."""

from datetime import date, time, timedelta

from django.test import TestCase
from django.urls import reverse

from vetgestion.models import Bitacora, Cita, Mascota, Profesional, Propietario, Usuario


class PruebaAcceso(TestCase):
    """Todas las vistas protegidas exigen sesion iniciada."""

    rutas = [
        "panel",
        "actividad",
        "propietarios",
        "mascotas",
        "agenda",
        "reportes",
        "usuarios",
    ]

    def test_visitante_es_derivado_al_formulario_de_ingreso(self):
        for nombre in self.rutas:
            with self.subTest(ruta=nombre):
                respuesta = self.client.get(reverse(nombre))
                self.assertEqual(respuesta.status_code, 302)
                self.assertIn(reverse("login"), respuesta["Location"])

    def test_sesion_iniciada_llega_al_panel(self):
        self.client.login(username="admin", password="Admin2026*")
        respuesta = self.client.get(reverse("panel"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Panel general")

    def test_credenciales_invalidas_no_inician_sesion(self):
        respuesta = self.client.post(
            reverse("login"), {"username": "admin", "password": "incorrecta"}, follow=True
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Usuario o contraseña incorrectos")


class PruebaPermisos(TestCase):
    """El perfil del usuario restringe las pantallas administrativas."""

    def setUp(self):
        self.usuarios = {
            nombre: Usuario.objects.get(username=nombre)
            for nombre in ("admin", "recepcion", "veterinario")
        }

    def test_recepcion_no_accede_a_los_reportes(self):
        self.client.login(username="recepcion", password="Recepcion2026*")
        respuesta = self.client.get(reverse("reportes"))
        self.assertEqual(respuesta.status_code, 403)

    def test_veterinario_no_administra_los_usuarios(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        respuesta = self.client.get(reverse("usuarios"))
        self.assertEqual(respuesta.status_code, 403)

    def test_administrador_accede_a_los_reportes(self):
        self.client.login(username="admin", password="Admin2026*")
        respuesta = self.client.get(reverse("reportes"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Reportes administrativos")

    def test_recepcion_no_registra_una_atencion_clinica(self):
        mascota = Mascota.objects.first()
        self.client.login(username="recepcion", password="Recepcion2026*")
        respuesta = self.client.get(reverse("atencion_crear", args=[mascota.id]))
        self.assertEqual(respuesta.status_code, 403)

    def test_el_administrador_cambia_el_rol_de_un_usuario(self):
        from vetgestion.models import Rol

        objetivo = self.usuarios["recepcion"]
        self.client.login(username="admin", password="Admin2026*")
        respuesta = self.client.post(
            reverse("usuarios"),
            {
                "usuario_id": objetivo.id,
                "rol_id": Rol.objects.get(nombre="veterinario").id,
                "activo": "on",
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        objetivo.refresh_from_db()
        self.assertEqual(objetivo.rol.nombre, "veterinario")
        Bitacora.objects.filter(entidad="usuario").exists()


class PruebaRegistroDeDatos(TestCase):
    """Alta y edicion de propietarios, mascotas y fichas clinicas."""

    def setUp(self):
        self.client.login(username="admin", password="Admin2026*")

    def test_registra_un_propietario_desde_el_formulario(self):
        total_inicial = Propietario.objects.count()
        respuesta = self.client.post(
            reverse("propietario_nuevo"),
            {
                "nombre": "Prueba",
                "apellido": "Unitaria",
                "rut": "9.876.543-3",
                "telefono": "+56911112222",
                "email": "prueba@correo.cl",
                "direccion": "Calle de prueba 123",
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Propietario.objects.count(), total_inicial + 1)
        self.assertTrue(Propietario.objects.filter(rut="9876543-3").exists())
        self.assertContains(respuesta, "Propietario registrado correctamente")

    def test_rechaza_un_rut_invalido(self):
        respuesta = self.client.post(
            reverse("propietario_nuevo"),
            {"nombre": "X", "apellido": "Y", "rut": "123", "telefono": "+56911112222"},
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "formato 9.876.543-0")

    def test_rechaza_un_rut_con_digito_verificador_incorrecto(self):
        respuesta = self.client.post(
            reverse("propietario_nuevo"),
            {"nombre": "X", "apellido": "Y", "rut": "9.876.543-2", "telefono": "+56911112222"},
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "digito verificador")

    def test_registra_una_mascota(self):
        propietario = Propietario.objects.first()
        total_inicial = Mascota.objects.count()
        respuesta = self.client.post(
            reverse("mascota_nueva"),
            {
                "nombre": "Prueba",
                "especie": 1,
                "raza": "Mestizo",
                "sexo": "Hembra",
                "color": "Cafe",
                "peso_kg": "4.25",
                "propietario": propietario.id,
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Mascota.objects.count(), total_inicial + 1)

    def test_registra_una_atencion_clinica_como_veterinario(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        mascota = Mascota.objects.get(nombre="Luna")
        respuesta = self.client.post(
            reverse("atencion_crear", args=[mascota.id]),
            {
                "mascota": mascota.id,
                "profesional": Profesional.objects.first().id,
                "fecha": date.today().isoformat(),
                "diagnostico": "Otitis externa diagnosticada",
                "tratamiento": "Limpieza del oido y gotas",
                "observaciones": "Control en 10 dias",
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Atencion registrada")
        from vetgestion.models import Atencion

        self.assertTrue(Atencion.objects.filter(diagnostico__icontains="Otitis").exists())

    def test_registra_una_vacuna_con_proxima_dosis(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        mascota = Mascota.objects.get(nombre="Luna")
        respuesta = self.client.post(
            reverse("vacuna_crear", args=[mascota.id]),
            {
                "mascota": mascota.id,
                "profesional": Profesional.objects.first().id,
                "nombre": "Rabia",
                "fecha_aplicacion": date.today().isoformat(),
                "proxima_dosis": (date.today() + timedelta(days=365)).isoformat(),
                "lote": "RB-TEST-01",
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        from vetgestion.models import Vacuna

        self.assertTrue(Vacuna.objects.filter(lote="RB-TEST-01").exists())

    def test_rechaza_una_vacuna_con_proxima_dosis_anterior(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        mascota = Mascota.objects.get(nombre="Luna")
        respuesta = self.client.post(
            reverse("vacuna_crear", args=[mascota.id]),
            {
                "mascota": mascota.id,
                "profesional": Profesional.objects.first().id,
                "nombre": "Rabia",
                "fecha_aplicacion": date.today().isoformat(),
                "proxima_dosis": (date.today() - timedelta(days=5)).isoformat(),
                "lote": "RB-TEST-02",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "no puede ser anterior")


class PruebaAgenda(TestCase):
    """Agendamiento de citas y control de disponibilidad."""

    def setUp(self):
        self.client.login(username="recepcion", password="Recepcion2026*")
        self.mascota = Mascota.objects.get(nombre="Michi")
        self.profesional = Profesional.objects.get(especialidad__nombre="Cirugía")

    def _agendar(self, hora, duracion=30):
        return self.client.post(
            reverse("cita_nueva"),
            {
                "mascota": self.mascota.id,
                "profesional": self.profesional.id,
                "fecha": (date.today() + timedelta(days=70)).isoformat(),
                "hora": hora,
                "duracion_min": duracion,
                "motivo": "Control de rutina",
            },
        )

    def test_agenda_una_cita_disponible(self):
        total_inicial = Cita.objects.count()
        respuesta = self._agendar("09:00", 60)
        self.assertRedirects(respuesta, reverse("agenda") + "?fecha=" + (date.today() + timedelta(days=70)).isoformat())
        self.assertEqual(Cita.objects.count(), total_inicial + 1)

    def test_muestra_el_error_de_horario_ocupado(self):
        self._agendar("09:00", 60)
        respuesta = self._agendar("09:30", 30)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "ya tiene una cita en ese horario")

    def test_cambia_el_estado_de_una_cita(self):
        from vetgestion.models import EstadoCita

        cita = Cita.objects.filter(estado__nombre="Agendada").first()
        confirmada = EstadoCita.objects.get(nombre="Confirmada")
        self.client.post(
            reverse("cita_estado", args=[cita.id]),
            {"estado_id": confirmada.id, "observaciones": "Confirmada por telefono"},
        )
        cita.refresh_from_db()
        self.assertEqual(cita.estado.nombre, "Confirmada")
        self.assertEqual(cita.observaciones, "Confirmada por telefono")

    def test_la_agenda_muestra_las_citas_de_la_fecha(self):
        respuesta = self.client.get(reverse("agenda"), {"fecha": date.today().isoformat()})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Agenda veterinaria")

    def test_la_agenda_ignora_una_fecha_invalida(self):
        respuesta = self.client.get(reverse("agenda"), {"fecha": "no-es-fecha"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Agenda veterinaria")


class PruebaConsultas(TestCase):
    """Busqueda de fichas, historial clinico y bitacora de auditoria."""

    def setUp(self):
        self.client.login(username="veterinario", password="Veterinario2026*")

    def test_busca_mascotas_por_nombre_de_propietario(self):
        respuesta = self.client.get(reverse("mascotas"), {"q": "Muñoz"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Firulais")

    def test_filtra_propietarios_por_texto(self):
        respuesta = self.client.get(reverse("propietarios"), {"q": "Pérez"})
        self.assertContains(respuesta, "Jorge")

    def test_la_ficha_muestra_el_historial_consolidado(self):
        respuesta = self.client.get(reverse("ficha", args=[Mascota.objects.get(nombre="Firulais").id]))
        self.assertContains(respuesta, "Historial clínico consolidado")
        self.assertContains(respuesta, "Vacuna")

    def test_una_ficha_inexistente_responde_404(self):
        respuesta = self.client.get(reverse("ficha", args=[999999]))
        self.assertEqual(respuesta.status_code, 404)

    def test_la_bitacora_muestra_los_movimientos(self):
        self.client.login(username="admin", password="Admin2026*")
        respuesta = self.client.get(reverse("actividad"))
        self.assertContains(respuesta, "Bitácora de auditoría")

    def test_el_reporte_filtra_por_periodo(self):
        self.client.login(username="admin", password="Admin2026*")
        respuesta = self.client.get(
            reverse("reportes"),
            {"desde": (date.today() - timedelta(days=7)).isoformat(), "hasta": date.today().isoformat()},
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Reportes administrativos")

    def test_el_panel_muestra_las_citas_de_hoy(self):
        Cita.objects.create(
            mascota=Mascota.objects.first(),
            profesional=Profesional.objects.first(),
            fecha=date.today(),
            hora=time(8, 30),
            duracion_min=30,
            motivo="Control del panel",
            estado_id=1,
        )
        respuesta = self.client.get(reverse("panel"))
        self.assertContains(respuesta, "Control del panel")
