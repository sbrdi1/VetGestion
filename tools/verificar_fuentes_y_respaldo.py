"""Verifica requisitos originales y recuperación de datos sintéticos completos."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from docx import Document
ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "informes/Informe_Sumativa_1_VetGestion_v2.docx"
doc = Document(source)
criteria = [r.cells[1].text.splitlines() for t in doc.tables for r in t.rows if r.cells[0].text.startswith("Criterios de aceptación")]
assert len(criteria) == 10 and all(len(c) == 3 for c in criteria)
requirements = {"fuente": source.name, "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "historias": 10, "criterios": sum(map(len, criteria)), "criterios_por_historia": [len(c) for c in criteria]}
(ROOT / "pruebas/es4/fuentes_requisitos.json").write_text(json.dumps(requirements, ensure_ascii=False, indent=2), encoding="utf-8")
sys.path.insert(0, str(ROOT / "app"))
os.environ.update(DJANGO_SETTINGS_MODULE="vetgestion_project.settings", POSTGRES_HOST="127.0.0.1", POSTGRES_DB="vetgestion_es4_qa_20261211")
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
call_command("migrate", interactive=False)
from django.apps import apps
import psycopg
from psycopg import sql
db = settings.DATABASES["default"]
args = dict(user=db["USER"], password=db["PASSWORD"], host="127.0.0.1", port=db["PORT"])
restored = "vetgestion_es4_recuperacion_datos_20261211"
with psycopg.connect(dbname="postgres", autocommit=True, **args) as conn:
    if conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (restored,)).fetchone():
        raise SystemExit("Se conserva la recuperación existente; no se recrea.")
    conn.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'").format(sql.Identifier(restored)))
tables = sorted(m._meta.db_table for m in apps.get_app_config("vetgestion").get_models())
def snapshot(database):
    result = {}
    with psycopg.connect(dbname=database, **args) as conn:
        conn.execute("SET TIME ZONE 'UTC'")
        for table in tables:
            rows = conn.execute(sql.SQL("SELECT row_to_json(t) FROM {} t ORDER BY id").format(sql.Identifier(table))).fetchall()
            raw = json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")
            result[table] = {"filas": len(rows), "sha256_datos_sinteticos": hashlib.sha256(raw).hexdigest()}
    return result
before = snapshot(db["NAME"])
env = os.environ.copy()
env.update(PGHOST="127.0.0.1", PGPORT=str(db["PORT"]), PGUSER=db["USER"], PGPASSWORD=db["PASSWORD"])
binpath = Path(r"C:\Program Files\PostgreSQL\17\bin")
dump = ROOT / "pruebas/es4/qa_sintetica_recuperacion.dump"
subprocess.run([str(binpath / "pg_dump.exe"), "-Fc", "--no-owner", "--no-privileges", "-d", db["NAME"], "-f", str(dump)], env=env, check=True)
subprocess.run([str(binpath / "pg_restore.exe"), "--exit-on-error", "--no-owner", "--no-privileges", "-d", restored, str(dump)], env=env, check=True)
after = snapshot(restored)
assert before == after
report = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "origen": db["NAME"], "destino_nuevo": restored,
          "tablas_verificadas": len(tables), "conteos_y_huellas_identicos": True, "tablas": after,
          "alcance": "Datos sintéticos locales; no corresponde a pacientes reales ni al VPS"}
(ROOT / "pruebas/es4/recuperacion_datos.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Fuente Sumativa 1: 10 historias / 30 criterios. Recuperación: 12 tablas con conteos y huellas idénticos.")
