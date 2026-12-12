#!/usr/bin/env bash
# Ejecutar como root en Ubuntu 24.04; no instala ni inicializa PostgreSQL.
set -Eeuo pipefail
[[ ${EUID} -eq 0 ]] || { echo 'Ejecute con sudo bash deploy/install.sh'; exit 1; }
command -v apt-get >/dev/null || { echo 'Se requiere Ubuntu/Debian'; exit 1; }
apt-get update
apt-get install -y python3 python3-venv python3-pip libpq-dev postgresql-client nginx certbot python3-certbot-nginx ca-certificates
id vetgestion >/dev/null 2>&1 || useradd --system --home /srv/vetgestion --shell /usr/sbin/nologin vetgestion
install -d -m 0755 /srv/vetgestion /srv/vetgestion/code
install -d -o root -g vetgestion -m 0750 /etc/vetgestion
install -d -o root -g root -m 0700 /var/backups/vetgestion
[[ -e /srv/vetgestion/venv ]] || python3 -m venv /srv/vetgestion/venv
echo 'Dependencias del SO preparadas. Continúe con INSTALACION_VPS.md; no se han configurado DB, dominio ni HTTPS.'
