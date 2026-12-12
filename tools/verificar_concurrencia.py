"""Dos conexiones reales compiten por el mismo bloque en la base QA sintética."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import json
import os
from pathlib import Path
import sys
from threading import Barrier
import uuid
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
os.environ.update(DJANGO_SETTINGS_MODULE="vetgestion_project.settings", POSTGRES_HOST="127.0.0.1", POSTGRES_DB="vetgestion_es4_qa_20261211")
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
import psycopg
call_command("migrate", interactive=False)
db = settings.DATABASES["default"]
args = dict(dbname=db["NAME"], user=db["USER"], password=db["PASSWORD"], host="127.0.0.1", port=db["PORT"])
barrier = Barrier(2)
marker = "ES4-CONC-" + uuid.uuid4().hex[:10]
fecha = date.today() + timedelta(days=181)
with psycopg.connect(**args) as conn:
    # Un bloque exclusivo por ejecución; permite repetir sin borrar evidencia.
    professional = conn.execute("INSERT INTO profesional(nombre,apellido,telefono,activo) VALUES ('QA','Concurrencia','',TRUE) RETURNING id").fetchone()[0]
def reserve(index):
    try:
        with psycopg.connect(**args) as conn:
            barrier.wait(timeout=10)
            conn.execute("INSERT INTO cita(mascota_id,profesional_id,fecha,hora,duracion_min,motivo,estado_id) VALUES (4,%s,%s,'12:00',30,%s,1)", (professional, fecha, marker))
        return "confirmada"
    except psycopg.errors.ExclusionViolation:
        return "rechazada_solapamiento"
with ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(reserve, range(2)))
with psycopg.connect(**args) as conn:
    count = conn.execute("SELECT count(*) FROM cita WHERE motivo=%s", (marker,)).fetchone()[0]
report = {"base": db["NAME"], "sesiones": 2, "resultados": results, "reservas_persistidas": count,
          "aprobado": sorted(results) == ["confirmada", "rechazada_solapamiento"] and count == 1}
(ROOT / "pruebas/es4/concurrencia.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(report)
assert report["aprobado"]
