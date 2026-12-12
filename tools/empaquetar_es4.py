"""Dos ZIP por lista permitida, revisión de secretos y manifiestos SHA-256.

No incluye historial Git, entornos, bases, dumps, logs ni informes anteriores.
Los secretos reales de app/.env se usan únicamente para bloquear/redactar su
presencia en el paquete; nunca se imprimen ni se escriben en el manifiesto.
"""
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile
import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
TEXT = {".py", ".html", ".css", ".js", ".svg", ".txt", ".md", ".sql", ".sh", ".ps1", ".json", ".puml", ".example"}


def secret_values():
    values = []
    local = ROOT / "app/.env"
    if local.exists():
        for line in local.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, value = line.split("=", 1)
                value = value.strip().strip("\"'")
                if re.search("SECRET|PASSWORD|TOKEN|DATABASE_URL", key) and len(value) >= 8:
                    values.append(value)
    return values


def selected(path, academic):
    rel = path.relative_to(ROOT)
    parts = rel.parts
    if any(p in {".git", ".venv", "venv", "__pycache__", "node_modules", "pgsql", "anteriores", "staticfiles"} for p in parts):
        return False
    if path.suffix.lower() in {".pyc", ".dump", ".partial", ".log", ".sqlite3", ".zip", ".pem", ".key", ".pfx"}:
        return False
    if path.name.startswith(".env"):
        return rel.as_posix() in {"app/.env.example", "deploy/.env.production.example"}
    if len(parts) == 1:
        return path.name in {"README.md", "SEGURIDAD.md", ".gitignore"}
    folder = parts[0]
    if folder in {"app", "deploy", "tools"}:
        return path.suffix in TEXT or path.name in {".gitignore", "requirements.txt"}
    if folder == "bd":
        return path.suffix == ".sql"
    if folder == "docs":
        return path.suffix in {".md", ".pdf"}
    if folder == "diagramas":
        return path.name.startswith(("es4_", "arquitectura_capas"))
    if not academic:
        return False
    if folder == "informes":
        return path.name in {"Informe_Evaluacion_Sumativa_4_VetGestion.docx", "Informe_Evaluacion_Sumativa_4_VetGestion.pdf"}
    if folder == "plantillas":
        return path.name == "Plantilla_Informe_4.docx"
    if folder == "capturas":
        return len(parts) > 2 and parts[1] == "es4" and path.suffix.lower() in {".png", ".jpg"}
    if folder == "pruebas":
        return len(parts) > 2 and parts[1] == "es4" and path.suffix in {".txt", ".json"}
    return False


def binary_text(data, extension):
    if extension == ".docx":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return " ".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.endswith(".xml"))
    if extension == ".pdf":
        with fitz.open(stream=data, filetype="pdf") as pdf:
            return " ".join(page.get_text() for page in pdf)
    return ""


def main():
    DIST.mkdir(exist_ok=True)
    values = secret_values()
    reports = []
    for name, academic in (("VetGestion_Entrega_ES4", True), ("VetGestion_Despliegue_VPS_Cris", False)):
        target = DIST / (name + ".zip")
        manifest = []
        sanitized = []
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for file in sorted(ROOT.rglob("*")):
                if not file.is_file() or not selected(file, academic):
                    continue
                rel = file.relative_to(ROOT).as_posix()
                data = file.read_bytes()
                if file.suffix in TEXT or file.name == ".gitignore":
                    text = data.decode("utf-8-sig")
                    for secret in values:
                        if secret in text:
                            text = text.replace(secret, "REEMPLAZAR_CON_SECRETO_PRIVADO")
                            sanitized.append(rel)
                    data = text.replace("\r\n", "\n").encode("utf-8")
                contents = data.decode("utf-8", "ignore") + binary_text(data, file.suffix)
                assert not any(secret in contents for secret in values), f"Secreto detectado en {rel}; no se distribuye"
                archive.writestr(rel, data)
                manifest.append({"ruta": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            archive.writestr("MANIFIESTO_SHA256.json", json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
        with zipfile.ZipFile(target) as archive:
            assert archive.testzip() is None
            names = archive.namelist()
            assert "deploy/.env.production.example" in names and "app/.env.example" in names
            assert "app/vetgestion/migrations/0002_integridad_agenda.py" in names
            assert "app/vetgestion/migrations/0003_fecha_clinica.py" in names
            assert "bd/06_integridad_agenda.sql" in names
            assert "bd/07_fecha_clinica.sql" in names
            assert not any(n.endswith("/.env") or "/.git/" in n or "__pycache__" in n for n in names)
            if academic:
                assert "informes/Informe_Evaluacion_Sumativa_4_VetGestion.pdf" in names
            for record in manifest:
                assert hashlib.sha256(archive.read(record["ruta"])).hexdigest() == record["sha256"]
        info = {"archivo": target.name, "bytes": target.stat().st_size, "archivos": len(manifest),
                "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                "textos_legacy_saneados": sorted(set(sanitized)), "integridad_zip": "OK", "secretos_reales": "ausentes"}
        reports.append(info)
        (DIST / (name + ".sha256")).write_text(info["sha256"] + "  " + target.name + "\n", encoding="ascii")
    (DIST / "VERIFICACION_ENTREGABLES.json").write_text(json.dumps({"fecha_utc": datetime.now(timezone.utc).isoformat(), "paquetes": reports}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(reports, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
