"""Pruebas de seguridad de la Fase 2.

Cubren la autorizacion por rol declarada en `permisos.py`, el ocultamiento de
la informacion clinica para recepcion, la vinculacion de los registros a la
mascota de la URL, las validaciones del lado del servidor y la configuracion
del proyecto.
"""

import importlib
import os
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import NoReverseMatch, reverse

from vetgestion import permisos, views
from vetgestion.forms import MascotaForm, PropietarioForm, digito_verificador_esperado
from vetgestion.models import (
    Atencion,
    Bitacora,
    Cita,
    Especie,
    EstadoCita,
    Mascota,
    Profesional,
    Propietario,
    Usuario,
    Vacuna,
)

CLAVES = {
    "administrador": ("admin", "Admin2026*"),
    "veterinario": ("veterinario", "Veterinario2026*"),
    "recepcion": ("recepcion", "Recepcion2026*"),
}


class PruebaMatrizDePermisos(TestCase):
    """La matriz documentada no puede separarse del codigo que la aplica."""

    def test_cada_fila_declera_los_tres_roles(self):
        for fila in permisos.MATRIZ_PERMISOS:
            with self.subTest(recurso=fila["recurso"]):
                for rol in permisos.ROLES:
                    self.assertTrue(fila[rol].strip())

    def test_la_matriz_coincide_con_los_privilegios_del_codigo(self):
        """Cada columna debe decir 'No (403)' si y solo si el rol esta excluido."""
        for fila in permisos.MATRIZ_PERMISOS:
            clave = fila.get("recurso_id")
            if clave is None:
                continue
            permitidos = permisos.PERMISOS_POR_RECURSO.get(clave, permisos.TODOS)
            for rol in permisos.ROLES:
                with self.subTest(recurso=fila["recurso"], rol=rol):
                    bloqueado = "No (403)" in fila[rol]
                    self.assertEqual(bloqueado, rol not in permitidos)

    def test_todo_recurso_restringido_declara_al_menos_un_rol(self):
        for recurso, roles in permisos.PERMISOS_POR_RECURSO.items():
            with self.subTest(recurso=recurso):
                self.assertTrue(roles)
                self.assertTrue(roles <= set(permisos.ROLES))


class PruebaAutorizacionPorRol(TestCase):
    """Cada recurso restringido responde 403 a quien no tiene el rol."""

    def setUp(self):
        self.mascota = Mascota.objects.first()

    def test_recepcion_recibe_403_en_los_recursos_clinicos_y_administrativos(self):
        self.client.login(username="recepcion", password="Recepcion2026*")
        rutas = [
            reverse("ficha", args=[self.mascota.id]),
            reverse("atencion_crear", args=[self.mascota.id]),
            reverse("vacuna_crear", args=[self.mascota.id]),
            reverse("actividad"),
            reverse("reportes"),
            reverse("usuarios"),
        ]
        for url in rutas:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_veterinario_recibe_403_en_bitacora_reportes_y_usuarios(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        for nombre in ("actividad", "reportes", "usuarios"):
            with self.subTest(url=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 403)

    def test_el_veterinario_conserva_el_acceso_clinico(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        for nombre in ("ficha", "atencion_crear", "vacuna_crear"):
            url = reverse(nombre, args=[self.mascota.id])
            with self.subTest(url=nombre):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_el_administrador_accede_a_los_recursos_restringidos(self):
        self.client.login(username="admin", password="Admin2026*")
        self.assertEqual(self.client.get(reverse("ficha", args=[self.mascota.id])).status_code, 200)
        for nombre in ("actividad", "reportes", "usuarios"):
            with self.subTest(url=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)

    def test_el_visitante_es_derivado_al_ingreso_y_no_a_un_403(self):
        url = reverse("actividad")
        respuesta = self.client.get(url)
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])

    def test_el_intento_denegado_queda_registrado_en_la_bitacora(self):
        Bitacora.objects.all().delete()
        self.client.login(username="recepcion", password="Recepcion2026*")
        self.client.get(reverse("reportes"))
        registro = Bitacora.objects.filter(accion="DENEGAR", entidad="reporte").first()
        self.assertIsNotNone(registro)
        self.assertEqual(registro.usuario.username, "recepcion")
        self.assertIn("rechazado por rol", registro.detalle)

    def test_la_bitacora_denegada_no_guarda_credenciales(self):
        Bitacora.objects.all().delete()
        self.client.login(username="recepcion", password="Recepcion2026*")
        self.client.get(reverse("usuarios"))
        for registro in Bitacora.objects.filter(accion="DENEGAR"):
            self.assertNotIn("Recepcion2026", registro.detalle)
            self.assertNotIn("password", registro.detalle.lower())


class PruebaPaginasDeError(TestCase):
    """Las pantallas de error son propias y no filtran informacion tecnica."""

    def _forzar_403(self):
        self.client.login(username="recepcion", password="Recepcion2026*")
        return self.client.get(reverse("reportes"))

    def test_la_pantalla_403_usa_la_plantilla_propia(self):
        respuesta = self._forzar_403()
        self.assertEqual(respuesta.status_code, 403)
        self.assertIn("403.html", [t.name for t in respuesta.templates])

    def test_la_pantalla_403_no_filtra_detalles_tecnicos(self):
        respuesta = self._forzar_403()
        for texto in ("Traceback", "RuntimeError", "PermissionDenied", "/reportes"):
            with self.subTest(texto=texto):
                self.assertNotContains(respuesta, texto, status_code=403)

    def test_la_plantilla_500_no_filtra_detalles_tecnicos(self):
        contenido = Path(settings.BASE_DIR / "templates" / "500.html").read_text(encoding="utf-8")
        for texto in ("Traceback", "DJANGO_SECRET_KEY", "Exception"):
            with self.subTest(texto=texto):
                self.assertNotIn(texto, contenido)

    def test_existen_las_plantillas_de_error(self):
        base = Path(settings.BASE_DIR / "templates")
        self.assertTrue((base / "403.html").exists())
        self.assertTrue((base / "500.html").exists())


class PruebaOcultamientoClinico(TestCase):
    """Recepcion no ve ni los enlaces ni los datos de la ficha clinica."""

    def setUp(self):
        self.mascota = Mascota.objects.get(nombre="Luna")
        self.profesional = Profesional.objects.first()
        Atencion.objects.create(
            mascota=self.mascota,
            profesional=self.profesional,
            fecha=date.today(),
            diagnostico="Dermatitis Alergica Secreta",
        )
        Vacuna.objects.create(
            mascota=self.mascota,
            profesional=self.profesional,
            nombre="Rabia Alerta Secreta",
            fecha_aplicacion=date.today(),
            proxima_dosis=date.today() + timedelta(days=10),
        )

    def test_el_panel_de_recepcion_no_muestra_diagnosticos_ni_vacunas(self):
        self.client.login(username="recepcion", password="Recepcion2026*")
        respuesta = self.client.get(reverse("panel"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, "Dermatitis Alergica Secreta")
        self.assertNotContains(respuesta, "Rabia Alerta Secreta")
        self.assertNotContains(respuesta, "Últimas atenciones clínicas")
        self.assertNotContains(respuesta, "Vacunas próximas a vencer")

    def test_el_panel_del_veterinario_si_muestra_el_resumen_clinico(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        respuesta = self.client.get(reverse("panel"))
        self.assertContains(respuesta, "Últimas atenciones clínicas")
        self.assertContains(respuesta, "Dermatitis Alergica Secreta")

    def test_recepcion_no_encuentra_el_enlace_a_la_ficha(self):
        self.client.login(username="recepcion", password="Recepcion2026*")
        url_ficha = reverse("ficha", args=[self.mascota.id])
        respuesta = self.client.get(reverse("mascotas"))
        self.assertNotContains(respuesta, url_ficha)
        respuesta = self.client.get(reverse("agenda"))
        self.assertNotContains(respuesta, url_ficha)

    def test_el_administrador_conserva_el_enlace_a_la_ficha(self):
        self.client.login(username="admin", password="Admin2026*")
        url_ficha = reverse("ficha", args=[self.mascota.id])
        respuesta = self.client.get(reverse("mascotas"))
        self.assertContains(respuesta, url_ficha)

    def test_el_menu_de_auditoria_es_exclusivo_del_administrador(self):
        url_actividad = reverse("actividad")
        self.client.login(username="veterinario", password="Veterinario2026*")
        self.assertNotContains(self.client.get(reverse("panel")), url_actividad)
        self.client.login(username="admin", password="Admin2026*")
        self.assertContains(self.client.get(reverse("panel")), url_actividad)


class PruebaVinculacionDeMascotaPorUrl(TestCase):
    """Los identificadores de negocio no se aceptan desde el formulario."""

    def setUp(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        self.usuario = Usuario.objects.get(username="veterinario")
        self.propio = self.usuario.perfil_profesional
        self.mascota_url = Mascota.objects.get(nombre="Luna")
        self.otra_mascota = Mascota.objects.exclude(pk=self.mascota_url.pk).first()

    def _datos_atencion(self, **cambios):
        datos = {
            "profesional": self.propio.id,
            "fecha": date.today().isoformat(),
            "diagnostico": "Otitis externa diagnosticada",
            "tratamiento": "Limpieza del oido",
        }
        datos.update(cambios)
        return datos

    def test_la_atencion_se_guarda_en_la_mascota_de_la_url(self):
        respuesta = self.client.post(
            reverse("atencion_crear", args=[self.mascota_url.id]),
            self._datos_atencion(mascota=self.otra_mascota.id),
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        atencion = Atencion.objects.get(diagnostico__icontains="Otitis externa diagnosticada")
        self.assertEqual(atencion.mascota_id, self.mascota_url.id)

    def test_la_vacuna_se_guarda_en_la_mascota_de_la_url(self):
        respuesta = self.client.post(
            reverse("vacuna_crear", args=[self.mascota_url.id]),
            {
                "mascota": self.otra_mascota.id,
                "profesional": self.propio.id,
                "nombre": "Rabia",
                "fecha_aplicacion": date.today().isoformat(),
                "proxima_dosis": (date.today() + timedelta(days=365)).isoformat(),
                "lote": "RB-IDOR-01",
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        vacuna = Vacuna.objects.get(lote="RB-IDOR-01")
        self.assertEqual(vacuna.mascota_id, self.mascota_url.id)

    def test_el_veterinario_no_puede_registrar_a_nombre_de_otro_profesional(self):
        otro = Profesional.objects.exclude(pk=self.propio.pk).first()
        self.client.post(
            reverse("atencion_crear", args=[self.mascota_url.id]),
            self._datos_atencion(profesional=otro.id, diagnostico="Registro con otro profesional"),
            follow=True,
        )
        atencion = Atencion.objects.get(diagnostico__icontains="Registro con otro profesional")
        self.assertEqual(atencion.profesional_id, self.propio.id)

    def test_no_se_acepta_una_cita_de_otra_mascota(self):
        cita_ajena = Cita.objects.filter(mascota=self.otra_mascota).first()
        self.assertIsNotNone(cita_ajena)
        total_inicial = Atencion.objects.count()
        respuesta = self.client.post(
            reverse("atencion_crear", args=[self.mascota_url.id]),
            self._datos_atencion(cita=cita_ajena.id, diagnostico="Cita de otra mascota"),
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Atencion.objects.count(), total_inicial)

    def test_el_formulario_no_expone_el_selector_de_mascota(self):
        respuesta = self.client.get(reverse("atencion_crear", args=[self.mascota_url.id]))
        self.assertNotContains(respuesta, 'name="mascota"')
        self.assertNotContains(respuesta, 'name="profesional"')

    def test_la_bitacora_no_copia_el_diagnostico(self):
        self.client.post(
            reverse("atencion_crear", args=[self.mascota_url.id]),
            self._datos_atencion(diagnostico="Miasis caso confidencial"),
            follow=True,
        )
        for registro in Bitacora.objects.filter(entidad="atencion"):
            with self.subTest(detalle=registro.detalle):
                self.assertNotIn("confidential", registro.detalle)
                self.assertNotIn("Miasis", registro.detalle)


class PruebaValidacionesDelServidor(TestCase):
    """Las reglas de negocio se validan en el servidor, no en el navegador."""

    def setUp(self):
        self.client.login(username="recepcion", password="Recepcion2026*")

    def _propietario(self, **cambios):
        datos = {
            "nombre": "Ana",
            "apellido": "Prueba",
            "rut": "9.876.543-3",
            "telefono": "+56911112222",
        }
        datos.update(cambios)
        return PropietarioForm(datos)

    def _mascota(self, **cambios):
        datos = {
            "nombre": "Prueba",
            "especie": Especie.objects.first().id,
            "sexo": "Hembra",
            "propietario": Propietario.objects.first().id,
        }
        datos.update(cambios)
        return MascotaForm(datos)

    def test_el_rut_acepta_el_digito_verificador_correcto(self):
        for cuerpo in ("6", "9876543", "1"):
            with self.subTest(cuerpo=cuerpo):
                form = self._propietario(rut=f"{cuerpo}-{digito_verificador_esperado(cuerpo)}")
                self.assertTrue(form.is_valid(), form.errors)

    def test_el_rut_rechaza_el_digito_verificador_incorrecto(self):
        form = self._propietario(rut="9.876.543-2")
        self.assertFalse(form.is_valid())
        self.assertIn("digito verificador", str(form.errors))

    def test_el_rut_se_normaliza_sin_puntos(self):
        form = self._propietario(rut="9.876.543-3")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["rut"], "9876543-3")

    def test_el_rut_acepta_el_verificador_en_letra(self):
        cuerpo = "6"
        self.assertEqual(digito_verificador_esperado(cuerpo), "K")
        self.assertTrue(self._propietario(rut=f"{cuerpo}-K").is_valid())

    def test_el_telefono_se_valida(self):
        for telefono in ("+56911112222", "9611112222", "+56 9 1111 2222"):
            with self.subTest(telefono=telefono):
                self.assertTrue(self._propietario(telefono=telefono).is_valid())
        for telefono in ("abc", "123", "+56-abc"):
            with self.subTest(telefono=telefono):
                self.assertFalse(self._propietario(telefono=telefono).is_valid())

    def test_el_peso_debe_ser_positivo(self):
        for peso in ("0", "-3.5"):
            with self.subTest(peso=peso):
                form = self._mascota(peso_kg=peso)
                self.assertFalse(form.is_valid())
                self.assertIn("peso_kg", form.errors)
        self.assertTrue(self._mascota(peso_kg="4.25").is_valid())

    def test_el_nacimiento_no_puede_ser_futuro(self):
        futura = (date.today() + timedelta(days=30)).isoformat()
        form = self._mascota(fecha_nacimiento=futura)
        self.assertFalse(form.is_valid())
        self.assertIn("fecha_nacimiento", form.errors)

    def test_el_microchip_se_normaliza_y_se_valida(self):
        form = self._mascota(microchip="chip-1234")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["microchip"], "CHIP-1234")
        self.assertFalse(self._mascota(microchip="con espacio!").is_valid())

    def test_el_microchip_vacio_no_choca_con_la_restriccion_de_unicidad(self):
        """Sin este control la segunda mascota sin microchip falla al guardar."""
        datos = {
            "nombre": "Sin chip",
            "especie": Especie.objects.first().id,
            "sexo": "Macho",
            "propietario": Propietario.objects.first().id,
            "microchip": "",
        }
        total_inicial = Mascota.objects.count()
        sin_chip_inicial = Mascota.objects.filter(microchip__isnull=True).count()
        for indice in range(2):
            respuesta = self.client.post(
                reverse("mascota_nueva"), dict(datos, nombre=f"Sin chip {indice}"), follow=True
            )
            self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Mascota.objects.count(), total_inicial + 2)
        self.assertEqual(
            Mascota.objects.filter(microchip__isnull=True).count(), sin_chip_inicial + 2
        )

    def test_la_duracion_respeta_el_rango_de_la_base_de_datos(self):
        for duracion in ("5", "300"):
            with self.subTest(duracion=duracion):
                respuesta = self.client.post(
                    reverse("cita_nueva"),
                    {
                        "mascota": Mascota.objects.first().id,
                        "profesional": Profesional.objects.first().id,
                        "fecha": (date.today() + timedelta(days=30)).isoformat(),
                        "hora": "09:00",
                        "duracion_min": duracion,
                        "motivo": "Control de rutina",
                    },
                )
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, "duracion")

    def test_una_cita_nueva_no_puede_quedar_en_el_pasado(self):
        respuesta = self.client.post(
            reverse("cita_nueva"),
            {
                "mascota": Mascota.objects.first().id,
                "profesional": Profesional.objects.first().id,
                "fecha": (date.today() - timedelta(days=1)).isoformat(),
                "hora": "09:00",
                "duracion_min": 30,
                "motivo": "Control de rutina",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "pasadas")

    def test_una_atencion_no_puede_registrarse_en_el_futuro(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        mascota = Mascota.objects.get(nombre="Luna")
        total_inicial = Atencion.objects.count()
        respuesta = self.client.post(
            reverse("atencion_crear", args=[mascota.id]),
            {
                "fecha": (date.today() + timedelta(days=10)).isoformat(),
                "diagnostico": "Atencion fechada en el futuro",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "futura")
        self.assertEqual(Atencion.objects.count(), total_inicial)

    def test_una_vacuna_no_puede_aplicarse_en_el_futuro(self):
        self.client.login(username="veterinario", password="Veterinario2026*")
        mascota = Mascota.objects.get(nombre="Luna")
        total_inicial = Vacuna.objects.count()
        respuesta = self.client.post(
            reverse("vacuna_crear", args=[mascota.id]),
            {
                "nombre": "Rabia",
                "fecha_aplicacion": (date.today() + timedelta(days=10)).isoformat(),
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "futura")
        self.assertEqual(Vacuna.objects.count(), total_inicial)


class PruebaSolapamientoAlEditar(TestCase):
    """La edicion reproduce la regla de `sp_registrar_cita`."""

    def setUp(self):
        self.client.login(username="recepcion", password="Recepcion2026*")
        self.mascota = Mascota.objects.first()
        self.profesional = Profesional.objects.first()
        self.fecha = date.today() + timedelta(days=45)
        self.agendada = EstadoCita.objects.get(nombre="Agendada")
        self.cancelada = EstadoCita.objects.get(nombre="Cancelada")
        self.anterior = Cita.objects.create(
            mascota=Mascota.objects.exclude(pk=self.mascota.pk).first(),
            profesional=self.profesional,
            fecha=self.fecha,
            hora="09:00",
            duracion_min=60,
            motivo="Consulta previa de la prueba",
            estado=self.agendada,
        )
        self.editable = Cita.objects.create(
            mascota=self.mascota,
            profesional=self.profesional,
            fecha=self.fecha,
            hora="10:00",
            duracion_min=30,
            motivo="Consulta editable de la prueba",
            estado=self.agendada,
        )

    def _editar(self, hora):
        return self.client.post(
            reverse("cita_editar", args=[self.editable.id]),
            {
                "mascota": self.editable.mascota_id,
                "profesional": self.profesional.id,
                "fecha": self.fecha.isoformat(),
                "hora": hora,
                "duracion_min": self.editable.duracion_min,
                "motivo": self.editable.motivo,
            },
        )

    def test_permite_una_cita_que_empieza_al_terminar_la_anterior(self):
        respuesta = self._editar("10:00")
        self.assertRedirects(respuesta, reverse("agenda") + "?fecha=" + self.fecha.isoformat())

    def test_rechaza_una_cita_que_se_solapa(self):
        respuesta = self._editar("09:30")
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "ya tiene una cita en ese horario")
        self.editable.refresh_from_db()
        self.assertEqual(self.editable.hora.strftime("%H:%M"), "10:00")

    def test_una_cita_cancelada_no_ocupa_el_horario(self):
        self.anterior.estado = self.cancelada
        self.anterior.save(update_fields=["estado"])
        respuesta = self._editar("09:30")
        self.assertRedirects(respuesta, reverse("agenda") + "?fecha=" + self.fecha.isoformat())


class PruebaProteccionDeCuentas(TestCase):
    """El administrador no puede dejar su propia cuenta inutilizable."""

    def setUp(self):
        self.client.login(username="admin", password="Admin2026*")
        self.admin = Usuario.objects.get(username="admin")

    def test_el_administrador_no_cambia_su_propio_rol(self):
        rol_veterinario = self.admin.rol.__class__.objects.get(nombre="veterinario")
        respuesta = self.client.post(
            reverse("usuarios"),
            {"usuario_id": self.admin.id, "rol_id": rol_veterinario.id, "activo": "on"},
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.rol.nombre, "administrador")
        self.assertContains(respuesta, "No puede cambiar su propio rol")

    def test_el_administrador_no_se_desactiva(self):
        respuesta = self.client.post(
            reverse("usuarios"), {"usuario_id": self.admin.id}, follow=True
        )
        self.assertEqual(respuesta.status_code, 200)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_un_usuario_inexistente_no_produce_un_error_500(self):
        respuesta = self.client.post(reverse("usuarios"), {"usuario_id": "no-es-un-id"})
        self.assertRedirects(respuesta, reverse("usuarios"))


class PruebaErroresDeIntegridad(TestCase):
    """Un fallo de integridad se informa sin exponer la base de datos."""

    def setUp(self):
        self.client.login(username="recepcion", password="Recepcion2026*")
        self.datos = {
            "nombre": "Con error",
            "especie": Especie.objects.first().id,
            "sexo": "Macho",
            "propietario": Propietario.objects.first().id,
        }

    def test_un_error_de_integridad_muestra_un_mensaje_generico(self):
        with mock.patch.object(
            MascotaForm,
            "save",
            side_effect=IntegrityError('duplicate key value violates unique constraint "x"'),
        ):
            respuesta = self.client.post(reverse("mascota_nueva"), self.datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, views.MENSAJE_GENERICO)
        for fuga in ("duplicate key", "unique constraint", "psycopg2", "Traceback"):
            with self.subTest(fuga=fuga):
                self.assertNotContains(respuesta, fuga)

    def test_el_rut_duplicado_se_rechaza_en_el_formulario(self):
        existente = Propietario.objects.create(
            nombre="Original", apellido="Unico", rut="9876543-3", telefono="+56911112222"
        )
        total_inicial = Propietario.objects.count()
        respuesta = self.client.post(
            reverse("propietario_nuevo"),
            {
                "nombre": "Repetido",
                "apellido": "Repetido",
                "rut": existente.rut,
                "telefono": "+56911112223",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ya existe")
        self.assertEqual(Propietario.objects.count(), total_inicial)

    def test_las_vistas_no_capturan_excepciones_genericas(self):
        """`except Exception` ocultaria errores reales; debe quedar solo el concreto."""
        fuente = Path(views.__file__).read_text(encoding="utf-8")
        self.assertNotIn("except Exception", fuente)
        self.assertIn("except IntegrityError", fuente)


class PruebaProteccionCsrf(TestCase):
    """Los formularios con escritura exigen el token CSRF."""

    def test_un_post_sin_token_es_rechazado(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.login(username="recepcion", password="Recepcion2026*")
        respuesta = cliente.post(
            reverse("mascota_nueva"),
            {
                "nombre": "Sin token",
                "especie": Especie.objects.first().id,
                "sexo": "Macho",
                "propietario": Propietario.objects.first().id,
            },
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertFalse(Mascota.objects.filter(nombre="Sin token").exists())

    def test_el_formulario_incluye_el_token(self):
        self.client.login(username="recepcion", password="Recepcion2026*")
        respuesta = self.client.get(reverse("mascota_nueva"))
        self.assertContains(respuesta, "csrfmiddlewaretoken")


class PruebaConfiguracionDelProyecto(TestCase):
    """Ajustes de seguridad del proyecto."""

    def test_el_panel_de_django_no_esta_expuesto_por_defecto(self):
        with self.assertRaises(NoReverseMatch):
            reverse("admin:index")

    def test_la_aplicacion_no_arranca_sin_clave_secreta(self):
        from vetgestion_project import settings as modulo

        original = os.environ.get("DJANGO_SECRET_KEY")
        os.environ["DJANGO_SECRET_KEY"] = ""
        try:
            with self.assertRaises(ImproperlyConfigured):
                importlib.reload(modulo)
        finally:
            if original is None:
                os.environ.pop("DJANGO_SECRET_KEY", None)
            else:
                os.environ["DJANGO_SECRET_KEY"] = original
            importlib.reload(modulo)

    def test_la_clave_secreta_no_tiene_valor_de_respaldo_en_el_codigo(self):
        from vetgestion_project import settings as modulo

        fuente = Path(modulo.__file__).read_text(encoding="utf-8")
        self.assertNotIn("clave-de-desarrollo", fuente)
        self.assertTrue(modulo.SECRET_KEY)

    def test_los_middlewares_de_seguridad_estan_presentes(self):
        for middleware in (
            "django.middleware.security.SecurityMiddleware",
            "django.middleware.csrf.CsrfViewMiddleware",
            "django.middleware.clickjacking.XFrameOptionsMiddleware",
        ):
            with self.subTest(middleware=middleware):
                self.assertIn(middleware, settings.MIDDLEWARE)

    def test_las_cabeceras_refuerzan_el_navegador(self):
        self.assertEqual(settings.X_FRAME_OPTIONS, "DENY")
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)
        self.assertTrue(settings.SECURE_CONTENT_TYPE_NOSNIFF)
        self.assertEqual(settings.SECURE_REFERRER_POLICY, "same-origin")

    def test_hay_validadores_de_contrasena_activos(self):
        nombres = {v["NAME"] for v in settings.AUTH_PASSWORD_VALIDATORS}
        self.assertEqual(len(nombres), 4)
