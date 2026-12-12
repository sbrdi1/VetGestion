"""Unifica fecha clínica en Django y SQL aun al cruzar medianoche UTC."""
from pathlib import Path
from django.db import migrations, models
from django.utils.timezone import localdate


def instalar(apps, schema_editor):
    root = Path(__file__).resolve().parents[3]
    schema_editor.execute((root / "bd/07_fecha_clinica.sql").read_text(encoding="utf-8"))


class Migration(migrations.Migration):
    dependencies = [("vetgestion", "0002_integridad_agenda")]
    operations = [
        migrations.AlterField(model_name="atencion", name="fecha", field=models.DateField(default=localdate)),
        migrations.AlterField(model_name="vacuna", name="fecha_aplicacion", field=models.DateField(default=localdate)),
        migrations.RunPython(instalar),
    ]
