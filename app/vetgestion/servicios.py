"""Capa de servicios de VetGestión.

Concentra todo el acceso a datos complejos en funciones de negocio que
delegan la validacion y las consultas en los procedimientos almacenados
definidos en bd/03_procedimientos_almacenados.sql.
"""

import logging
from django.db import DatabaseError, connection, transaction

logger = logging.getLogger(__name__)


class ErrorNegocio(Exception):
    """Error previsto de negocio que se muestra al usuario en la interfaz."""


def _vacio():
    return []


def registrar_cita(mascota_id, profesional_id, fecha, hora, motivo, duracion_min=30, usuario_id=None):
    """Despliega una cita usando el procedimiento almacenado sp_registrar_cita.

    La variable de sesion vetgestion.usuario_id permite que el disparador
    de auditoria registre que usuario del sistema efectuo la operacion.
    """
    with transaction.atomic(), connection.cursor() as cursor:
        if usuario_id:
            cursor.execute("SELECT set_config('vetgestion.usuario_id', %s, TRUE)", [str(usuario_id)])
        try:
            cursor.execute(
                "SELECT sp_registrar_cita(%s, %s, %s, %s, %s, %s)",
                [mascota_id, profesional_id, fecha, hora, motivo, duracion_min],
            )
            return cursor.fetchone()[0]
        except DatabaseError as error:
            # Solo mensajes conocidos de negocio llegan al navegador.
            permitidos = ("El profesional ya tiene una cita en ese horario",
                          "La duracion minima de una atencion es de 10 minutos",
                          "No existe el estado inicial de la cita")
            texto = str(error)
            for mensaje in permitidos:
                if mensaje in texto:
                    raise ErrorNegocio(mensaje) from error
            if "no existe o esta inactiv" in texto:
                raise ErrorNegocio("La mascota o el profesional no existe o está inactivo") from error
            logger.error("Error de base de datos al registrar cita (%s)", type(error).__name__)
            raise ErrorNegocio("No se pudo registrar la cita. Verifique los datos e intente nuevamente.") from error


def disponibilidad_profesional(profesional_id, fecha):
    """Extrae los horarios libres del profesional para la fecha indicada."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT hora_disponible FROM sp_disponibilidad_profesional(%s, %s)", [profesional_id, fecha])
        return [fila[0] for fila in cursor.fetchall()]


def historial_mascota(mascota_id):
    """Extrae el historial clinico consolidado de la mascota."""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT registro_id, tipo, fecha, titulo, detalle, profesional FROM sp_historial_mascota(%s)",
            [mascota_id],
        )
        columnas = [desc[0] for desc in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]


def vacunas_por_vencer(dias=30):
    """Extrae las vacunas cuya proxima dosis vence dentro del plazo."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT mascota_id, mascota, propietario, telefono, vaccine_nombre, proxima_dosis, dias_restantes
            FROM sp_vacunas_por_vencer(%s)
            """,
            [dias],
        )
        return [
            {
                "mascota_id": f[0],
                "mascota": f[1],
                "propietario": f[2],
                "telefono": f[3],
                "vacuna": f[4],
                "proxima_dosis": f[5],
                "dias_restantes": f[6],
            }
            for f in cursor.fetchall()
        ]


def buscar_mascotas(texto):
    """Extrae resultados de la busqueda multiple de fichas (HU04)."""
    texto = (texto or "").strip()
    if len(texto) < 2:
        return _vacio()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM sp_buscar_mascotas(%s)", [texto])
        columnas = [desc[0] for desc in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]


def resumen_clinica(fecha_inicio=None, fecha_fin=None):
    """Extrae los indicadores del reporte administrativo (HU09)."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM sp_resumen_clinica(%s, %s)", [fecha_inicio, fecha_fin])
        fila = cursor.fetchone()
    if not fila:
        return {}
    return {
        "total_mascotas": fila[0],
        "total_propietarios": fila[1],
        "total_citas": fila[2],
        "total_atenciones": fila[3],
        "total_vacunas": fila[4],
    }
