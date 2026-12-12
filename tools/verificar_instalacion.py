"""Comprueba instalación de producción y restauración sobre bases NUEVAS locales."""
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vetgestion_project.settings")
os.environ["POSTGRES_HOST"] = "127.0.0.1"
import django
django.setup()
from django.conf import settings
import psycopg
from psycopg import sql
db = settings.DATABASES["default"]
kwargs = dict(user=db["USER"], password=db["PASSWORD"], host="127.0.0.1", port=db["PORT"])
name = "vetgestion_es4_instalacion_tz_20261211"
restore = "vetgestion_es4_restauracion_tz_20261211"
report = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "base_instalacion": name, "base_restauracion": restore, "operaciones": []}
env = os.environ.copy()
env.update(POSTGRES_DB=name, POSTGRES_HOST="127.0.0.1")
with psycopg.connect(dbname="postgres", autocommit=True, **kwargs) as conn:
    for database in (name, restore):
        if conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (database,)).fetchone():
            raise SystemExit(f"Se conserva base existente {database}; no se repite la creación.")
        conn.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'").format(sql.Identifier(database)))
result = subprocess.run([sys.executable, "manage.py", "inicializar_bd"], cwd=ROOT / "app", env=env, capture_output=True, text=True)
report["operaciones"].append({"nombre": "inicializacion_produccion", "exit_code": result.returncode, "salida": result.stdout + result.stderr})
assert result.returncode == 0
again = subprocess.run([sys.executable, "manage.py", "inicializar_bd"], cwd=ROOT / "app", env=env, capture_output=True, text=True)
report["rechaza_reinicializacion"] = again.returncode != 0
with psycopg.connect(dbname=name, **kwargs) as conn:
    report["conteos_iniciales"] = {t: conn.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(t))).fetchone()[0]
                                   for t in ("rol", "estado_cita", "especie", "usuario", "propietario", "mascota", "cita", "usuario_groups", "usuario_user_permissions")}
assert report["conteos_iniciales"]["usuario"] == report["conteos_iniciales"]["mascota"] == 0
assert report["conteos_iniciales"]["rol"] == 3
binpath = Path(r"C:\Program Files\PostgreSQL\17\bin")
env.update(PGHOST="127.0.0.1", PGPORT=str(db["PORT"]), PGUSER=db["USER"], PGPASSWORD=db["PASSWORD"])
dump = ROOT / "pruebas/es4/instalacion_sintetica.dump"
subprocess.run([str(binpath / "pg_dump.exe"), "-Fc", "--no-owner", "--no-privileges", "-d", name, "-f", str(dump)], env=env, check=True)
subprocess.run([str(binpath / "pg_restore.exe"), "--exit-on-error", "--no-owner", "--no-privileges", "-d", restore, str(dump)], env=env, check=True)
with psycopg.connect(dbname=restore, **kwargs) as conn:
    report["restauracion_catalogos"] = conn.execute("SELECT count(*) FROM rol").fetchone()[0] == 3
    report["restauracion_sin_usuarios_demo"] = conn.execute("SELECT count(*) FROM usuario").fetchone()[0] == 0
    report["triggers_restaurados"] = conn.execute("SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal").fetchone()[0]
    report["migraciones_restauradas"] = [r[0] for r in conn.execute("SELECT name FROM django_migrations WHERE app='vetgestion' ORDER BY name")]
assert report["triggers_restaurados"] == 3
assert "0003_fecha_clinica" in report["migraciones_restauradas"]
env.update(POSTGRES_DB=restore, DJANGO_DEBUG="False", DJANGO_SSL="False", DJANGO_ALLOWED_HOSTS="testserver")
check = subprocess.run([sys.executable, "-c", "import django; django.setup(); from django.test import Client; r=Client().get('/entrar/'); assert r.status_code==200; assert b'Cuentas de demostraci' not in r.content; print('Login produccion sin credenciales demo: OK')"], cwd=ROOT / "app", env=env, capture_output=True, text=True)
report["login_produccion"] = {"exit_code": check.returncode, "salida": check.stdout + check.stderr}
assert check.returncode == 0
report["aprobado"] = report["rechaza_reinicializacion"] and report["restauracion_catalogos"] and report["restauracion_sin_usuarios_demo"]
(ROOT / "pruebas/es4/instalacion_restauracion.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Instalación vacía, protección de reinicialización, login de producción y restauración: OK")
