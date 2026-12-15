"""Correos de Outlook robustos, cabeceras de dirección y listas recordadas."""
from email import policy
from email.parser import BytesParser
from pathlib import Path

from anonimizador.detectores import Anonimizador, CATEGORIAS, Restaurador
from anonimizador.procesadores import _anonimizar_direcciones, _anonimizar_html, _prop_msg, anonimizar_archivo


class _MsgRaro:
    """Imita un .msg real con el destinatario mal codificado (gb2312)."""
    sender = "Ana Gómez <ana.gomez@empresa.es>"
    header = {"To": "Luis Pérez <luis.perez@empresa.es>"}

    @property
    def to(self):
        raise UnicodeDecodeError("gb2312", b"\xea", 0, 1, "illegal multibyte sequence")


def test_propiedad_msg_mal_codificada_usa_cabecera():
    assert _prop_msg(_MsgRaro(), "to", "To") == "Luis Pérez <luis.perez@empresa.es>"
    assert _prop_msg(_MsgRaro(), "sender", "From").startswith("Ana")


def test_cabeceras_de_direccion_validas_y_sin_datos():
    an = Anonimizador(set(CATEGORIAS))
    v = _anonimizar_direcciones("Bob Sender <bob@example.com>, Juan García <juan.garcia@gmail.com>", an)
    assert "bob@example.com" not in v and "juan.garcia" not in v and "Sender" not in v and "García" not in v
    assert v.count("oculto@example.invalid") == 2 and "[EMAIL_1]" in v and "[PERSONA_" in v
    seud = Anonimizador(set(CATEGORIAS), modo="seudonimo")
    v2 = _anonimizar_direcciones("Juan García <juan.garcia@gmail.com>", seud)
    assert "@example.com" in v2 and "oculto@" not in v2


def test_nombre_partido_por_etiquetas_html():
    an = Anonimizador(set(CATEGORIAS))
    an.anonimizar_texto("Firmado: Juan García López")
    html = _anonimizar_html("<p>Saludos de <b>Juan</b> García&nbsp;López y &quot;Juan García López&quot;</p>", an)
    assert "García" not in html and "Juan" not in html


def test_eml_con_cabeceras_se_restaura(tmp_path):
    eml = tmp_path / "c.eml"
    eml.write_bytes(b"From: Juan Garcia Lopez <juan.garcia@gmail.com>\r\nTo: maria.ruiz@hotmail.com\r\n"
                    b"Subject: Contrato de Juan Garcia Lopez\r\n\r\nHola, soy Juan Garcia Lopez.\r\n")
    an = Anonimizador(set(CATEGORIAS))
    sal, _ = anonimizar_archivo(eml, tmp_path / "out", an)
    msg = BytesParser(policy=policy.default).parsebytes(Path(sal).read_bytes())
    assert "gmail" not in str(msg["From"]) and "hotmail" not in str(msg["To"])
    texto = Restaurador(an.correspondencias_clave()).anonimizar_texto(str(msg["From"]))[0]
    assert "juan.garcia@gmail.com" in texto


def test_lista_nunca_ocultar_ignora_espacios():
    an = Anonimizador({"PERSONA"}, excluidas=["Juan   García López"])
    assert an.anonimizar_texto("Firmado: Juan García López")[0] == "Firmado: Juan García López"


def test_presupuesto_tipo_formulario_sin_falsos_nombres():
    """Texto inventado con la forma de un presupuesto en PDF (líneas juntadas, productos en inglés)."""
    from anonimizador.detectores import crear_detector_nombres
    ia = crear_detector_nombres()
    texto = ("PRESUPUESTO Fecha 02/03/2026 Lucía Romero Vidal Cliente Universidad de Ejemplo Nombre, Apellido "
             "Pablo Navarro Molina 28001 Madrid Tipo de Contrato Campus Número de Contrato 12345678 "
             "AAD-38391 Online Subscription Fixed Lic VL M365 A3 Unified Edu Sub Per User 47,75 € "
             "Volume Licensing SQL Server Standard Core Gastos de gestion: Nombre: IVA 21%: 17,80")
    an = Anonimizador(set(CATEGORIAS) - {"FECHA"}, ia=ia if ia.disponible else None)
    hs = an.hallazgos(texto)
    personas = sorted(h.texto for h in hs if h.tipo == "PERSONA")
    assert personas == ["Lucía Romero Vidal", "Pablo Navarro Molina"], personas
    assert [h.texto for h in hs if h.tipo == "CP"] == ["28001"]
