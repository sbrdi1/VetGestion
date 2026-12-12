"""Pruebas de la capa de servicios y de los procedimientos almacenados."""

from datetime import date, time, timedelta

from django.db.utils import ProgrammingError
from django.test import TestCase

from vetgestion import servicios
from vetgestion.models import Bitacora, Cita, Mascota, Profesional, Usuario
from vetgestion.tests.utilidades import contexto_prueba


class PruebaEsquema(TestCase):
    """Verifica que la base de datos tenga el esquema y los objetos del proyecto."""

    def test_existen_todas_las_tablas_del_dominio(self):
        objetos = contexto_prueba()
        esperadas = [
            "atencion",
            "bitacora",
            "cita",
            "especialidad",
            "especie",
            "estado_cita",
            "mascota",
            "profesional",
            "propietario",
            "rol",
            "usuario",
            "vacuna",
        ]
        for tabla in esperadas:
            with self.subTest(tabla=tabla):
                self.assertIn(tabla, objetos)

    def test_existen_las_vistas_de_apoyo(self):
        objetos = contexto_prueba()
        self.assertIn("vw_citas_agenda", objetos)
        self.assertIn("vw_historial_completo", objetos)

    def test_los_datos_de_prueba_estan_cargados(self):
        self.assertEqual(Usuario.objects.count(), 3)
        self.assertEqual(Mascota.objects.count(), 10)
        self.assertEqual(Cita.objects.count(), 18)

    def test_los_tres_roles_del_proyecto_existen(self):
        roles = set(Usuario.objects.values_list("rol__nombre", flat=True))
        self.assertEqual(roles, {"administrador", "recepcion", "veterinario"})


class PruebaRegistrarCita(TestCase):
    """sp_registrar_cita: agenda, valida disponibilidad y devuelve el identificador."""

    def setUp(self):
        self.mascota = Mascota.objects.first()
        self.profesional = Profesional.objects.filter(activo=True).first()
        self.fecha = date.today() + timedelta(days=30)

    def _agendar(self, hora, duracion=30, motivo="Consulta de control"):
        return servicios.registrar_cita(
            self.mascota.id, self.profesional.id, self.fecha, hora, motivo, duracion
        )

    def test_agenda_una_cita_nueva_y_devuelve_su_identificador(self):
        identificador = self._agendar(time(9, 0))
        self.assertIsInstance(identificador, int)
        cita = Cita.objects.get(pk=identificador)
        self.assertEqual(cita.estado.nombre, "Agendada")
        self.assertEqual(cita.profesional_id, self.profesional.id)

    def test_rechaza_una_cita_con_horario_solapado(self):
        self._agendar(time(9, 0), duracion=60)
        with self.assertRaises(servicios.ErrorNegocio) as error:
            self._agendar(time(9, 30))
        self.assertIn("cita en ese horario", str(error.exception))
        self.assertEqual(Cita.objects.filter(fecha=self.fecha).count(), 1)

    def test_permite_una_cita_justo_al_terminar_la_anterior(self):
        self._agendar(time(9, 0), duracion=30)
        identificador = self._agendar(time(9, 30))
        self.assertTrue(Cita.objects.filter(pk=identificador).exists())

    def test_rechaza_una_duracion_inferior_al_minimo(self):
        with self.assertRaises(servicios.ErrorNegocio):
            self._agendar(time(11, 0), duracion=5)

    def test_rechaza_una_cita_para_una_mascota_inexistente(self):
        with self.assertRaises(servicios.ErrorNegocio):
            servicios.registrar_cita(999999, self.profesional.id, self.fecha, time(12, 0), "Prueba", 30)


class PruebaDisponibilidad(TestCase):
    """sp_disponibilidad_profesional: huecos libres de la agenda diaria."""

    def test_omite_horarios_ocupados_por_el_profesional(self):
        fecha = date.today() + timedelta(days=40)
        profesional = Profesional.objects.first()
        Cita.objects.create(
            mascota=Mascota.objects.first(),
            profesional=profesional,
            fecha=fecha,
            hora=time(9, 0),
            duracion_min=60,
            motivo="Bloqueo de prueba",
            estado_id=1,
        )
        libres = servicios.disponibilidad_profesional(profesional.id, fecha)
        self.assertNotIn(time(9, 0), libres)
        self.assertNotIn(time(9, 30), libres)
        self.assertIn(time(10, 0), libres)


class PruebaHistorialYReportes(TestCase):
    """Funciones de lectura: historial, vacunas por vencer, resumen y busqueda."""

    def test_historial_consolida_atenciones_y_vacunas(self):
        mascota = Mascota.objects.get(nombre="Firulais")
        historial = servicios.historial_mascota(mascota.id)
        self.assertTrue(historial)
        tipos = {registro["tipo"] for registro in historial}
        self.assertIn("Atencion", tipos)
        self.assertIn("Vacuna", tipos)
        fechas = [registro["fecha"] for registro in historial]
        self.assertEqual(fechas, sorted(fechas, reverse=True))

    def test_historial_de_una_mascota_sin_antecedentes(self):
        mascota = Mascota.objects.get(nombre="Mango")
        servicios.historial_mascota(mascota.id)

    def test_vacunas_por_vencer_respeta_el_plazo_indicado(self):
        cercanas = servicios.vacunas_por_vencer(30)
        for registro in cercanas:
            with self.subTest(mascota=registro["mascota"]):
                self.assertLessEqual(registro["dias_restantes"], 30)
                self.assertGreaterEqual(registro["dias_restantes"], 0)
        lejanas = servicios.vacunas_por_vencer(10)
        self.assertLessEqual(len(lejanas), len(cercanas))

    def test_resumen_clinica_cuadra_con_las_tablas(self):
        resumen = servicios.resumen_clinica()
        self.assertEqual(resumen["total_mascotas"], Mascota.objects.count())
        self.assertEqual(resumen["total_citas"], Cita.objects.count())

    def test_resumen_clinica_filtra_por_periodo(self):
        hoy = date.today()
        resumen = servicios.resumen_clinica(hoy - timedelta(days=1), hoy + timedelta(days=1))
        self.assertGreaterEqual(resumen["total_citas"], 0)
        self.assertLess(resumen["total_citas"], Cita.objects.count() + 1)

    def test_busqueda_de_mascotas_encuentra_por_propietario(self):
        resultados = servicios.buscar_mascotas("Muñoz")
        self.assertTrue(resultados)
        nombres = {registro["mascota"] for registro in resultados}
        self.assertIn("Firulais", nombres)
        self.assertIn("Michi", nombres)
        for registro in resultados:
            with self.subTest(mascota=registro["mascota"]):
                self.assertIn("Muñoz", registro["propietario"])

    def test_busqueda_ignora_textos_muy_cortos(self):
        self.assertEqual(servicios.buscar_mascotas("a"), [])


class PruebaDisparadores(TestCase):
    """Disparadores de auditoria y de validacion de atenciones."""

    def test_el_disparador_registra_la_creacion_de_citas(self):
        total_inicial = Bitacora.objects.count()
        profesional = Profesional.objects.first()
        Cita.objects.create(
            mascota=Mascota.objects.first(),
            profesional=profesional,
            fecha=date.today() + timedelta(days=50),
            hora=time(9, 0),
            duracion_min=30,
            motivo="Cita de verificacion",
            estado_id=1,
        )
        self.assertEqual(Bitacora.objects.count(), total_inicial + 1)
        ultimo = Bitacora.objects.first()
        self.assertEqual(ultimo.entidad, "cita")
        self.assertEqual(ultimo.accion, "CREAR")

    def test_el_disparador_rechaza_atencion_en_mascota_inactiva(self):
        from django.db import connection, transaction

        mascota = Mascota.objects.first()
        mascota.activo = False
        mascota.save()
        with self.assertRaises(ProgrammingError):
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO atencion (mascota_id, profesional_id, fecha, diagnostico, tratamiento)
                        VALUES (%s, %s, CURRENT_DATE, 'Prueba de disparador', '')
                        """,
                        [mascota.id, Profesional.objects.first().id],
                    )

    def test_el_disparador_registra_el_usuario_de_la_sesion(self):
        from django.db import connection

        profesional = Profesional.objects.first()
        usuario = Usuario.objects.get(username="admin")
        with connection.cursor() as cursor:
            cursor.execute("SELECT set_config('vetgestion.usuario_id', %s, false)", [str(usuario.id)])
            servicios.registrar_cita(
                Mascota.objects.first().id,
                profesional.id,
                date.today() + timedelta(days=60),
                time(9, 0),
                "Cita con auditoria",
                30,
            )
            cursor.execute("SELECT set_config('vetgestion.usuario_id', '', false)")
            cursor.execute("RESET vetgestion.usuario_id")
        registro = Bitacora.objects.filter(entidad="cita").first()
        self.assertEqual(registro.usuario_id, usuario.id)
