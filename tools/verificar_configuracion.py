"""Controles de configuración y scripts con evidencia, sin despliegue remoto."""
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
results = []
env = os.environ.copy()
env.update(POSTGRES_HOST="127.0.0.1", POSTGRES_DB="vetgestion_es4_instalacion_tz_20261211",
           PYTHONPATH=str(ROOT / "app"), BACKUP_DIR=str(ROOT / "pruebas/es4"))
env["PATH"] = r"C:\Program Files\PostgreSQL\17\bin" + os.pathsep + env["PATH"]
commands = [
    ([sys.executable, "manage.py", "check"], ROOT / "app"),
    ([sys.executable, "manage.py", "makemigrations", "--check", "--dry-run"], ROOT / "app"),
    ([sys.executable, "manage.py", "collectstatic", "--noinput"], ROOT / "app"),
    ([sys.executable, str(ROOT / "deploy/backup_database.py")], ROOT),
]
commands += [([r"C:\Program Files\Git\bin\bash.exe", "-n", str(file)], ROOT) for file in (ROOT / "deploy").glob("*.sh")]
for command, cwd in commands:
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    results.append({"comando": [Path(command[0]).name, *command[1:]], "exit_code": result.returncode, "salida": result.stdout + result.stderr})
    assert result.returncode == 0, results[-1]
(ROOT / "pruebas/es4/configuracion.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("check, migraciones, collectstatic, backup real y sintaxis de los tres scripts: OK")
