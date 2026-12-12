"""Utilidades compartidas por la suite de pruebas de VetGestion.

La base de datos de pruebas se crea a partir de la plantilla
``template_vetgestion``, que contiene el esquema, los procedimientos
almacenados, los disparadores y los datos de demostracion. De este modo las
pruebas ejercitan la misma logica de base de datos que usa la aplicacion.
"""

from pathlib import Path

from django.db import connection

RAIZ_BD = Path(__file__).resolve().parents[3] / "bd"


def ejecutar_script(nombre):
    """Ejecuta un script SQL del directorio bd/ dentro de la conexion actual."""
    ruta = RAIZ_BD / nombre
    with connection.cursor() as cursor:
        cursor.execute(ruta.read_text(encoding="utf-8"))


def contexto_prueba():
    """Devuelve los nombres de las tablas y vistas publicas de la base de datos."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT c.relname
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind IN ('r', 'v', 'm')
            ORDER BY c.relname
            """
        )
        return [fila[0] for fila in cursor.fetchall()]
