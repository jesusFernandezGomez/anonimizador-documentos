# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pruebas automáticas de la detección. Ejecutar con:  python -m pytest tests"""
import pytest

from anonimizador.detectores import Anonimizador, restaurar_texto


def tipos(texto, **kw):
    a = Anonimizador(**kw)
    return {(h.tipo, h.texto) for h in a.hallazgos(texto)}


@pytest.mark.parametrize("texto,esperado", [
    ("DNI 12345678Z", ("DNI", "12345678Z")),
    ("dni: 12.345.678-Z", ("DNI", "12.345.678-Z")),
    ("NIE X1234567L", ("DNI", "X1234567L")),
    ("correo juan.garcia@gmail.com.", ("EMAIL", "juan.garcia@gmail.com")),
    ("móvil 612 345 678", ("TELEFONO", "612 345 678")),
    ("tel. +34 612345678", ("TELEFONO", "+34 612345678")),
    ("fijo 91 123 45 67", ("TELEFONO", "91 123 45 67")),
    ("IBAN ES91 2100 0418 4502 0005 1332", ("IBAN", "ES91 2100 0418 4502 0005 1332")),
    ("tarjeta 4111 1111 1111 1111", ("TARJETA", "4111 1111 1111 1111")),
    ("NSS 28/12345678/40", ("NSS", "28/12345678/40")),
    ("vive en C/ Mayor 12, 3º B", ("DIRECCION", "C/ Mayor 12, 3º B")),
    ("en Avenida de la Constitución, 45, piso 2", ("DIRECCION", "Avenida de la Constitución, 45, piso 2")),
    ("28013 Madrid", ("CP", "28013")),
    ("coche 1234 BCD", ("MATRICULA", "1234 BCD")),
    ("IP 192.168.1.10", ("IP", "192.168.1.10")),
    ("D. Juan Carlos García López firmó", ("PERSONA", "Juan Carlos García López")),
    ("MARÍA DEL CARMEN RUIZ DÍAZ", ("PERSONA", "MARÍA DEL CARMEN RUIZ DÍAZ")),
    ("Martínez Sánchez, Laura acudió", ("PERSONA", "Martínez Sánchez, Laura")),
    ("la Sra. Pérez firmó", ("PERSONA", "Pérez")),
    ("Paciente: Iker Etxebarria", ("PERSONA", "Iker Etxebarria")),
    ("Fdo.: Kevin Smith", ("PERSONA", "Kevin Smith")),
    ("fecha de nacimiento: 12/03/1980", ("FECHA_NAC", "12/03/1980")),
    ("pasaporte nº PAA123456", ("PASAPORTE", "PAA123456")),
])
def test_detecta(texto, esperado):
    assert esperado in tipos(texto)


@pytest.mark.parametrize("texto", [
    "DNI 12345678A",                 # letra de control incorrecta
    "IBAN ES00 2100 0418 4502 0005 1332",  # IBAN no válido
    "La calle está cortada por obras",
    "El Banco Santander y la Comunidad de Madrid",
    "Según el Tribunal Supremo, la Ley Orgánica 3/2018 aplica",
    "Importe total: 1.234,56 euros",
    "CONTRATO DE ARRENDAMIENTO",
    "Factura 2024-0001 del 3 de mayo",
])
def test_no_falsos_positivos(texto):
    assert tipos(texto) == set()


def test_misma_persona_misma_etiqueta():
    a = Anonimizador()
    t1, _ = a.anonimizar_texto("D. Juan García López vino. Luego JUAN GARCÍA LÓPEZ se fue.")
    assert t1.count("[PERSONA_1]") == 2


def test_palabras_personalizadas_y_excepciones():
    a = Anonimizador(personalizadas=["Proyecto Fénix"], excluidas=["Laura Martínez"])
    t, _ = a.anonimizar_texto("El Proyecto Fénix lo lleva Laura Martínez.")
    assert "[DATO_1]" in t and "Laura Martínez" in t


def test_excluir_tras_revision_mantiene_numeracion():
    a = Anonimizador()
    a.anonimizar_texto("D. Juan García y Dña. Ana López, DNI 12345678Z")
    a.excluir("[PERSONA_1]")
    a.reiniciar_estadisticas()
    t, _ = a.anonimizar_texto("D. Juan García y Dña. Ana López, DNI 12345678Z")
    assert "Juan García" in t and "[PERSONA_2]" in t and "[DNI_1]" in t


def test_tachado():
    a = Anonimizador(modo="tachado")
    t, _ = a.anonimizar_texto("DNI 12345678Z")
    assert "12345678Z" not in t and "█" in t


def test_restaurar():
    a = Anonimizador()
    t, _ = a.anonimizar_texto("D. Juan García López, DNI 12345678Z")
    respuesta = "El cliente [PERSONA_1] (con [ DNI_1 ]) está al corriente."
    assert restaurar_texto(respuesta, a.originales) == "El cliente Juan García López (con 12345678Z) está al corriente."
