# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Detección en catalán, gallego, euskera e inglés."""
import pytest

from anonimizador.detectores import Anonimizador, detectar_idioma


def tipos(texto):
    return {(h.tipo, h.texto) for h in Anonimizador().hallazgos(texto)}


@pytest.mark.parametrize("texto,esperado", [
    # catalán
    ("El Sr. Jordi Puig i Serra signa el contracte", ("PERSONA", "Jordi Puig i Serra")),
    ("Nom i cognoms: Núria Vila Costa", ("PERSONA", "Núria Vila Costa")),
    ("viu al Carrer de Mallorca 245, 3r 2a", ("DIRECCION", "Carrer de Mallorca 245, 3r 2a")),
    ("Data de naixement: 3 de maig de 1980", ("FECHA_NAC", "3 de maig de 1980")),
    # gallego
    ("Dona Uxía Varela Lema asinou", ("PERSONA", "Uxía Varela Lema")),
    ("veciña da Rúa do Franco 12", ("DIRECCION", "Rúa do Franco 12")),
    ("Nome e apelidos: Xosé Castro Otero", ("PERSONA", "Xosé Castro Otero")),
    ("Nacemento: 12 de xullo de 1975", ("FECHA_NAC", "12 de xullo de 1975")),
    # euskera
    ("Iker Etxeberria Agirre jauna etorri da", ("PERSONA", "Iker Etxeberria Agirre")),
    ("Nagusia kalea 12, Bilbo", ("DIRECCION", "Nagusia kalea 12")),
    ("Izena eta abizenak: Ane Goikoetxea Urrutia", ("PERSONA", "Ane Goikoetxea Urrutia")),
    ("Atzo Kepa Zabaleta etorri zen", ("PERSONA", "Kepa Zabaleta")),
    ("Jaiotze data: 1985/04/23", ("FECHA_NAC", "1985/04/23")),
    # inglés
    ("Dear Mr. John Smith,", ("PERSONA", "John Smith")),
    ("DOB: March 5, 1990", ("FECHA_NAC", "March 5, 1990")),
    ("SSN 123-45-6789", ("ID_EXT", "123-45-6789")),
    ("NI number AB 12 34 56 C", ("ID_EXT", "AB 12 34 56 C")),
    ("lives at 221B Baker Street, London", ("DIRECCION", "221B Baker Street")),
    ("London NW1 6XE", ("CP", "NW1 6XE")),
    ("Call (555) 123-4567", ("TELEFONO", "(555) 123-4567")),
    ("Passport no. 123456789", ("PASAPORTE", "123456789")),
    ("passport number 533401287", ("PASAPORTE", "533401287")),
    ("Passport number: AB1234567", ("PASAPORTE", "AB1234567")),
    ("Pasaporte número PAA123456", ("PASAPORTE", "PAA123456")),
])
def test_detecta_idiomas(texto, esperado):
    assert esperado in tipos(texto)


@pytest.mark.parametrize("texto,idioma", [
    ("Ahir vaig parlar amb la meva germana i també amb els seus amics", "ca"),
    ("Onte falei cunha veciña e tamén cos seus fillos, que xa non viven aquí", "gl"),
    ("Atzo lagunekin egon nintzen eta oso ondo pasatu genuen etxean", "eu"),
    ("Yesterday I went to the office and met with the team for an hour", "en"),
    ("Ayer fui a la oficina y hablé con el equipo durante una hora", "es"),
])
def test_idioma(texto, idioma):
    assert detectar_idioma(texto) == idioma


@pytest.mark.parametrize("texto", [
    "The Ministry of Health published the report in London",
    "La Generalitat de Catalunya i l'Ajuntament de Barcelona",
    "A Xunta de Galicia aprobou o orzamento",
    "Eusko Jaurlaritzak txostena argitaratu du",
])
def test_sin_falsos_positivos_idiomas(texto):
    assert {t for t, _ in tipos(texto)} <= {"CP"} and not any(t == "PERSONA" for t, _ in tipos(texto))


@pytest.mark.parametrize("texto", ["The passport number must be valid.", "Bring your passport, please."])
def test_pasaporte_necesita_cifras(texto):
    """«passport number» marcaba la palabra «number» como número de pasaporte."""
    assert not any(t == "PASAPORTE" for t, _ in tipos(texto))


def test_cargos_ingleses_no_son_nombres():
    """La IA de nombres marcaba «Tenant» o «Landlord» al principio de línea como si fueran personas."""
    from anonimizador.detectores import crear_detector_nombres
    ia = crear_detector_nombres()
    if not ia.disponible:
        pytest.skip("IA de nombres no instalada")
    texto = ("Landlord: Ms Emily Carter, residing at 14 Willow Road.\n"
             "Tenant: Mr Daniel Hughes, born on 14/05/1988.\n\nLandlord\nTenant")
    personas = {h.texto for h in Anonimizador({"PERSONA"}, ia=ia).hallazgos(texto) if h.tipo == "PERSONA"}
    assert "Emily Carter" in personas and "Daniel Hughes" in personas
    assert not personas & {"Tenant", "Landlord"}
