"""Servidor local contra la base QA sintética, nunca contra operación."""
import os
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
env = os.environ.copy()
env.update(POSTGRES_DB="vetgestion_es4_qa_20261211", POSTGRES_HOST="127.0.0.1",
           DJANGO_DEBUG="True", DJANGO_SSL="False", DJANGO_ALLOWED_HOSTS="127.0.0.1,localhost")
with (ROOT / "pruebas/es4/servidor_qa.log").open("a", encoding="utf-8") as log:
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"],
                   cwd=ROOT / "app", env=env, stdout=log, stderr=log, check=True)
    subprocess.run([sys.executable, "manage.py", "runserver", "127.0.0.1:8014", "--noreload"],
                   cwd=ROOT / "app", env=env, stdout=log, stderr=log, check=True)
