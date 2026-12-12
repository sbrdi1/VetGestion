#!/usr/bin/env bash
# Preparar el código ya transferido; no clona, no hace reset, no borra tablas.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${VETGESTION_PYTHON:-/srv/vetgestion/venv/bin/python}"
export DJANGO_ENV_FILE="${DJANGO_ENV_FILE:-/etc/vetgestion/vetgestion.env}"
MODE="${1:---update}"
[[ "$MODE" == --initial || "$MODE" == --update ]] || { echo 'Uso: deploy.sh --initial|--update'; exit 1; }
[[ -x "$PYTHON" && -r "$DJANGO_ENV_FILE" ]] || { echo 'Falta entorno virtual o archivo de configuración'; exit 1; }
"$PYTHON" -m pip install -r "$ROOT/deploy/requirements-production.txt"
"$PYTHON" "$ROOT/app/manage.py" check --deploy --fail-level ERROR
if [[ "$MODE" == --update ]]; then
    # Respaldo verificado antes de cualquier migración. No se elimina el anterior.
    bash "$ROOT/deploy/backup.sh"
fi
MIGRATION_ENV="${MIGRATION_ENV_FILE:-/etc/vetgestion/migrations.env}"
[[ -r "$MIGRATION_ENV" ]] || { echo 'Falta migrations.env con el rol propietario para migraciones'; exit 1; }
if [[ "$MODE" == --initial ]]; then
    DJANGO_ENV_FILE="$MIGRATION_ENV" "$PYTHON" "$ROOT/app/manage.py" inicializar_bd
else
    DJANGO_ENV_FILE="$MIGRATION_ENV" "$PYTHON" "$ROOT/app/manage.py" migrate --noinput
fi
DJANGO_ENV_FILE="$MIGRATION_ENV" "$PYTHON" "$ROOT/app/manage.py" dbshell -- -v ON_ERROR_STOP=1 -f "$ROOT/bd/04_permisos.sql"
"$PYTHON" "$ROOT/app/manage.py" collectstatic --noinput
"$PYTHON" "$ROOT/app/manage.py" check
if [[ "${RESTART_SERVICE:-False}" == True ]]; then
    systemctl restart vetgestion
    systemctl is-active --quiet vetgestion
fi
echo 'Código preparado. Verificar HTTPS, permisos por rol y recorrido funcional según checklist.'
