# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pruebas de la versión 4.3: seudónimos realistas."""
import re

import docx
import fitz
import openpyxl

from anonimizador.comprobacion import comprobar
from anonimizador.detectores import Anonimizador, Restaurador, _valida_dni, _valida_iban, restaurar_texto
from anonimizador.procesadores import anonimizar_archivo, extraer_texto
from anonimizador.seudonimos import GeneradorSeudonimos

TEXTO = ("Contrato entre D. Juan Carlos García López, con DNI 12345678Z, móvil 612 345 678, "
         "correo juan.garcia@gmail.com e IBAN ES91 2100 0418 4502 0005 1332. "
         "Firmado por Juan Carlos García López.")
REALES = ("García", "12345678Z", "612 345 678", "juan.garcia@gmail.com", "ES91 2100")


def test_generador_valores_validos_y_coherentes():
    g = GeneradorSeudonimos(7)
    dni = g.generar("DNI", "12345678Z")
    assert _valida_dni(dni) and dni != "12345678Z"
    assert _valida_iban(g.generar("IBAN", "ES9121000418450200051332"))
    assert g.generar("EMAIL", "x@y.es").endswith("@example.com")
    assert g.generar("IP", "10.0.0.1").startswith("192.0.2.")
    assert len(g.generar("PERSONA", "Ana Ruiz Gil").split()) == 3
    assert g.generar("CIF", "B12345678") is None  # sin generador: se usa la etiqueta


def test_texto_coherente_y_reversible():
    an = Anonimizador(modo="seudonimo")
    salida, hs = an.anonimizar_texto(TEXTO)
    assert not any(r in salida for r in REALES)
    assert "[" not in salida  # nada de etiquetas
    persona = an.seudonimo_de[an.tabla[an._clave("PERSONA", "Juan Carlos García López")]]
    assert salida.count(persona) == 2  # el mismo dato, el mismo seudónimo
    clave = an.correspondencias_clave()
    assert clave[persona] == "Juan Carlos García López"
    respuesta = f"Resumen: {persona} firmó el contrato. Su DNI es {an.seudonimo_de[an.tabla[an._clave('DNI', '12345678Z')]]}."
    restaurado = restaurar_texto(respuesta, clave)
    assert "Juan Carlos García López firmó" in restaurado and "12345678Z" in restaurado


def test_restaurar_admite_etiquetas_y_seudonimos_a_la_vez():
    clave = {"[PERSONA_1]": "Ana Ruiz", "Lucía Romero Vidal": "Juan García"}
    assert restaurar_texto("[persona 1] y LUCÍA ROMERO  VIDAL", clave) == "Ana Ruiz y Juan García"


def test_documentos_con_seudonimos(tmp_path):
    d = docx.Document(); d.add_paragraph(TEXTO); ruta_w = tmp_path / "a.docx"; d.save(ruta_w)
    doc = fitz.open(); doc.new_page().insert_text((40, 72), TEXTO[:95], fontsize=8); ruta_p = tmp_path / "a.pdf"; doc.save(ruta_p)
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["Nombre", "DNI", "Teléfono"]); ws.append(["Juan Carlos García López", "12345678Z", "612 345 678"])
    ruta_x = tmp_path / "a.xlsx"; wb.save(ruta_x)
    an = Anonimizador(modo="seudonimo")
    salidas = [anonimizar_archivo(r, tmp_path / "out", an)[0] for r in (ruta_w, ruta_p, ruta_x)]
    persona = an.seudonimo_de[an.tabla[an._clave("PERSONA", "Juan Carlos García López")]]
    for s in salidas:
        texto = extraer_texto(s)
        assert not any(r in texto for r in ("García", "12345678Z")), (s.name, texto)
        assert persona in re.sub(r"\s+", " ", texto), (s.name, texto)
    # la comprobación final no confunde los seudónimos con datos reales
    assert comprobar(salidas, an) == []
    # y se pueden restaurar los archivos
    rest, _ = anonimizar_archivo(salidas[0], tmp_path / "rest", Restaurador(an.correspondencias_clave()),
                                 sufijo="_restaurado")
    assert "Juan Carlos García López" in extraer_texto(rest) and "12345678Z" in extraer_texto(rest)


def test_tratamiento_y_genero_en_seudonimos():
    from anonimizador.nombres import TITULOS
    import re
    assert re.match(rf"{TITULOS}\s+", "Dª. María Fernández")
    from anonimizador.seudonimos import GeneradorSeudonimos, _MUJERES, _HOMBRES
    g = GeneradorSeudonimos(7)
    for _ in range(20):
        assert g.generar("PERSONA", "María Fernández Ruiz").split()[0] in _MUJERES
        assert g.generar("PERSONA", "Juan García López").split()[0] in _HOMBRES
    assert g.generar("PERSONA", "García").split()[0] not in _MUJERES + _HOMBRES
