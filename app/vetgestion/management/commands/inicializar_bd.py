"""Instala el esquema SQL original exclusivamente sobre una base vacía."""
from pathlib import Path
from django.core.management import BaseCommand, CommandError, call_command
from django.db import connection, transaction
from vetgestion.models import Usuario


class Command(BaseCommand):
    help = "Instala esquema, migraciones y rutinas en una base nueva; no borra datos."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Carga datos sintéticos solo en una base nueva")

    def handle(self, *args, **options):
        root = Path(__file__).resolve().parents[4]
        if connection.introspection.table_names():
            raise CommandError("La base no está vacía. Use migrate para actualizaciones, no inicializar_bd.")
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute((root / "bd/01_esquema.sql").read_text(encoding="utf-8-sig"))
            call_command("migrate", fake_initial=True, interactive=False)
            # --fake-initial omite las relaciones M2M de AbstractUser en el SQL legado.
            with connection.schema_editor() as editor:
                existing = connection.introspection.table_names()
                for field in (Usuario.groups, Usuario.user_permissions):
                    through = field.through
                    if through._meta.db_table not in existing:
                        editor.create_model(through)
            cursor.execute((root / "bd/03_procedimientos_almacenados.sql").read_text(encoding="utf-8-sig"))
            if options["demo"]:
                cursor.execute("SET LOCAL TIME ZONE 'America/Santiago'")
                cursor.execute((root / "bd/02_datos_prueba.sql").read_text(encoding="utf-8-sig"))
            else:
                cursor.execute((root / "bd/05_catalogos_produccion.sql").read_text(encoding="utf-8-sig"))
        self.stdout.write(self.style.SUCCESS("Base inicializada sin eliminar objetos preexistentes."))
