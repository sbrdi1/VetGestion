"""Verifica en Chromium marcas de obligatorio y errores visibles del servidor."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
routes = ["/propietarios/nuevo/", "/mascotas/nueva/", "/agenda/nueva/", "/ficha/4/atencion/", "/ficha/4/vacuna/", "/usuarios/nuevo/"]
results = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=r"C:\Users\X1\AppData\Local\ms-playwright\chromium-1243\chrome-win64\chrome.exe")
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    page.goto("http://127.0.0.1:8014/entrar/")
    page.get_by_label("Usuario", exact=True).fill("admin")
    page.get_by_label("Contraseña", exact=True).fill("Admin2026*")
    page.get_by_role("button", name="Ingresar al sistema").click()
    page.wait_for_url("http://127.0.0.1:8014/")
    for route in routes:
        page.goto("http://127.0.0.1:8014" + route)
        required = page.locator("label.campo-obligatorio").count()
        form = page.locator("main form[method=post]").last
        form.evaluate("el => el.noValidate = true")
        form.locator('button[type="submit"]').click()
        page.wait_for_load_state("domcontentloaded")
        errors = page.locator("main .text-danger").all_text_contents()
        results.append({"ruta": route, "campos_marcados_obligatorios": required, "errores_visibles": errors, "aprobado": required > 0 and bool(errors)})
        assert results[-1]["aprobado"], results[-1]
        if route == "/usuarios/nuevo/":
            page.screenshot(path=str(ROOT / "capturas/es4/errores_usuario.png"), full_page=True)
    browser.close()
(ROOT / "pruebas/es4/formularios.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("Seis formularios de negocio: campos obligatorios y errores del servidor visibles, OK")
