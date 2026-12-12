"""Extiende la validación secuencial a toda escritura concurrente de citas."""
from pathlib import Path
from django.db import migrations


def instalar(apps, schema_editor):
    root = Path(__file__).resolve().parents[3]
    schema_editor.execute((root / "bd/06_integridad_agenda.sql").read_text(encoding="utf-8"))


class Migration(migrations.Migration):
    dependencies = [("vetgestion", "0001_initial")]
    operations = [migrations.RunPython(instalar)]
