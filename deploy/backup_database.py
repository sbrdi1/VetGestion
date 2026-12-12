"""pg_dump sin contraseña en argv, archivo exclusivo y verificación de catálogo."""
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import uuid
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vetgestion_project.settings")
from django.conf import settings
db = settings.DATABASES["default"]
env = os.environ.copy()
env.update(PGHOST=str(db["HOST"]), PGPORT=str(db["PORT"]), PGUSER=db["USER"],
           PGPASSWORD=db["PASSWORD"], PGDATABASE=db["NAME"],
           PGSSLMODE=db["OPTIONS"].get("sslmode", "prefer"))
target = Path(os.environ["BACKUP_DIR"]) / (datetime.now(timezone.utc).strftime("vetgestion_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:8] + ".dump")
partial = target.with_suffix(".partial")
with partial.open("xb") as output:
    subprocess.run(["pg_dump", "--format=custom", "--no-owner", "--no-privileges"], stdout=output, env=env, check=True)
subprocess.run(["pg_restore", "--list", str(partial)], check=True, stdout=subprocess.DEVNULL)
partial.rename(target)
print("Respaldo creado y catálogo verificado:", target.name)
