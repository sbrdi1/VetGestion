#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${VETGESTION_PYTHON:-/srv/vetgestion/venv/bin/python}"
export DJANGO_ENV_FILE="${DJANGO_ENV_FILE:-/etc/vetgestion/vetgestion.env}"
export BACKUP_DIR="${BACKUP_DIR:-/var/backups/vetgestion}"
[[ -d "$BACKUP_DIR" && -r "$DJANGO_ENV_FILE" ]] || { echo 'Falta directorio de respaldo o archivo de entorno'; exit 1; }
command -v pg_dump >/dev/null
command -v pg_restore >/dev/null
export PYTHONPATH="$ROOT/app${PYTHONPATH:+:$PYTHONPATH}"
umask 077
"$PYTHON" "$ROOT/deploy/backup_database.py"
