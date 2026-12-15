# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pruebas de la versión 4.2: limpieza de datos ocultos y comprobación final."""
import io
import zipfile

import docx
import fitz
import openpyxl
from lxml import etree

from anonimizador.comprobacion import comprobar
from anonimizador.detectores import Anonimizador
from anonimizador.procesadores import anonimizar_archivo, extraer_texto

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
TEXTO = "Contrato firmado por D. Juan Carlos García López, con DNI 12345678Z."


def _todo_el_zip(ruta):
    with zipfile.ZipFile(ruta) as z:
        return "\n".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith((".xml", ".rels")))


def _docx_con_ocultos(ruta):
    d = docx.Document()
    p = d.add_paragraph(TEXTO)
    d.add_comment(p.runs, text="Ojo: llamar a Pedro Sánchez Ruiz al 699 887 766", author="Marta Gómez Pérez", initials="MG")
    d.add_paragraph("Texto oculto: ").add_run("DNI de la pareja 87654321X").font.hidden = True
    d.add_paragraph("Párrafo con cambios")
    d.save(ruta)
    # control de cambios a mano: un borrado y una inserción
    with zipfile.ZipFile(ruta) as z:
        partes = {n: z.read(n) for n in z.namelist()}
    raiz = etree.fromstring(partes["word/document.xml"])
    ultimo = [p for p in raiz.iter(f"{{{W}}}p")][-1]
    ultimo.append(etree.fromstring(
        f'<w:del xmlns:w="{W}" w:id="90" w:author="Marta Gómez Pérez" w:date="2026-01-01T00:00:00Z">'
        f'<w:r><w:delText>antes vivía en Calle Mayor 12, Madrid, DNI 23456789D</w:delText></w:r></w:del>'))
    ultimo.append(etree.fromstring(
        f'<w:ins xmlns:w="{W}" w:id="91" w:author="Marta Gómez Pérez" w:date="2026-01-01T00:00:00Z">'
        f'<w:r><w:t xml:space="preserve"> texto nuevo aceptado</w:t></w:r></w:ins>'))
    partes["word/document.xml"] = etree.tostring(raiz, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        for n, datos in partes.items():
            z.writestr(n, datos)


def test_word_datos_ocultos(tmp_path):
    ruta = tmp_path / "oculto.docx"
    _docx_con_ocultos(ruta)
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    crudo = _todo_el_zip(salida)
    for dato in ("García", "12345678Z", "Pedro", "699 887 766", "Marta", "87654321X", "23456789D", "Calle Mayor"):
        assert dato not in crudo, dato
    assert "w:del " not in crudo and "w:ins " not in crudo
    texto = extraer_texto(salida)
    assert "texto nuevo aceptado" in texto and "[DNI_1]" in texto
    assert any("datos ocultos eliminados" in a for a in an.avisos_info)
    docx.Document(salida)  # sigue abriéndose
    assert comprobar([salida], an) == []


def test_word_sin_limpieza_conserva_comentarios(tmp_path):
    ruta = tmp_path / "oculto.docx"
    _docx_con_ocultos(ruta)
    an = Anonimizador()
    an.opciones["limpiar"] = False
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    sospechas = comprobar([salida], an)
    textos = " ".join(s.texto for s in sospechas)
    # la comprobación final avisa de lo que queda en sitios no visibles
    assert "87654321X" in textos or "23456789D" in textos
    assert any(s.donde == "comentarios" for s in sospechas) or "Marta" in _todo_el_zip(salida)


def test_excel_hojas_y_filas_ocultas(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Datos"
    ws.append(["Concepto", "Importe"])
    ws.append(["Material", 120])
    ws.append(["Nota interna Juan Pérez Gómez DNI 12345678Z", 0])
    ws.row_dimensions[3].hidden = True
    ws["D1"] = "correo oculto ana.ruiz@gmail.com"
    ws.column_dimensions["D"].hidden = True
    ws.oddFooter.center.text = "Preparado por ana.ruiz@gmail.com"
    wb.create_sheet("Juan Pérez Gómez")["A1"] = "Hoja de seguimiento"
    oculta = wb.create_sheet("Secreta")
    oculta["A1"] = "IBAN ES9121000418450200051332"
    oculta.sheet_state = "hidden"
    ruta = tmp_path / "libro.xlsx"
    wb.save(ruta)
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    crudo = _todo_el_zip(salida)
    for dato in ("Juan", "12345678Z", "ana.ruiz", "ES9121000418450200051332"):
        assert dato not in crudo, dato
    wb2 = openpyxl.load_workbook(salida)
    assert wb2.sheetnames[0] == "Datos" and len(wb2.sheetnames) == 2 and "Juan" not in wb2.sheetnames[1] and wb2["Datos"]["A2"].value == "Material"
    assert comprobar([salida], an) == []


def test_pdf_anotaciones_y_formularios(tmp_path):
    doc = fitz.open()
    pagina = doc.new_page()
    pagina.insert_text((72, 72), TEXTO, fontsize=10)
    nota = pagina.add_text_annot((72, 120), "Revisar con Pedro Sánchez Ruiz, móvil 699 887 766")
    nota.set_info(title="Marta Gómez Pérez")
    nota.update()
    w = fitz.Widget()
    w.field_name, w.field_type, w.field_value = "dni", fitz.PDF_WIDGET_TYPE_TEXT, "87654321X"
    w.rect = fitz.Rect(72, 200, 250, 220)
    pagina.add_widget(w)
    doc.set_metadata({"author": "Marta Gómez Pérez"})
    ruta = tmp_path / "a.pdf"
    doc.save(ruta)
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    crudo = salida.read_bytes()
    with fitz.open(salida) as d:
        assert not list(d[0].annots()) and not list(d[0].widgets())
        assert "García" not in d[0].get_text()
    assert b"87654321X" not in crudo
    assert comprobar([salida], an) == []


def test_pptx_comentarios_y_texto_alternativo(tmp_path):
    from pptx import Presentation
    from pptx.util import Inches
    pr = Presentation()
    s = pr.slides.add_slide(pr.slide_layouts[5])
    s.shapes.title.text = "Informe de " + "D. Juan Carlos García López"
    caja = s.shapes.add_textbox(Inches(1), Inches(2), Inches(4), Inches(1))
    caja.text_frame.text = "Proyecto"
    caja._element.nvSpPr.cNvPr.set("descr", "Foto de Pedro Sánchez Ruiz, DNI 87654321X")
    ruta = tmp_path / "p.pptx"
    pr.save(ruta)
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    crudo = _todo_el_zip(salida)
    assert "87654321X" not in crudo and "Pedro" not in crudo and "García" not in crudo
    assert comprobar([salida], an) == []


def test_comprobacion_detecta_y_forzados_lo_arreglan(tmp_path):
    ruta = tmp_path / "a.txt"
    ruta.write_text("Firmado: Juan García López. Ref. interna XK-99881 de la cliente Lucía.\n", encoding="utf-8")
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    assert comprobar([salida], an) == []
    # simulamos una fuga: el original sigue en el archivo (p. ej. en una parte que no se procesó)
    salida.write_text(salida.read_text(encoding="utf-8") + "\nCopia: Juan García López, 612 345 678\n", encoding="utf-8")
    sospechas = comprobar([salida], an)
    textos = {s.texto for s in sospechas}
    assert "Juan García López" in textos and any("612" in t for t in textos)
    s = next(x for x in sospechas if x.texto == "Juan García López")
    assert s.tipo == "PERSONA" and "«Juan García López»" in s.contexto
    # lo desmarcado por el usuario no se vuelve a avisar
    an.excluir(an.tabla[an._clave("PERSONA", "Juan García López")])
    assert all(x.texto != "Juan García López" for x in comprobar([salida], an))
    # los forzados se ocultan con su tipo
    an2 = Anonimizador()
    an2.forzados = {"XK-99881": "PERSONALIZADO"}
    nuevo, _ = an2.anonimizar_texto("Ref. interna XK-99881")
    assert "XK-99881" not in nuevo


def test_eml_comprobacion_adjuntos(tmp_path):
    from email.message import EmailMessage
    m = EmailMessage()
    m["From"] = "rrhh@empresa.es"; m["To"] = "otro@empresa.es"; m["Subject"] = "Nómina"
    m.set_content("Adjunto la nómina.")
    w = docx.Document(); w.add_paragraph(TEXTO); b = io.BytesIO(); w.save(b)
    m.add_attachment(b.getvalue(), maintype="application",
                     subtype="vnd.openxmlformats-officedocument.wordprocessingml.document", filename="nomina.docx")
    ruta = tmp_path / "c.eml"; ruta.write_bytes(m.as_bytes())
    an = Anonimizador()
    sospechas_original = comprobar([ruta], an)
    assert any(s.texto == "12345678Z" and "adjunto" in s.donde for s in sospechas_original)
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    assert [s for s in comprobar([salida], an) if s.tipo == "DNI"] == []
