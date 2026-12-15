"""Los PDF anonimizados conservan tablas, tipografía y maquetación (documento inventado)."""
from pathlib import Path

import fitz
import numpy as np
import pytest

from anonimizador.detectores import CATEGORIAS, Anonimizador
from anonimizador.procesadores import anonimizar_archivo

DATOS = ["Ana Gil Romero", "Marcos Varela", "12345678Z", "87654321X", "612 345 678", "699 112 233",
         "marcos.varela@empresa.es"]


def _crear(ruta):
    d = fitz.open()
    p = d.new_page(width=595, height=842)
    p.insert_text((50, 60), "INFORME TRIMESTRAL DE PERSONAL", fontname="tibo", fontsize=16, color=(0.1, 0.2, 0.6))
    p.insert_text((50, 82), "Departamento de Gilberto Logística S.L. · Responsable: Ana Gil Romero", fontname="tiro", fontsize=10)
    cols = [160, 110, 120, 105]
    filas = [("Empleado", "DNI", "Teléfono", "Importe"), ("Ana Gil Romero", "12345678Z", "612 345 678", "1.250,00"),
             ("Marcos Varela", "87654321X", "699 112 233", "980,50"), ("Mañana Logística", "-", "-", "0,00")]
    for i, fila in enumerate(filas):
        x, y = 50, 110 + i * 24
        for j, celda in enumerate(fila):
            r = fitz.Rect(x, y, x + cols[j], y + 24)
            p.draw_rect(r, color=(0, 0, 0), fill=(0.75, 0.85, 1.0) if i == 0 else (0.95, 0.95, 0.95) if i % 2 == 0 else None,
                        width=0.8)
            p.insert_text((x + 5, y + 16), celda, fontname="hebo" if i == 0 else "helv", fontsize=10)
            x += cols[j]
    p.insert_textbox(fitz.Rect(50, 240, 290, 330), "El trabajador Marcos Varela solicitó vacaciones.\n"
                     "Contacto: marcos.varela@empresa.es", fontname="cour", fontsize=9)
    p.insert_textbox(fitz.Rect(310, 240, 545, 330), "La reunión de mañana será en la sala Gil.\nFirmado: Marcos Varela",
                     fontname="tiro", fontsize=11)
    p.insert_text((50, 365), "Pie de página · Documento confidencial", fontname="helv", fontsize=8)
    d.save(ruta)


@pytest.mark.parametrize("modo", ["etiqueta", "seudonimo"])
def test_pdf_conserva_tabla_y_tipografia(tmp_path, modo):
    orig = tmp_path / "informe.pdf"
    _crear(orig)
    an = Anonimizador(set(CATEGORIAS) - {"FECHA"}, modo=modo)
    sal, _ = anonimizar_archivo(orig, tmp_path / "out", an)
    a, b = fitz.open(orig)[0], fitz.open(sal)[0]
    texto = b.get_text()
    for d in DATOS:
        assert d not in texto
    for queda in ("Empleado", "DNI", "Teléfono", "Importe", "Gilberto Logística", "sala Gil", "Pie de página", "Mañana Logística"):
        assert queda in texto, queda
    # las sustituciones usan la familia tipográfica del original
    fuentes = {sp["font"] for bl in b.get_text("dict")["blocks"] for ln in bl.get("lines", ()) for sp in ln["spans"]}
    assert any("Courier" in f for f in fuentes) and any("Times" in f for f in fuentes)
    # fuera de las zonas de datos la página es idéntica píxel a píxel (bordes, fondos, textos)
    pa, pb = a.get_pixmap(dpi=100), b.get_pixmap(dpi=100)
    A = np.frombuffer(pa.samples, np.uint8).reshape(pa.height, pa.width, pa.n).astype(int)
    B = np.frombuffer(pb.samples, np.uint8).reshape(pb.height, pb.width, pb.n).astype(int)
    zona = np.zeros(A.shape[:2], bool)
    f = 100 / 72
    for d in DATOS:
        for r in a.search_for(d):
            zona[int(r.y0 * f) - 2:int(r.y1 * f) + 3, int(r.x0 * f) - 2:int(r.x1 * f) + 40] = True
    cambiados = (np.abs(A - B).sum(-1) > 30) & ~zona
    assert cambiados.sum() < 50, cambiados.sum()
