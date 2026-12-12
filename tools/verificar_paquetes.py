"""Extrae cada ZIP en un temporal aprobado y ejecuta el check de lo distribuido."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import zipfile
ROOT = Path(__file__).resolve().parents[1]
TMP = Path(r"C:\Users\X1\AppData\Local\Temp\opencode")
assert TMP.is_dir()
results = []
for name in ("VetGestion_Entrega_ES4", "VetGestion_Despliegue_VPS_Cris"):
    with tempfile.TemporaryDirectory(prefix="vetgestion_es4_", dir=TMP) as target:
        folder = Path(target)
        with zipfile.ZipFile(ROOT / "dist" / (name + ".zip")) as archive:
            for member in archive.namelist():
                resolved = (folder / member).resolve()
                assert resolved.is_relative_to(folder.resolve()), "Ruta insegura en ZIP"
            archive.extractall(folder)
        assert not (folder / "app/.env").exists()
        env = os.environ.copy()
        env.update(DJANGO_ENV_FILE=str(folder / "no-existe.env"), DJANGO_SECRET_KEY=secrets.token_urlsafe(64),
                   DJANGO_DEBUG="False", DJANGO_SSL="True", DJANGO_ALLOWED_HOSTS="localhost",
                   DJANGO_CSRF_TRUSTED_ORIGINS="https://localhost", DJANGO_HSTS_SUBDOMAINS="True", DJANGO_HSTS_PRELOAD="True",
                   POSTGRES_HOST="127.0.0.1", PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run([sys.executable, "manage.py", "check", "--deploy", "--fail-level", "WARNING"], cwd=folder / "app", env=env,
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
        results.append({"paquete": name + ".zip", "extraccion_segura": True, "sin_env_real": True,
                        "check_deploy_exit": result.returncode, "salida": result.stdout + result.stderr})
        assert result.returncode == 0, results[-1]
(ROOT / "pruebas/es4/paquetes.json").write_text(json.dumps({"fecha_utc": datetime.now(timezone.utc).isoformat(), "resultados": results}, ensure_ascii=False, indent=2), encoding="utf-8")
print("Ambos paquetes extraídos: check --deploy sin errores ni advertencias; sin .env real.")
