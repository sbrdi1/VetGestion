"""Referencia Ubuntu. Ejecutar con --chdir app desde la raíz del código."""
import os
bind = "127.0.0.1:8000"
workers = int(os.environ.get("GUNICORN_WORKERS", "2"))
worker_class = "sync"
timeout = 60
graceful_timeout = 30
max_requests = 1000
max_requests_jitter = 100
accesslog = "-"
errorlog = "-"
capture_output = True
# Evita registrar query strings con términos de búsqueda/datos personales.
access_log_format = '%(h)s %(t)s "%(m)s %(U)s %(H)s" %(s)s %(L)s'
forwarded_allow_ips = "127.0.0.1"
