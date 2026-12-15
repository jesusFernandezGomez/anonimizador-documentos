# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pruebas de extremo a extremo con archivos PDF, Word y Excel generados al vuelo."""
import docx
import fitz
import openpyxl

from anonimizador.detectores import Anonimizador
from anonimizador.procesadores import anonimizar_archivo

TEXTO = "De una parte D. Juan Carlos García López, con DNI 12345678Z y móvil 612 345 678."


def test_pdf(tmp_path):
    ruta = tmp_path / "a.pdf"
    d = fitz.open(); d.new_page().insert_text((50, 72), TEXTO, fontsize=9); d.set_metadata({"author": "Yo"}); d.save(ruta)
    salida, avisos = anonimizar_archivo(ruta, tmp_path / "out", Anonimizador())
    texto = fitz.open(salida)[0].get_text()
    assert "García" not in texto and "12345678Z" not in texto and "612 345 678" not in texto
    assert "[PERSONA_1]" in texto and fitz.open(salida).metadata["author"] == ""


def test_docx_runs_partidos(tmp_path):
    ruta = tmp_path / "a.docx"
    w = docx.Document(); p = w.add_paragraph("El paciente ")
    p.add_run("Pedro ").bold = True; p.add_run("Sánchez Gómez").italic = True; p.add_run(" (DNI 87654321X).")
    w.sections[0].header.paragraphs[0].text = "Sra. Fernández"
    w.core_properties.author = "Yo"; w.save(ruta)
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", Anonimizador())
    r = docx.Document(salida)
    assert r.paragraphs[0].text == "El paciente [PERSONA_1] (DNI [DNI_1])."
    assert "Fernández" not in r.sections[0].header.paragraphs[0].text
    assert r.core_properties.author == ""


def test_xlsx_columnas(tmp_path):
    ruta = tmp_path / "a.xlsx"
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["Nombre", "DNI", "Importe", "Notas"])
    ws.append(["Kevin", "11111111H", 120, "Cliente desde 2019, email lucia@x.com"])
    ws.append(["Ana", "22222222J", 80, "Pagado"])
    ws["E2"] = "=C2*2"; wb.save(ruta)
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", Anonimizador())
    filas = list(openpyxl.load_workbook(salida).active.iter_rows(values_only=True))
    assert filas[1][:3] == ("[PERSONA_1]", "[DNI_1]", 120)
    assert filas[1][3] == "Cliente desde 2019, email [EMAIL_1]" and filas[2][3] == "Pagado"
    assert filas[1][4] == "=C2*2"


def test_restaurar_docx(tmp_path):
    from anonimizador.detectores import Restaurador
    ruta = tmp_path / "a.docx"
    w = docx.Document(); w.add_paragraph("Informe sobre D. Juan García López, DNI 12345678Z."); w.save(ruta)
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    # simulamos que la IA devuelve un Word con las etiquetas
    resp = tmp_path / "respuesta_ia.docx"
    w = docx.Document(); w.add_paragraph("Conclusión: [PERSONA_1] (con [DNI_1]) cumple los requisitos."); w.save(resp)
    restaurado, _ = anonimizar_archivo(resp, tmp_path / "rest", Restaurador(an.originales), sufijo="_restaurado")
    assert docx.Document(restaurado).paragraphs[0].text == "Conclusión: Juan García López (con 12345678Z) cumple los requisitos."
    assert restaurado.name == "respuesta_ia_restaurado.docx"


def test_extraer_texto_y_contexto(tmp_path):
    from anonimizador.procesadores import extraer_texto
    ruta = tmp_path / "a.xlsx"
    wb = openpyxl.Workbook(); ws = wb.active; ws.append(["Nombre", "Importe"]); ws.append(["Kevin", 3]); wb.save(ruta)
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    assert "[PERSONA_1] | 3" in extraer_texto(salida)
    assert "columna «Nombre»" in an.contexto_de("[PERSONA_1]")
