"""Verificación estructural PDF/DOCX e imágenes para revisión visual final."""
import json
from pathlib import Path
import pymupdf as fitz
from docx import Document
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "pruebas/es4"
report = []
pdfs = [ROOT / "informes/Informe_Evaluacion_Sumativa_4_VetGestion.pdf", *sorted((ROOT / "docs/pdf").glob("*.pdf"))]
for file in pdfs:
    with fitz.open(file) as pdf:
        text = "\n".join(page.get_text() for page in pdf)
        sizes = [tuple(round(x, 1) for x in page.rect[2:]) for page in pdf]
        assert all(size == (612.0, 792.0) for size in sizes), (file.name, sizes)
        assert "Error!" not in text and "No table of contents entries" not in text
        item = {"archivo": file.relative_to(ROOT).as_posix(), "paginas": len(pdf), "papel": "carta 612x792 pt", "caracteres_extraidos": len(text), "paginas_sin_texto": [i+1 for i,p in enumerate(pdf) if not p.get_text().strip()]}
        if file.parent.name == "informes":
            for expected in ("Sebastián Bardi", "Patricio Araya", "12/12/2026", "129", "I. Introducción", "VI. Anexos", "2.1.5", "2.1.9"):
                assert expected in text, expected
            item["indice_con_paginas"] = "Contenido" in pdf[1].get_text() and "Introducción" in pdf[1].get_text()
            assert item["indice_con_paginas"]
            for i in (0, 1, 2, 12, len(pdf)-1):
                if i < len(pdf):
                    pdf[i].get_pixmap(matrix=fitz.Matrix(1.25, 1.25)).save(OUT / f"informe_pagina_{i+1:02}.png")
            (OUT / "informe_texto_verificacion.txt").write_text(text, encoding="utf-8")
        report.append(item)
doc = Document(ROOT / "informes/Informe_Evaluacion_Sumativa_4_VetGestion.docx")
styles = {}
for title in ("I. Introducción", "1. Descripción de la solución"):
    style = next(p.style for p in doc.paragraphs if p.text == title)
    styles[title] = {"puntos": style.font.size.pt, "negrita": style.font.bold}
assert styles["I. Introducción"]["puntos"] == 14
assert styles["1. Descripción de la solución"]["puntos"] == 12
with fitz.open(pdfs[0]) as pdf:
    fonts = {(s["font"], round(s["size"], 1)) for page in pdf for b in page.get_text("dict")["blocks"] if "lines" in b for line in b["lines"] for s in line["spans"]}
assert ("Calibri", 11.0) in fonts
styles["texto_pdf"] = {"fuente": "Calibri", "puntos": 11}
report.append({"estilos_docx": styles, "margenes_cm": [round(doc.sections[0].top_margin.cm, 2), round(doc.sections[0].left_margin.cm, 2)], "plantilla": "Plantilla_Informe_4.docx"})
(OUT / "documentos.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=True, indent=2))
