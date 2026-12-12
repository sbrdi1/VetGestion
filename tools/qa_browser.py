"""QA real Chromium contra servidor_qa.py; datos sintéticos y evidencia local."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta, datetime, timezone
import json
from pathlib import Path
import statistics
import time
import uuid
from urllib.request import Request, urlopen
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "pruebas/es4"
SHOTS = ROOT / "capturas/es4"
BASE = "http://127.0.0.1:8014"


def main():
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    marker = "Evidencia ES4 navegador " + uuid.uuid4().hex[:6]
    SHOTS.mkdir(parents=True, exist_ok=True)
    report = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "url_local": BASE,
              "console_errors": [], "page_errors": [], "network_failures": [], "http_errors": [],
              "pantallas": [], "responsive": [], "flujos": []}
    cookies_by_role = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=r"C:\Users\X1\AppData\Local\ms-playwright\chromium-1243\chrome-win64\chrome.exe", headless=True)
        for role, password in (("admin", "Admin2026*"), ("recepcion", "Recepcion2026*"), ("veterinario", "Veterinario2026*")):
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            page.on("console", lambda msg: report["console_errors"].append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
            page.on("requestfailed", lambda req: report["network_failures"].append({"url": req.url, "error": req.failure}))
            page.on("response", lambda res: report["http_errors"].append({"url": res.url, "status": res.status}) if res.status >= 400 else None)
            page.goto(BASE + "/entrar/")
            if role == "admin":
                report["login_dom"] = page.locator("input:not([type=hidden]),button").evaluate_all("els => els.map(e => ({tag:e.tagName,name:e.name,text:e.textContent.trim()}))")
                page.screenshot(path=str(SHOTS / "01_login.png"), full_page=True)
            page.get_by_label("Usuario", exact=True).fill(role)
            page.get_by_label("Contraseña", exact=True).fill(password)
            page.get_by_role("button", name="Ingresar al sistema").click()
            page.wait_for_url(BASE + "/")
            cookies_by_role[role] = "; ".join(f"{c['name']}={c['value']}" for c in context.cookies())
            routes = ["/", "/propietarios/", "/mascotas/", "/agenda/", "/propietarios/nuevo/", "/mascotas/nueva/", "/agenda/nueva/"]
            if role == "admin":
                routes += ["/reportes/", "/usuarios/", "/usuarios/nuevo/", "/actividad/", "/ficha/4/", "/ficha/4/atencion/", "/ficha/4/vacuna/"]
            elif role == "veterinario":
                routes += ["/ficha/4/", "/ficha/4/atencion/", "/ficha/4/vacuna/"]
            for index, route in enumerate(routes):
                response = page.goto(BASE + route)
                assert response.status == 200, (role, route, response.status)
                assert page.locator("h1").count(), (role, route, "sin encabezado")
                report["pantallas"].append({"rol": role, "ruta": route, "status": response.status, "titulo": page.title()})
                if role == "admin":
                    name = f"admin_{index:02}_{route.strip('/').replace('/', '_') or 'panel'}.png"
                    page.screenshot(path=str(SHOTS / name), full_page=True)
            for width in (360, 390, 768, 1440):
                page.set_viewport_size({"width": width, "height": 900})
                for route in (["/", "/propietarios/", "/mascotas/", "/agenda/", "/usuarios/", "/usuarios/nuevo/", "/reportes/", "/ficha/4/"] if role == "admin" else ["/"]):
                    page.goto(BASE + route)
                    size = page.evaluate("({viewport:innerWidth,document:document.documentElement.scrollWidth,main:document.querySelector('main').getBoundingClientRect().width})")
                    report["responsive"].append({"rol": role, "ruta": route, "width": width, **size, "sin_desborde": size["document"] <= width})
                    if width == 360 and role == "admin" and route in ("/", "/agenda/", "/usuarios/nuevo/"):
                        page.screenshot(path=str(SHOTS / f"movil360_{route.strip('/').replace('/','_') or 'panel'}.png"), full_page=True)
            page.set_viewport_size({"width": 1440, "height": 1000})
            if role == "recepcion":
                # La navegación por rol no debe ofrecer el acceso a ficha clínica.
                page.goto(BASE + "/mascotas/?q=Luna")
                assert page.locator('a[href^="/ficha/"]').count() == 0
                page.screenshot(path=str(SHOTS / "recepcion_sin_ficha.png"), full_page=True)
                report["flujos"].append("Recepción sin enlaces clínicos en resultados de búsqueda")
                future = (date.today() + timedelta(days=120)).isoformat()
                page.goto(BASE + "/agenda/nueva/")
                page.locator('[name="mascota"]').select_option("4")
                page.locator('[name="profesional"]').select_option("2")
                page.locator('[name="fecha"]').fill(future)
                page.locator('[name="hora"]').fill("14:00")
                page.locator('[name="duracion_min"]').fill("30")
                page.locator('[name="motivo"]').fill(marker)
                page.locator('button[type="submit"]').last.click()
                page.wait_for_url(BASE + "/agenda/?fecha=" + future)
                assert page.get_by_text(marker, exact=False).count()
                page.screenshot(path=str(SHOTS / "cita_futura_visible.png"), full_page=True)
                card = page.locator(".franja-agenda").filter(has_text=marker)
                card.locator('select[name="estado_id"]').select_option(label="Cancelada")
                card.get_by_role("button", name="Cambiar estado").click()
                assert page.get_by_role("heading", name="Confirmar cancelación").count()
                page.screenshot(path=str(SHOTS / "confirmar_cancelacion.png"), full_page=True)
                page.get_by_role("link", name="Volver sin cancelar").click()
                card = page.locator(".franja-agenda").filter(has_text=marker)
                assert card.locator(".badge").inner_text() == "Agendada"
                card.locator('select[name="estado_id"]').select_option(label="Cancelada")
                card.get_by_role("button", name="Cambiar estado").click()
                page.get_by_role("button", name="Sí, cancelar cita").click()
                page.wait_for_url(BASE + "/agenda/?fecha=" + future)
                assert page.locator(".franja-agenda").filter(has_text=marker).locator(".badge").inner_text() == "Cancelada"
                report["flujos"].append("Alta de cita futura → agenda correcta → volver sin cancelar conserva estado → confirmación cancela")
            page.get_by_role("button", name="Cerrar sesión").click()
            page.wait_for_url(BASE + "/entrar/")
            page.goto(BASE + "/agenda/")
            assert "/entrar/" in page.url
            report["flujos"].append(f"Login, navegación y logout de {role}")
            # Cookies de rendimiento tienen que seguir vigentes: nueva sesión por rol.
            page.get_by_label("Usuario", exact=True).fill(role)
            page.get_by_label("Contraseña", exact=True).fill(password)
            page.get_by_role("button", name="Ingresar al sistema").click()
            page.wait_for_url(BASE + "/")
            cookies_by_role[role] = "; ".join(f"{c['name']}={c['value']}" for c in context.cookies())
            context.close()
        browser.close()
    def measure(role):
        samples = []
        for i in range(21):
            start = time.perf_counter()
            with urlopen(Request(BASE + "/mascotas/?q=Luna", headers={"Cookie": cookies_by_role[role]}), timeout=10) as res:
                data = res.read()
                assert res.status == 200 and b"Luna" in data
            if i:
                samples.append((time.perf_counter() - start) * 1000)
        return {"rol": role, "repeticiones": 20, "mediana_ms": statistics.median(samples),
                "p95_ms": sorted(samples)[18], "max_ms": max(samples)}
    with ThreadPoolExecutor(max_workers=3) as pool:
        report["rendimiento"] = list(pool.map(measure, cookies_by_role))
    report["aprobado"] = not any(report[k] for k in ("console_errors", "page_errors", "network_failures", "http_errors")) and all(r["sin_desborde"] for r in report["responsive"])
    existing = OUT / "navegador.json"
    if existing.exists():
        existing.rename(OUT / f"navegador_anterior_{datetime.now().strftime('%H%M%S')}.json")
    existing.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("aprobado", "console_errors", "page_errors", "network_failures", "rendimiento")}, ensure_ascii=False, indent=2))
    assert report["aprobado"], "Ver informe de navegador: errores o desbordes"


if __name__ == "__main__":
    main()
