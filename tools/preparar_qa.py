"""Crea una base LOCAL nueva de QA. Nunca clona ni modifica pacientes locales."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vetgestion_project.settings")
os.environ["POSTGRES_HOST"] = "127.0.0.1"
import django
django.setup()
from django.conf import settings
import psycopg
from psycopg import sql

name = "template_vetgestion_es4_20261211"
db = settings.DATABASES["default"]
with psycopg.connect(dbname="postgres", user=db["USER"], password=db["PASSWORD"], host="127.0.0.1", port=db["PORT"], autocommit=True) as conn:
    exists = bool(conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone())
    if not exists:
        conn.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'").format(sql.Identifier(name)))
if not exists:
    env = os.environ.copy()
    env["POSTGRES_DB"] = name
    subprocess.run([sys.executable, "manage.py", "inicializar_bd", "--demo"], cwd=ROOT / "app", env=env, check=True)
with psycopg.connect(dbname="postgres", user=db["USER"], password=db["PASSWORD"], host="127.0.0.1", port=db["PORT"], autocommit=True) as conn:
    qa = "vetgestion_es4_qa_20261211"
    if not conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (qa,)).fetchone():
        conn.execute(sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(sql.Identifier(qa), sql.Identifier(name)))
print("Plantilla de pruebas y base de navegador listas. Bases existentes conservadas.")
