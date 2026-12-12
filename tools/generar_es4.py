"""Genera documentación e informe ES4 desde evidencia real y plantilla INACAP.

Requiere python-docx y Pillow. No modifica informes anteriores sin guardar copia.
Los PDF y el índice paginado se actualizan después con exportar_word.ps1.
"""
import ast
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vetgestion_project.settings")
import django
django.setup()
from django.apps import apps
from vetgestion import servicios
from vetgestion.permisos import MATRIZ_PERMISOS

EVIDENCE = ROOT / "pruebas/es4"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def write(path, text):
    (ROOT / path).write_text(text.strip() + "\n", encoding="utf-8")


def table(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"] + ["| " + " | ".join(str(v).replace("|", "/").replace("\n", " ") for v in row) + " |" for row in rows])


TRACE = [
    ("HU01-CA1", "Rechaza credenciales incorrectas", "test_credenciales_invalidas_no_inician_sesion", "Suite"),
    ("HU01-CA2", "Usuario válido accede al panel", "test_sesion_iniciada_llega_al_panel", "Suite/navegador"),
    ("HU01-CA3", "Logout bloquea pantallas privadas", "test_hu01_ca3_logout_bloquea_acceso", "Suite/navegador"),
    ("HU02-CA1", "Nombre y teléfono obligatorios", "test_hu02_ca1_campos_obligatorios", "Suite/formularios"),
    ("HU02-CA2", "Formato de correo y teléfono", "test_hu02_ca2_correo_y_telefono_invalidos", "Suite"),
    ("HU02-CA3", "Consultar y actualizar propietario", "test_hu02_ca3_actualiza_y_consulta", "Suite"),
    ("HU03-CA1", "Propietario existente", "test_hu03_ca1_rechaza_propietario_inexistente", "Suite"),
    ("HU03-CA2", "Nombre, especie y propietario obligatorios", "test_hu03_ca2_campos_obligatorios", "Suite/formularios"),
    ("HU03-CA3", "Editar sin perder historial", "test_hu03_ca3_edicion_conserva_historial", "Suite"),
    ("HU04-CA1", "Buscar por nombre, propietario o microchip", "test_hu04_ca1_busqueda_nombre_propietario_microchip", "Suite"),
    ("HU04-CA2", "Respuesta en máximo tres segundos", "60 búsquedas, 3 sesiones concurrentes; 20 por rol", "navegador.json, alcance local"),
    ("HU04-CA3", "Abrir ficha desde resultado", "test_hu04_ca3_enlace_resultado_abre_ficha", "Suite; rol autorizado"),
    ("HU05-CA1", "Mascota, profesional, fecha, hora y motivo", "test_hu05_ca1_rechaza_campos_faltantes / test_agenda_una_cita_disponible", "Suite"),
    ("HU05-CA2", "Evita horarios solapados", "test_rechaza_una_cita_con_horario_solapado y dos conexiones competidoras", "Suite/concurrencia.json"),
    ("HU05-CA3", "Cita futura visible al guardar", "test_hu05_ca3_cita_futura_visible_inmediatamente", "Suite/cita_futura_visible.png"),
    ("HU06-CA1", "Reagendar a un bloque libre", "test_hu06_ca1_reagenda_y_libera_bloque_anterior", "Suite"),
    ("HU06-CA2", "Confirmación antes de cancelar", "test_hu06_ca2_ca3_cancelacion_exige_confirmacion_y_muestra_estado", "Suite/navegador"),
    ("HU06-CA3", "Nuevo estado visible en agenda", "test_hu06_ca2_ca3_cancelacion_exige_confirmacion_y_muestra_estado", "Suite/navegador"),
    ("HU07-CA1", "Historial desde atención más reciente", "test_historial_consolida_atenciones_y_vacunas", "Suite"),
    ("HU07-CA2", "Diagnóstico y fecha obligatorios", "test_hu07_ca2_diagnostico_y_fecha_obligatorios", "Suite/formularios"),
    ("HU07-CA3", "Vínculo a mascota y profesional", "test_la_atencion_se_guarda_en_la_mascota_de_la_url / test_el_veterinario_no_puede_registrar_a_nombre_de_otro_profesional", "Suite"),
    ("HU08-CA1", "Vacuna, aplicación y próxima dosis", "test_registra_una_vacuna_con_proxima_dosis", "Suite"),
    ("HU08-CA2", "Vacuna concreta visible en ficha", "test_hu08_ca2_datos_vacuna_en_ficha", "Suite"),
    ("HU08-CA3", "Alertas en límites 0, 30 y 31 días", "test_hu08_ca3_limites_cero_treinta_treintayuno", "Suite"),
    ("HU09-CA1", "Filtrar período inclusivo", "test_hu09_ca1_ca2_periodo_y_totales_controlados", "Suite"),
    ("HU09-CA2", "Totales de mascotas y atenciones", "test_hu09_ca1_ca2_periodo_y_totales_controlados", "Suite"),
    ("HU09-CA3", "Reportes solo con permiso", "test_recepcion_no_accede_a_los_reportes / PruebaAutorizacionPorRol", "Suite 403"),
    ("HU10-CA1", "Funciones principales desde 360 px", "40 verificaciones de ancho; 360, 390, 768 y 1440 px", "navegador.json/capturas"),
    ("HU10-CA2", "Obligatorios y errores visibles", "6 formularios renderizados con envío inválido", "formularios.json/errores_usuario.png"),
    ("HU10-CA3", "Menús, botones y colores consistentes", "Inspección visual de capturas, base y patrón Bootstrap compartidos", "contacto_pantallas.jpg y capturas originales"),
]


def load_results():
    meta = json.loads(read("pruebas/es4/final.json"))
    output = read("pruebas/es4/final.txt")
    assert meta["exit_code"] == 0 and re.search(r"\nOK\s*\n", output)
    n, duration = re.search(r"Ran (\d+) tests in ([\d.]+)s", output).groups()
    assert int(n) == meta["metodos"] == 129
    browser = json.loads(read("pruebas/es4/navegador.json"))
    assert browser["aprobado"]
    return meta, browser, duration


def documentation(meta, browser, duration):
    counts = [(file, len(methods)) for file, methods in meta["inventario"].items()]
    perf = [(r["rol"], 20, f"{r['mediana_ms']:.1f}", f"{r['p95_ms']:.1f}", f"{r['max_ms']:.1f}") for r in browser["rendimiento"]]
    content = f"""# Cierre técnico ES4 — VetGestión

Estudiante: Sebastián Bardi. Docente: Patricio Araya. Carrera: Analista Programador. Asignatura: Taller de Diseño y Desarrollo de Soluciones. Entrega: 12/12/2026.

## 1. Alcance y fuentes

Se recuperó el plan `09_fase_4_plan_pruebas.md`: conserva **10 historias y 30 criterios**, contrastados con sus tablas HU01–HU10. Se inspeccionaron código Python, modelos, servicios, permisos, formularios, rutas, plantillas, estáticos, migración inicial, SQL, README, documentación, pruebas e informes existentes. El inventario de clases se genera desde los modelos reales; las interfaces y cinco capas se conservaron.

Antes de modificar se ejecutó `git status --short --branch`: había 16 archivos modificados y archivos nuevos de fases anteriores. Se mantuvieron esos cambios y los informes previos. No se hicieron commits ni push. El informe ES4 anterior se guarda con hash en `informes/anteriores/` antes de generar la versión nueva.

La plantilla oficial disponible es `plantillas/Plantilla_Informe_4.docx`; sus objetivos y las cinco referencias de evaluación aportadas por el estudiante se relacionan en este cierre. No se encontró una rúbrica oficial adicional con ponderaciones detalladas: esa parte requiere contraste docente, no se inventa una calificación.

## 2. Hallazgos y correcciones

{table(['ID','Hallazgo','Corrección / evidencia'], [
('HT-RUT-01','Pesos 2/1 incorrectos','Módulo 11 con ciclo 2..7; vectores 12345678-5, 9876543-3, 6-K y 14-0.'),
('H-01','Agenda abría hoy tras cita futura','Redirección conserva fecha al crear, editar y cambiar estado.'),
('H-02','Cancelación sin confirmación','Pantalla intermedia obligatoria en servidor; volver no modifica la cita.'),
('H-03 / RF02','No existía creación de usuarios','Nuevo formulario administrativo, validadores Django, hash y perfil profesional automático.'),
('ES4-01','Filtros no numéricos podían causar error','Conversión segura en propietarios/agenda.'),
('ES4-02','Desglose de reportes ignoraba período','Citas por estado y atenciones por profesional usan las mismas fechas.'),
('ES4-03','Inicialización SQL eliminaba objetos/datos','Scripts 01/02 ahora rechazan objetos/datos existentes; comando inicial transaccional.'),
('ES4-04','fake-initial omitía tablas de permisos M2M','inicializar_bd crea las relaciones faltantes de AbstractUser.'),
('ES4-05','RUT sintéticos de seed incorrectos','Corregidos los seis verificadores del SQL para bases nuevas; base local existente sin cambios.'),
('ES4-06','Errores SQL podían mostrarse al usuario','Servicio limita mensajes de negocio y usa un aviso genérico para otros errores de BD.'),
('ES4-07','Bitácora de citas copiaba observaciones','El trigger registra ID del estado, sin texto libre.'),
('ES4-08','Sin configuración Linux completa','Gunicorn, proxy TLS, systemd, SSL PostgreSQL, logs y scripts de respaldo.'),
('ES4-09','Nuevo formulario fallaba con duplicado','Regresión detectó None en username; corregido y suite repetida.'),
('ES4-10','Consola navegador detectó favicon 404','Icono local incluido; recorrido repetido sin errores.'),
('ES4-11','Cuentas demo visibles en producción','Se ocultan con DEBUG=False; instalación productiva no carga usuarios de ejemplo.'),
('ES4-12','Solapamiento concurrente o al reactivar','Migración 0002/trigger: dos sesiones compiten, una sola reserva persistida; regresión de reactivación.'),
('ES4-13','Fecha UTC distinta del día clínico','Fallo real al cruzar medianoche UTC: SQL y Django usan America/Santiago; migración 0003.'),
])}

## 3. Ejecución del plan de pruebas (2.1.5)

La línea base descubrió y ejecutó **102 pruebas, todas aprobadas**, en 325,134 s. No detectaba las brechas anteriores porque sus aserciones eran insuficientes (por ejemplo, generaban el RUT esperado con el propio algoritmo erróneo). Se añadieron 27 casos de regresión/aceptación; una ejecución intermedia de 127 tuvo 126 aprobadas y 1 error en el formulario nuevo. Tras corregirla, 127 casos pasaron; se añadieron dos regresiones para reactivación de citas y el estado No asistió. La primera corrida de 129 tuvo 128 aprobadas y un fallo de alertas al cambiar el día UTC; se corrigió la fecha clínica y se repitió. Las salidas intermedias se conservan con sufijo anterior. Resultado final:

{table(['Ejecutadas','Aprobadas','Fallos','Errores','Omitidas','Duración (s)'], [(129,129,0,0,0,duration)])}

{table(['Archivo','Métodos reales'], counts)}

La fecha real de ejecución final (UTC) es {meta['fecha_utc']}. El archivo JSON lista cada método y el comando. La duración corresponde a esa corrida, no a una estimación. No se mide cobertura de líneas ni se afirma ausencia absoluta de defectos.

## 4. Entorno y aislamiento

Python 3.12.10, Django 5.2.17 y PostgreSQL 17.11 local (Windows). Base automatizada `{meta['base_pruebas']}`, creada desde `{meta.get('plantilla', 'vetgestion_es4_qa_20261211')}`; Django revierte transacciones y destruye exclusivamente la base `test_` al finalizar. La plantilla ES4 se construye desde esquema/fixtures sintéticos del repositorio, no desde pacientes de operación. El navegador usa otra base `vetgestion_es4_qa_20261211`. Los cambios de UI no alteran la plantilla; la base operacional `vetgestion` se conserva.

Reproducción local: `python tools/preparar_qa.py`, luego `python tools/es4_checks.py final`. Se requiere rol de QA con CREATEDB; no conceder ese privilegio al rol productivo. Para navegador iniciar `python tools/servidor_qa.py` y ejecutar `tools/qa_browser.py` y `tools/qa_formularios.py`; Chromium/Playwright son herramientas de QA, no dependencias del servicio. La ruta de Chromium en esos scripts corresponde a esta estación y debe adaptarse en otra máquina.

## 5. Funcionales, integrales, sistema, seguridad y base de datos

Las pruebas funcionales verifican entradas positivas/negativas, login/logout, propietarios, mascotas, citas futuras, reagendamiento/cancelación, ficha, vacunas, reportes y alta de usuarios. Las integrales usan ORM y funciones reales PostgreSQL: disponibilidad, historial unificado, resumen, búsqueda, auditoría y validación de mascota activa. La edición de mascota conserva los identificadores de atenciones y vacunas.

Seguridad: sesión obligatoria, 403 por rol, CSRF con Client(enforce_csrf_checks=True), vínculo de mascota por URL y profesional por sesión, privacidad clínica de recepción, no auto-desactivación administrativa y mensajes genéricos ante errores de integridad. Se corrigen los casos del RUT que antes validaban resultados incorrectos. La autorización técnica no equivale a una auditoría externa ni a un pentest completo.

La instalación nueva y la restauración se probaron realmente en dos bases locales vacías: `vetgestion_es4_instalacion_tz_20261211` y `vetgestion_es4_restauracion_tz_20261211`. Se comprobaron 3 roles, 6 estados, 5 especies, tablas internas, cero usuarios/pacientes demo, las tres migraciones, tres triggers restaurados y rechazo a reinicializar. `configuracion.json` registra check, migraciones sin cambios de modelo pendientes, collectstatic, backup real y sintaxis Bash. El dump privado no se distribuye.

## 6. Navegador y rendimiento local

Se verificaron {len(browser['pantallas'])} respuestas 200 por pantallas/rol y {len(browser['responsive'])} mediciones de ancho. Chromium no registró errores de consola, excepciones de página ni solicitudes fallidas en la ejecución final. Se guardaron capturas reales de la aplicación; seis formularios mostraron errores de servidor y marcas de campo obligatorio. Las respuestas 403 de la suite son resultados esperados, no pantallas que debieran devolver 200.

{table(['Rol','Repeticiones','Mediana ms','p95 ms','Máximo ms'], perf)}

Tres sesiones autenticadas concurrentes, una por rol, búsqueda `Luna`, una consulta de calentamiento y 20 repeticiones por sesión; dataset inicial de 10 mascotas y 6 propietarios, con citas sintéticas añadidas por el recorrido. El p95 usa rango más próximo (posición 19 de 20). Todas las observaciones locales estuvieron bajo 3000 ms. No es prueba de capacidad VPS ni de grandes volúmenes; debe repetirse con carga/datos representativos antes de fijar SLA.

## 7. Documentación y entrega (2.1.6)

Documento técnico de clases y servicios: `12_documentacion_tecnica_es4.md`. Manual de usuario actualizado: `02_manual_usuario.md`. Instalación Linux de 17 pasos: `deploy/INSTALACION_VPS.md`. Plan de mantención: `13_mantencion_es4.md`. Diagrama del modelo completo en `diagramas/es4_clases.puml` y dos láminas PNG legibles. Se entregan versiones PDF de manuales y el informe DOCX/PDF con portada oficial, índice actualizado y numeración.

## 8. Operación, mantención y exposición (2.1.7–2.1.9)

El plan define correctivo, preventivo, adaptativo y perfectivo; responsables propuestos, frecuencia, prioridad, evidencia y reversión. El protocolo de modificación registra solicitud, impacto, criterios, estimación, versión y aceptación. El guion `14_exposicion_es4.md` organiza una demostración de 10 minutos. La exposición y aceptación formal de la clínica están pendientes y no se presentan como realizadas.

Variables/criterios trazables: rol de usuario, fecha/hora/duración, RUT estándar, vínculo de mascota/profesional, intervalo inclusivo de reportes, alerta 0–30 días, anchos 360/390/768/1440, latencia local y estado de infraestructura. Cada resultado tiene fuente; se mantienen separados los objetivos operacionales y las mediciones reales.

## 9. Despliegue pendiente y límites conocidos

Cris debe configurar Ubuntu, PostgreSQL/Neon, roles separados, dominio, systemd, Nginx y Certbot, programar respaldos, verificar recuperación y entregar URL HTTPS. Se preparó referencia con DEBUG=False, hosts/orígenes explícitos, TLS PostgreSQL y logs. `check --deploy` pasó sin advertencias en un entorno de referencia con HSTS/subdominios/preload activos; el ejemplo operativo inicia HSTS de forma gradual y deja W005/W021 hasta que Cris decida esas opciones. Ninguna advertencia se silencia en el código.

No se han ejecutado apt, Nginx, systemd ni Certbot en Linux; aquí se comprobó sintaxis de scripts, configuración Django y flujos sobre PostgreSQL local. Neon no fue conectado ni contratado. Se agregó la migración 0002 con un tercer trigger que serializa escrituras por profesional y rechaza solapamiento también en edición/reactivación. Dos conexiones PostgreSQL reales compitieron por el mismo bloque: una confirmó y otra fue rechazada, persistiendo una sola reserva (`concurrencia.json`). Esto verifica ese escenario local de concurrencia; no certifica capacidad ni todos los niveles de aislamiento de un proveedor externo.

## 10. Cumplimiento y fuentes de evidencia

{table(['Indicador aportado','Respuesta','Evidencia / condición'], [
('2.1.5 Plan de pruebas','Ejecutado; 129/129 y regresión documentada','final.txt/json, navegador.json, formularios.json, matriz'),
('2.1.6 Documentación','Técnica, clases, diagramas, instalación y usuario','docs, deploy, manuales PDF e informe'),
('2.1.7 Mantención','Cuatro tipos y protocolo de cambios','13_mantencion_es4.md'),
('2.1.8 Exposición','Informe y guion preparados; presentación pendiente','14_exposicion_es4.md; no se inventan asistentes'),
('2.1.9 Información, variables y criterios','10 HU / 30 CA, entorno, datos y límites explícitos','11_trazabilidad_es4.md y metadatos'),
])}
"""
    write("docs/10_cierre_es4.md", content)
    trace_rows = [(id_, description, method, "Verificado localmente", evidence) for id_, description, method, evidence in TRACE]
    write("docs/11_trazabilidad_es4.md", "# Matriz de trazabilidad ES4 — 10 historias / 30 criterios\n\n"
          "Fuente: tablas de criterios del plan anterior, basadas en la Sumativa 1. Se mantiene el inventario original; RF02/usuarios y auditoría se registran como requisitos adicionales, no como historias nuevas.\n\n"
          + table(["ID", "Criterio", "Prueba o método", "Resultado técnico", "Evidencia"], trace_rows)
          + "\n\nResultado: 30 criterios con verificación técnica local. Esto no equivale a aceptación firmada de la clienta, certificación de concurrencia ni validación VPS. HU04-CA2 se limita al dataset/medición descritos en el cierre; HU10 se verificó en Chromium, no en todos los navegadores. La consistencia visual se acompaña de capturas que deben revisarse antes de publicar.\n\n"
          "RF02: alta administrativa, contraseña robusta/duplicados, hash, perfil veterinario y denegación a otros roles, probados en test_es4.py. Auditoría y CSRF: test_seguridad.py y test_servicios.py.\n")
    models = list(apps.get_app_config("vetgestion").get_models())
    tech = ["# Documentación técnica y de clases ES4", "## 1. Arquitectura real", "Se preservan las cinco capas: presentación (templates/static), control (urls/views/forms/permisos), servicios (servicios.py), modelo/persistencia (models/ORM) y datos (PostgreSQL). MVT relaciona Model con modelos, Template con presentación y View con coordinación de solicitudes. La configuración es transversal. Las vistas emplean ORM para consultas simples y servicios para funciones SQL; las capas no implican que todas las peticiones deban atravesarlas estrictamente en cadena.",
            "## 2. Clases del dominio", "Inventario generado desde Django; las relaciones indican PROTECT/SET_NULL según models.py. Usuario hereda AbstractUser; Profesional está asociado por OneToOne, no por herencia."]
    puml = ["@startuml", "hide circle", "skinparam classAttributeIconSize 0", "skinparam shadowing false"]
    for model in models:
        tech.append("### " + model.__name__ + " — tabla " + model._meta.db_table)
        rows = []
        puml.append("class " + model.__name__ + " {")
        for field in model._meta.fields:
            target = field.remote_field.model.__name__ if field.is_relation else ""
            properties = ("PK " if field.primary_key else "") + ("NULL " if field.null else "NOT NULL ") + ("UNIQUE " if field.unique else "")
            if target:
                properties += "→ " + target + "; " + field.remote_field.on_delete.__name__
            elif getattr(field, "max_length", None):
                properties += f"máximo {field.max_length}"
            rows.append((field.name, target or field.get_internal_type(), properties))
            puml.append(f"  +{field.name} : {target or field.get_internal_type()}")
        puml.append("}")
        methods = [name for name, obj in vars(model).items() if isinstance(obj, property) or (callable(obj) and not name.startswith("_") and name not in ("DoesNotExist", "MultipleObjectsReturned"))]
        tech += [table(["Campo", "Tipo", "Regla/relación"], rows), "Comportamiento propio: " + (", ".join(methods) or "métodos ORM heredados y representación __str__.")]
    for model in models:
        for field in model._meta.fields:
            if field.is_relation:
                left = "0..1" if field.null else "1"
                right = "0..1" if field.one_to_one else "0..*"
                puml.append(f'{field.remote_field.model.__name__} "{left}" -- "{right}" {model.__name__} : {field.name}')
    puml += ["note bottom of Usuario : Hereda AbstractUser; autenticación Django y rol de negocio.", "@enduml"]
    write("diagramas/es4_clases.puml", "\n".join(puml))
    tech += ["## 3. Servicios", table(["Función", "Responsabilidad"], [(name, (obj.__doc__ or "").strip().replace("\n", " ")) for name, obj in vars(servicios).items() if callable(obj) and getattr(obj, "__module__", "") == servicios.__name__ and not name.startswith("_")]),
             "## 4. Control, formularios y autorización", "PropietarioForm valida RUT módulo 11 y teléfono; MascotaForm valida nombre, fecha, peso y microchip; CitaForm valida fecha/duración y solapamiento al editar; AtencionForm vincula cita a mascota; VacunaForm valida fechas; UsuarioCrearForm aplica UserCreationForm, unicidad y límites del esquema SQL. Recurso usuarios restringe alta y edición a administración. Las escrituras se realizan en transacciones. La cancelación exige POST y confirmación explícita en servidor.",
             table(["Recurso", "Administrador", "Veterinario", "Recepción"], [(r["recurso"], r["administrador"], r["veterinario"], r["recepcion"]) for r in MATRIZ_PERMISOS]),
             "## 5. Datos, migraciones y contratos", "12 tablas del dominio, 2 vistas, 6 funciones de negocio y 3 triggers: auditoría, validación de atención e integridad de agenda. La migración 0002 instala bd/06_integridad_agenda.sql con bloqueo por profesional, intervalos fecha/hora completos y exclusión de Cancelada/No asistió. El alta respeta los límites SQL username 60, nombres 80 y email 120. La migración inicial se registra fake-initial después del esquema; inicializar_bd agrega M2M ausentes. No hay cambios de modelo pendientes según makemigrations --check. Actualizaciones usan migrate con respaldo y rol propietario, no inicializar_bd.",
             "## 6. Configuración y despliegue", "Variables y procedimientos detallados en deploy/INSTALACION_VPS.md y .env.production.example. No hay uploads multimedia. Los estáticos se recopilan para Nginx; Django/Gunicorn usan journal. El archivo de entorno local existente no se modifica. El ejemplo Linux configura rol de aplicación sin propiedad de tablas, con bitácora append-only y funciones revocadas a PUBLIC.",
             "## 7. Límites y cambios futuros", "Ver sección 9 del cierre: falta validar infraestructura pública y capacidad con datos reales representativos. La carrera de dos conexiones se comprobó localmente. No existen exportación Excel, inventario, facturación ni recordatorios automáticos; no se presentan como funciones implementadas. La recuperación se comprobó localmente, no en Neon/VPS."]
    write("docs/12_documentacion_tecnica_es4.md", "\n\n".join(tech))
    return content


def diagrams():
    font = ImageFont.truetype(r"C:\Windows\Fonts\calibri.ttf", 26)
    bold = ImageFont.truetype(r"C:\Windows\Fonts\calibrib.ttf", 30)
    groups = [
        ("administracion", ["Rol", "Usuario", "Profesional", "Especialidad", "Propietario", "Especie", "Mascota", "Bitacora"]),
        ("clinica", ["Mascota", "Profesional", "EstadoCita", "Cita", "Atencion", "Vacuna"]),
    ]
    concise = {
        "Rol": ["id: PK", "nombre: unique", "descripcion"],
        "Usuario": ["AbstractUser + rol: FK", "username, password (hash)", "telefono, iniciales"],
        "Profesional": ["usuario: OneToOne nullable", "especialidad: FK nullable", "nombre, apellido, activo"],
        "Especialidad": ["id: PK", "nombre: unique", "descripcion"],
        "Propietario": ["nombre, apellido", "rut: unique, telefono", "email, direccion"],
        "Especie": ["id: PK", "nombre: unique"],
        "Mascota": ["propietario, especie: FK", "nombre, sexo, microchip", "fecha_nacimiento, peso_kg"],
        "Bitacora": ["usuario: FK nullable", "accion, entidad, entidad_id", "detalle, fecha"],
        "EstadoCita": ["id: PK", "nombre: unique, color"],
        "Cita": ["mascota, profesional, estado: FK", "fecha, hora, duracion_min", "motivo, observaciones"],
        "Atencion": ["mascota, profesional: FK", "cita: FK nullable", "fecha, diagnostico, tratamiento"],
        "Vacuna": ["mascota, profesional: FK", "nombre, lote, fecha_aplicacion", "proxima_dosis: nullable"],
    }
    for group, names in groups:
        image = Image.new("RGB", (1500, 1600), "white")
        draw = ImageDraw.Draw(image)
        draw.text((55, 35), "VetGestión · clases " + group + " · ES4", font=bold, fill="#16455f")
        boxes = {}
        for i, name in enumerate(names):
            x = 60 + (i % 2) * 730
            y = 140 + (i // 2) * 325
            boxes[name] = (x, y, x + 650, y + 215)
        relations = []
        for name in names:
            model = apps.get_model("vetgestion", name)
            for field in model._meta.fields:
                if field.is_relation and field.remote_field.model.__name__ in boxes:
                    target = field.remote_field.model.__name__
                    relations.append((name, target, field))
        for i, (source, target, field) in enumerate(relations):
            a, b = boxes[source], boxes[target]
            # Corredores ortogonales fuera de las cajas: ninguna arista cruza
            # otra clase, lo que evita aparentar relaciones transitivas falsas.
            offset = 85 + (i % 4) * 25
            if a[0] == b[0]:
                left = a[0] < 100
                edge = a[0] if left else a[2]
                lane = 18 + i * 4 if left else 1460 + i * 3
                start, end = (edge, a[1] + offset), (edge, b[1] + offset)
            else:
                start = (a[2] if a[0] < b[0] else a[0], a[1] + offset)
                end = (b[0] if a[0] < b[0] else b[2], b[1] + offset)
                lane = 722 + i * 6
            before_end = (lane, end[1])
            draw.line([start, (lane, start[1]), before_end, end], fill="#8797a4", width=3)
            angle = math.atan2(end[1] - before_end[1], end[0] - before_end[0])
            points = [end, (end[0] - 18 * math.cos(angle - .45), end[1] - 18 * math.sin(angle - .45)), (end[0] - 18 * math.cos(angle + .45), end[1] - 18 * math.sin(angle + .45))]
            draw.polygon(points, fill="#8797a4")
        for name, box in boxes.items():
            draw.rounded_rectangle(box, radius=10, fill="#f4f7fa", outline="#1e5f8c", width=4)
            draw.text((box[0] + 22, box[1] + 12), name, font=bold, fill="#16455f")
            draw.line([(box[0], box[1] + 57), (box[2], box[1] + 57)], fill="#1e5f8c", width=2)
            for j, text in enumerate(concise[name]):
                draw.text((box[0] + 22, box[1] + 70 + j * 40), text, font=font, fill="#1f2d3a")
        y = 1470 if len(names) > 6 else 1160
        draw.text((55, y), "Flechas: referencia desde la clase origen a la clase destino.", font=font, fill="#16455f")
        draw.text((55, y + 40), "FK: muchos a uno; OneToOne: uno a cero/uno. Nullable: relación opcional.", font=font, fill="#16455f")
        draw.text((55, y + 80), "Modelo completo, campos y multiplicidades: es4_clases.puml / documentación técnica.", font=font, fill="#16455f")
        image.save(ROOT / f"diagramas/es4_clases_{group}.png")
    # Hoja de contacto de capturas originales para revisión visual conjunta.
    shots = sorted((ROOT / "capturas/es4").glob("admin_*.png"))
    sheet = Image.new("RGB", (1440, math.ceil(len(shots) / 3) * 355), "#e8edf3")
    draw = ImageDraw.Draw(sheet)
    for i, file in enumerate(shots):
        image = Image.open(file).convert("RGB")
        image.thumbnail((465, 315))
        x, y = (i % 3) * 480, (i // 3) * 355
        sheet.paste(image, (x, y))
        draw.text((x + 4, y + 319), file.stem[:34], font=ImageFont.truetype(r"C:\Windows\Fonts\calibri.ttf", 19), fill="#16455f")
    sheet.save(ROOT / "capturas/es4/contacto_pantallas.jpg", quality=90)


def styles(doc):
    for section in doc.sections:
        section.page_width, section.page_height = Inches(8.5), Inches(11)
        section.top_margin = section.bottom_margin = section.left_margin = section.right_margin = Cm(2.5)
    for name, size in (("Normal", 11), ("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 12), ("Title", 22)):
        if name not in doc.styles:
            doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style = doc.styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.bold = name.startswith("Heading")
        style.paragraph_format.space_after = Pt(7)
        if name.startswith("Heading"):
            outline = OxmlElement("w:outlineLvl")
            outline.set(qn("w:val"), str(int(name[-1]) - 1))
            style.element.get_or_add_pPr().append(outline)
        if name == "Normal":
            style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            style.paragraph_format.line_spacing = 1
    if "List Bullet" not in doc.styles:
        doc.styles.add_style("List Bullet", WD_STYLE_TYPE.PARAGRAPH)
    if "Table Grid" not in doc.styles:
        doc.styles.add_style("Table Grid", WD_STYLE_TYPE.TABLE)
    footer = doc.sections[0].footer
    for p in footer.paragraphs:
        p.clear()
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.add_run("VetGestión · Sebastián Bardi · ES4 | ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    p._p.append(field)


def add_table(doc, headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = OxmlElement("w:" + edge)
        for key, value in (("val", "single"), ("sz", "4"), ("color", "B8C6D1")):
            border.set(qn("w:" + key), value)
        borders.append(border)
    t._tbl.tblPr.append(borders)
    for cell, text in zip(t.rows[0].cells, headers):
        cell.text = str(text)
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for row in rows:
        for cell, text in zip(t.add_row().cells, row):
            cell.text = str(text)
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        trPr.append(cant_split)
        for cell in row.cells:
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    doc.add_paragraph()


def clean_text(text):
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text).replace("**", "").replace("`", "")


def markdown(doc, source, heading_offset=0):
    lines = source.splitlines()
    i = 0
    code = False
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("```"):
            code = not code
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"\|[ :|-]+\|", lines[i + 1].strip()):
            headers = [clean_text(t.strip()) for t in line.strip("|").split("|")]
            rows = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([clean_text(t.strip()) for t in lines[i].strip().strip("|").split("|")])
                i += 1
            add_table(doc, headers, rows)
            continue
        if not line or line == "---":
            i += 1
            continue
        heading = re.match(r"^(#{1,6}) (.+)", line)
        if heading:
            doc.add_heading(clean_text(heading[2]), min(3, len(heading[1]) + heading_offset))
        elif code:
            p = doc.add_paragraph(line)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for r in p.runs:
                r.font.name = "Consolas"
                r.font.size = Pt(9)
        elif line.startswith("- "):
            doc.add_paragraph(clean_text(line[2:]), style="List Bullet")
        else:
            paragraph = line.lstrip("> ")
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|\||-|>|```|\d+\.)", lines[i + 1].strip()):
                i += 1
                paragraph += " " + lines[i].strip()
            doc.add_paragraph(clean_text(paragraph))
        i += 1


def figure(doc, file, caption, width=6.3):
    doc.add_picture(str(ROOT / file), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(caption)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs:
        r.italic = True


def official_cover():
    doc = Document(ROOT / "plantillas/Plantilla_Informe_4.docx")
    # Mantener los elementos originales de la portada oficial y sus recursos.
    body = doc._element.body
    cutoff = next(p._p for p in doc.paragraphs if p.text.strip() == "Contenido")
    removing = False
    for element in list(body):
        if element is cutoff:
            removing = True
        if removing and element.tag != qn("w:sectPr"):
            body.remove(element)
    for page_break in doc._element.xpath('//w:br[@w:type="page"]'):
        page_break.getparent().remove(page_break)
    for box in doc._element.xpath("//w:txbxContent"):
        original = " ".join(box.xpath(".//*[local-name()='t']/text()"))
        if "Asignatura" in original:
            texts = ["Asignatura: Taller de Diseño y Desarrollo de Soluciones", "Estudiante: Sebastián Bardi", "Docente: Patricio Araya", "Carrera: Analista Programador", "Evaluación: Sumativa 4", "Fecha de entrega: 12/12/2026"]
        elif "Guía" in original:
            texts = ["VetGestión", "Evaluación Sumativa 4", "Informe final de pruebas y documentación", "Mantención y preparación para VPS"]
        else:
            texts = []
        for child in list(box):
            box.remove(child)
        for text in texts or [""]:
            p = OxmlElement("w:p")
            r = OxmlElement("w:r")
            props = OxmlElement("w:rPr")
            size = OxmlElement("w:sz")
            size.set(qn("w:val"), "28" if "Guía" in original else "22")
            if "Guía" in original:
                props.append(OxmlElement("w:b"))
            props.append(size)
            r.append(props)
            t = OxmlElement("w:t")
            t.text = text
            r.append(t)
            p.append(r)
            box.append(p)
    styles(doc)
    doc.core_properties.title = "VetGestión — Evaluación Sumativa 4"
    doc.core_properties.author = "Sebastián Bardi"
    doc.core_properties.subject = "Taller de Diseño y Desarrollo de Soluciones"
    doc.add_page_break()
    doc.add_heading("Contenido", level=0)
    p = doc.add_paragraph()
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), 'TOC \\o "1-2" \\h \\z \\u')
    p._p.append(field)
    doc.add_page_break()
    return doc


def report(meta, browser, duration):
    doc = official_cover()
    doc.add_heading("I. Introducción", 1)
    doc.add_paragraph("VetGestión es una solución web para la Clínica Veterinaria 5 de Abril que organiza propietarios, mascotas, agenda y antecedentes clínicos. Esta evaluación final integra el trabajo de las etapas anteriores y lo somete a verificación técnica, manteniendo su arquitectura de cinco capas, MVT y base PostgreSQL. El problema de origen —información dispersa en cuadernos y planillas— se aborda mediante registros relacionados y acceso por roles.")
    doc.add_paragraph("El cierre se centra en comprobar comportamientos observables y entregar evidencias reproducibles. Se recupera el plan previo de diez historias y treinta criterios, se corrigen brechas de validación, agenda y cuentas y se amplía la suite de 102 a 129 pruebas. La documentación distingue la verificación local de las tareas que requieren infraestructura externa. El despliegue definitivo será realizado por Cris y no se declara efectuado en este informe.")
    doc.add_paragraph("La auditoría reveló que aprobar las pruebas disponibles no bastaba para demostrar todos los criterios: el algoritmo de RUT y la navegación a una cita futura tenían aserciones insuficientes. Por ello se incorporaron casos negativos, límites y comprobaciones de integración. La revisión incluye una instalación vacía, restauración en otra base y observación del navegador con capturas reales. Los resultados se exponen junto con sus límites y el mantenimiento propuesto.")
    doc.add_heading("II. Objetivo", 1)
    doc.add_heading("Objetivo general", 2)
    doc.add_paragraph("Finalizar y verificar VetGestión para la Sumativa 4, documentar su uso y mantención y preparar un paquete de despliegue reproducible para Ubuntu, PostgreSQL/Neon, Gunicorn, Nginx y systemd, sin modificar datos operacionales ni atribuir resultados no comprobados.")
    doc.add_heading("Objetivos específicos", 2)
    for text in ("Corregir las brechas pendientes de las evaluaciones anteriores conservando la solución existente.", "Ejecutar pruebas funcionales, integrales, de sistema, seguridad, autorización y base de datos con aislamiento.", "Relacionar cada historia y criterio con una prueba o evidencia real.", "Entregar documentación técnica, clases y diagramas, manuales de instalación/usuario y plan de mantención.", "Preparar scripts de despliegue, respaldo y actualización, e identificar las tareas que debe ejecutar Cris.", "Presentar resultados verificables mediante informe, capturas y un guion de exposición."):
        doc.add_paragraph(text, style="List Bullet")
    doc.add_heading("III. Desarrollo", 1)
    sections = [
        ("1. Descripción de la solución", "VetGestión conserva Python/Django 5.2.17, PostgreSQL, Bootstrap local y autenticación por roles. Recepción registra propietarios/mascotas y gestiona agenda; veterinario agrega historial, atenciones y vacunas; administrador consulta reportes, crea cuentas y revisa auditoría. Ninguna vista ofrece borrado de registros. Las cinco capas separan presentación, control, servicios, modelo/persistencia y motor de datos. La autorización se centraliza en permisos.py.", None),
        ("2. Implementación del plan de pruebas", "Se recuperó el plan anterior sin reemplazar sus 10 historias ni 30 criterios. La suite inicial ejecutó 102 casos correctamente; la ampliación agregó 27 regresiones. Una corrida intermedia detectó un error en la validación de usuario duplicado; se corrigió y repitió la suite. La evidencia histórica de 46 pruebas se conserva y no se confunde con la ejecución ES4.", None),
        ("3. Pruebas funcionales", "Se comprobaron acceso y salida de sesión, formularios obligatorios, correo/teléfono, módulo 11 para RUT, alta/edición de propietarios y mascotas, búsqueda por distintos criterios, cita futura visible, reagendamiento y cancelación confirmada. En la ficha se verificaron diagnóstico/fecha, vínculo de mascota y profesional, historial y vacunas. RF02 se completó con alta administrativa, contraseñas validadas, hash y perfil profesional automático.", "capturas/es4/cita_futura_visible.png"),
        ("4. Pruebas integrales", "La suite utiliza PostgreSQL real, ORM, funciones SQL y disparadores. Los casos comprueban horarios solapados/contiguos, disponibilidad, historial consolidado, límites de alerta 0/30/31 días y totales de un período inclusivo con datos controlados. La edición de mascota conserva sus atenciones y vacunas. La creación de citas se audita con usuario transaccional y las denegaciones de acceso generan registro sin credenciales.", "capturas/es4/confirmar_cancelacion.png"),
        ("5. Pruebas de sistema", f"Chromium recorrió {len(browser['pantallas'])} pantallas/rol con respuesta 200 y {len(browser['responsive'])} comprobaciones responsivas a 360, 390, 768 y 1440 px. El recorrido final no tuvo errores de consola, excepciones ni solicitudes fallidas. Se probó login/logout en los tres perfiles, enlace clínico ausente para recepción y cancelación con ambas decisiones. Se observaron errores y campos obligatorios en seis formularios. La suite verifica además 302/403/404 esperados, CSRF y aislamiento de datos clínicos.", "capturas/es4/recepcion_sin_ficha.png"),
        ("6. Resultados obtenidos", f"La ejecución final registró 129 pruebas ejecutadas, 129 aprobadas, cero fallos, cero errores y cero omitidas, en {duration} segundos. El comando, inventario y fecha UTC {meta['fecha_utc']} constan en final.json y final.txt. No se calculó cobertura de líneas. La búsqueda local con tres sesiones concurrentes produjo 60 observaciones bajo tres segundos; no se extrapola a capacidad productiva.", None),
        ("7. Documentación técnica", "El inventario técnico se generó desde los doce modelos reales y documenta campos, relaciones, servicios, formularios y permisos. Usuario hereda AbstractUser; Profesional se vincula por OneToOne, no por herencia. La inicialización crea el esquema SQL, registra la migración inicial y agrega las relaciones internas que fake-initial omitía. No hay migraciones nuevas pendientes según el control ejecutado. Las láminas de clases y el PlantUML completo acompañan la documentación PDF.", None),
        ("8. Manual de instalación", "El manual anexo describe 17 pasos: VPS, dependencias, transferencia, venv, PostgreSQL/Neon, entorno, esquema/migraciones, estáticos, Gunicorn, systemd, Nginx, DNS, Certbot, verificación, logs, respaldos y actualización. Se instaló realmente una base productiva vacía con catálogos, sin cuentas demo, y se restauró un dump en otra base local nueva. La inicialización rechaza bases con tablas. Los scripts no reinicializan ni borran datos en actualizaciones.", None),
        ("9. Manual de usuario", "El manual explica navegación por rol, registro/búsqueda/edición, citas, ficha, atención, vacunas, reportes, usuarios y bitácora. Se corrigieron afirmaciones anteriores sobre exportación Excel, laboratorio, esterilización, período por defecto y mínimo de búsqueda. El operador ve los campos reales, mensajes de error y confirmación en servidor. El administrador crea usuarios desde la interfaz y no puede desactivar o cambiar su propia cuenta.", "capturas/es4/admin_09_usuarios_nuevo.png"),
        ("10. Plan de mantención", "Se proponen mantenciones correctiva, preventiva, adaptativa y perfectiva, con responsables, periodicidad, objetivos y evidencia. El protocolo de modificación exige ID, pasos, impacto, criterios de aceptación, estimación, versión, respaldo y validación del solicitante. Los respaldos se programan diariamente, con copia externa y simulacro mensual. RPO 24 horas y RTO 4 horas son metas pendientes de medición en el VPS, no logros declarados.", None),
        ("11. Preparación del despliegue en VPS", "La carpeta deploy contiene configuración de producción y scripts para Cris. Django permite TLS PostgreSQL y pooling Neon; Gunicorn escucha solo en loopback y Nginx sustituye el encabezado de esquema HTTPS. systemd aplica usuario dedicado, reinicio automático y logs a journal. Certbot, DNS, firewall, restauración y servicio público deben ejecutarse/verificarse en Ubuntu. El check --deploy pasó sin avisos en una configuración de referencia; las opciones de HSTS de subdominios/preload requieren una decisión explícita antes de activarse.", None),
        ("12. Cumplimiento de los criterios de evaluación", "La correspondencia siguiente utiliza los cinco indicadores proporcionados para ES4 y los objetivos de la plantilla oficial disponible. No existe en el repositorio una rúbrica adicional que permita asignar puntajes o garantizar una calificación. La exposición se deja preparada con un guion y evidencias, pero no se declara realizada ni aceptada por la clienta.", None),
    ]
    for title, text, picture in sections:
        doc.add_heading(title, 2)
        doc.add_paragraph(text)
        if title.startswith("2."):
            add_table(doc, ["Base / entorno", "Uso"], [(meta["base_pruebas"], "Suite aislada; transacciones y eliminación solo de test_"), (meta.get("plantilla", "plantilla ES4"), "Esquema y datos sintéticos desde repositorio"), ("vetgestion_es4_qa_20261211", "Navegador, independiente de plantilla y operación"), ("Windows / Python 3.12.10 / PostgreSQL 17.11", "Entorno observado; Ubuntu es referencia pendiente")])
        if title.startswith("6."):
            add_table(doc, ["Archivo", "Pruebas"], [(k, len(v)) for k, v in meta["inventario"].items()] + [("TOTAL", 129)])
            add_table(doc, ["Rol", "Mediana (ms)", "p95 (ms)", "Máximo (ms)"], [(r["rol"], f"{r['mediana_ms']:.1f}", f"{r['p95_ms']:.1f}", f"{r['max_ms']:.1f}") for r in browser["rendimiento"]])
            doc.add_paragraph("Las correcciones incluyen módulo 11, fecha de agenda conservada, confirmación de cancelación, alta de cuentas, filtrado coherente de reportes, protección de reinicialización, permisos M2M, mensajes SQL genéricos, privacidad de bitácora y eliminación del error de favicon. El detalle de causa/evidencia y salidas intermedias se conserva en el cierre técnico.")
        if title.startswith("10."):
            add_table(doc, ["Tipo", "Actividades y control"], [("Correctivo", "Reproducir, regresión, arreglo, verificación, respaldo y cierre"), ("Preventivo", "Logs/espacio/TLS, backup diario, restauración mensual y revisión de cuentas"), ("Adaptativo", "Staging ante cambios de SO, motor, Python, Neon o dominio"), ("Perfectivo", "Medir beneficio y priorizar mejoras de uso/rendimiento con la clínica")])
        if title.startswith("12."):
            add_table(doc, ["Indicador", "Entregable/evidencia"], [("2.1.5", "Plan ejecutado, 129/129, matriz y capturas"), ("2.1.6", "Técnica, clases, diagramas y manuales"), ("2.1.7", "Cuatro tipos de mantención y protocolo de cambios"), ("2.1.8", "Informe final y guion de exposición; presentación pendiente"), ("2.1.9", "Datos, variables, 10 HU/30 CA y límites explícitos")])
        if picture:
            figure(doc, picture, "Evidencia real local: " + Path(picture).stem.replace("_", " ") + ". Datos sintéticos.")
    doc.add_heading("IV. Conclusiones", 1)
    doc.add_paragraph("VetGestión conserva la solución de las evaluaciones anteriores y dispone de una verificación técnica más exigente: 129 pruebas aprobadas, trazabilidad de diez historias y treinta criterios, recorrido real por roles, documentación de instalación y uso y una recuperación local comprobada. El trabajo demuestra que una suite aprobada necesita aserciones independientes y evidencia de interfaz para sostener una conclusión de calidad.")
    doc.add_paragraph("La preparación de producción añade una frontera operativa clara: el código y los procedimientos están entregados, mientras que VPS, Neon, DNS, certificados y aceptación del cliente requieren ejecución y evidencia posterior. La validación local no se presenta como una certificación de infraestructura ni de capacidad. El informe mantiene visibles las limitaciones y las acciones propuestas de mantención.")
    doc.add_paragraph("La integridad de agenda se reforzó con una migración y trigger para edición, reactivación y reservas simultáneas: dos conexiones reales produjeron una confirmación y un rechazo, sin doble reserva. Su alcance sigue siendo el escenario local medido. Como límite académico, la exposición y aceptación formal siguen pendientes. El siguiente paso es que Cris complete el checklist de producción y que el estudiante presente las evidencias y recoja la retroalimentación del docente y de la clínica.")
    doc.add_heading("V. Referencias bibliográficas", 1)
    references = ["Django Software Foundation. (s. f.). Django 5.2 documentation: Testing in Django. Recuperado de https://docs.djangoproject.com/en/5.2/topics/testing/", "Django Software Foundation. (s. f.). Deployment checklist. Recuperado de https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/", "The PostgreSQL Global Development Group. (s. f.). PostgreSQL 17 documentation: Backup and restore. Recuperado de https://www.postgresql.org/docs/17/backup.html", "Gunicorn Developers. (s. f.). Gunicorn documentation: Deploying Gunicorn. Recuperado de https://docs.gunicorn.org/en/stable/deploy.html", "NGINX. (s. f.). Module ngx_http_proxy_module. Recuperado de https://nginx.org/en/docs/http/ngx_http_proxy_module.html", "Electronic Frontier Foundation. (s. f.). Certbot documentation. Recuperado de https://eff-certbot.readthedocs.io/", "Neon. (s. f.). Connect from any application. Recuperado de https://neon.com/docs/connect/connect-from-any-app", "INACAP. (s. f.). Plantilla Informe 4 [Plantilla institucional proporcionada en el proyecto].", "Bardi, S. (2026). VetGestión: plan de pruebas y entregas previas [Documentación del proyecto]."]
    for reference in references:
        p = doc.add_paragraph(reference)
        p.paragraph_format.left_indent = Cm(1.27)
        p.paragraph_format.first_line_indent = Cm(-1.27)
        p.paragraph_format.line_spacing = 2
    doc.add_heading("VI. Anexos", 1)
    doc.add_heading("Anexo A. Trazabilidad de historias y criterios", 2)
    doc.add_paragraph("La siguiente tabla resume el resultado técnico local. Los nombres de métodos completos, alcance y archivos de evidencia están en 11_trazabilidad_es4.md. No reemplaza una aceptación firmada.")
    add_table(doc, ["Criterio", "Condición", "Resultado"], [(id_, description, "Verificado local") for id_, description, _, _ in TRACE])
    doc.add_heading("Anexo B. Diagrama de clases actualizado", 2)
    figure(doc, "diagramas/es4_clases_administracion.png", "Modelo administrativo y relaciones, generado desde las clases actuales.", width=6.1)
    doc.add_page_break()
    figure(doc, "diagramas/es4_clases_clinica.png", "Modelo clínico; el PlantUML completo incluye multiplicidades y todos los campos.", width=6.1)
    doc.add_heading("Anexo C. Inventario de evidencias y entrega", 2)
    add_table(doc, ["Ubicación", "Contenido"], [("pruebas/es4/final.txt y .json", "Salida real, inventario, fecha y comando"), ("pruebas/es4/baseline.txt", "102 casos de línea base"), ("pruebas/es4/navegador.json", "Pantallas, consola/red, anchos y latencias"), ("pruebas/es4/formularios.json", "Errores y marcas obligatorias observadas"), ("pruebas/es4/instalacion_restauracion.json", "Instalación sin demo y restauración local"), ("pruebas/es4/configuracion.json", "check, migraciones, estáticos, backup y Bash"), ("deploy/", "Guía de 17 pasos, ejemplos y scripts para Cris"), ("docs/pdf/", "Manuales, técnica, mantención, resultados y exposición"), ("dist/", "ZIP académica, ZIP VPS y manifiestos SHA-256")])
    doc.add_heading("Anexo D. Actividades pendientes de evidencia externa", 2)
    doc.add_paragraph("Cris: URL HTTPS, servicio Linux, DNS, certificados/renovación, Neon si corresponde, privilegios de ejecución, backup programado, copia externa y simulacro. Estudiante: exposición, retroalimentación docente y aceptación de la clínica. Capacidad: repetir mediciones con carga y volumen representativos del VPS. Ninguno de estos puntos se marca como completado sin evidencia.")
    target = ROOT / "informes/Informe_Evaluacion_Sumativa_4_VetGestion.docx"
    if target.exists():
        previous = ROOT / "informes/anteriores"
        previous.mkdir(exist_ok=True)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        backup = previous / f"{target.stem}_previo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        shutil.copy2(target, backup)
        (backup.with_suffix(".sha256")).write_text(digest + "  " + backup.name + "\n", encoding="utf-8")
    doc.save(target)


def manuals():
    output = ROOT / "docs/pdf"
    output.mkdir(exist_ok=True)
    for source, name in (("docs/02_manual_usuario.md", "Manual_Usuario_ES4"), ("deploy/INSTALACION_VPS.md", "Manual_Instalacion_VPS_ES4"), ("docs/12_documentacion_tecnica_es4.md", "Documentacion_Tecnica_ES4"), ("docs/13_mantencion_es4.md", "Plan_Mantencion_ES4"), ("docs/10_cierre_es4.md", "Resultados_Pruebas_ES4"), ("docs/14_exposicion_es4.md", "Guion_Exposicion_ES4"), ("docs/11_trazabilidad_es4.md", "Matriz_Trazabilidad_ES4")):
        doc = Document()
        styles(doc)
        doc.core_properties.author = "Sebastián Bardi"
        markdown(doc, read(source))
        doc.save(output / (name + ".docx"))


if __name__ == "__main__":
    meta, browser, duration = load_results()
    documentation(meta, browser, duration)
    diagrams()
    report(meta, browser, duration)
    manuals()
    print("Documentación, diagramas, informe oficial y siete manuales DOCX generados; falta conversión Word/PDF.")
