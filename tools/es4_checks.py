"""Ejecución reproducible de controles locales, sin usar la base de operación."""
import argparse
import ast
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fase", choices=["baseline", "final", "deploy"])
    args = parser.parse_args()
    evidence = ROOT / "pruebas" / "es4"
    evidence.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(POSTGRES_HOST="127.0.0.1", POSTGRES_TEST_DB="test_vetgestion_es4_20261211",
               DJANGO_DEBUG="True", DJANGO_SSL="False")
    if args.fase == "final":
        env["POSTGRES_TEST_TEMPLATE"] = "template_vetgestion_es4_20261211"
    if args.fase == "deploy":
        env.update(DJANGO_DEBUG="False", DJANGO_SSL="True",
                   DJANGO_HSTS_SUBDOMAINS="True", DJANGO_HSTS_PRELOAD="True",
                   DJANGO_SECRET_KEY=secrets.token_urlsafe(64),
                   DJANGO_ALLOWED_HOSTS="localhost", DJANGO_CSRF_TRUSTED_ORIGINS="https://localhost")
        command = [sys.executable, "manage.py", "check", "--deploy", "--fail-level", "WARNING"]
    else:
        command = [sys.executable, "manage.py", "test", "vetgestion", "--noinput", "-v", "2"]
    result = subprocess.run(command, cwd=ROOT / "app", env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    text = result.stdout + result.stderr
    for ext in ("txt", "json"):
        previous = evidence / f"{args.fase}.{ext}"
        if previous.exists():
            previous.rename(evidence / f"{args.fase}_anterior_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}")
    (evidence / f"{args.fase}.txt").write_text(text, encoding="utf-8")
    inventory = {}
    for file in sorted((ROOT / "app/vetgestion/tests").glob("test_*.py")):
        tree = ast.parse(file.read_text(encoding="utf-8-sig"))
        inventory[file.name] = [f"{node.name}.{method.name}" for node in tree.body if isinstance(node, ast.ClassDef)
                                for method in node.body if isinstance(method, ast.FunctionDef) and method.name.startswith("test_")]
    meta = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "comando": command[1:],
            "exit_code": result.returncode, "base_pruebas": env["POSTGRES_TEST_DB"],
            "host": env["POSTGRES_HOST"], "inventario": inventory,
            "plantilla": env.get("POSTGRES_TEST_TEMPLATE", "template_vetgestion"),
            "metodos": sum(map(len, inventory.values()))}
    (evidence / f"{args.fase}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{args.fase}: exit_code={result.returncode}; métodos={meta['metodos']}; evidencia={evidence / (args.fase + '.txt')}")
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
