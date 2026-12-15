# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pruebas de la versión 4: OCR, imágenes, perfiles, informe y nuevos formatos."""
import io
import zipfile
from email.message import EmailMessage

import docx
import fitz
import pytest
from PIL import Image, ImageDraw, ImageFont

from anonimizador.detectores import PERFILES, Anonimizador, Restaurador
from anonimizador.procesadores import anonimizar_archivo, extraer_texto

TEXTO = "De una parte D. Juan Carlos García López, con DNI 12345678Z y móvil 612 345 678."


def _imagen_texto(texto, tam=(1400, 160)):
    img = Image.new("RGB", tam, "white")
    d = ImageDraw.Draw(img)
    d.text((20, 40), texto, fill="black", font=ImageFont.load_default(size=44))
    b = io.BytesIO(); img.save(b, "PNG")
    return b.getvalue()


def _firma():
    img = Image.new("RGB", (500, 160), "white")
    d = ImageDraw.Draw(img)
    d.line([(30, 120), (90, 40), (130, 130), (190, 50), (260, 110), (330, 60), (420, 100), (470, 80)], fill=(20, 20, 60), width=5)
    b = io.BytesIO(); img.save(b, "PNG")
    return b.getvalue()


def _cara():
    skimage = pytest.importorskip("skimage")
    from skimage import data
    b = io.BytesIO(); Image.fromarray(data.astronaut()).save(b, "JPEG")
    return b.getvalue()


def test_pdf_escaneado_con_ocr(tmp_path):
    # PDF que es solo una imagen (como un escaneo)
    pix = fitz.Pixmap(_imagen_texto("Paciente D. Juan Carlos García López, DNI 12345678Z", (1700, 200)))
    d = fitz.open(); p = d.new_page(width=595, height=842)
    p.insert_image(fitz.Rect(20, 20, 575, 90), pixmap=pix)
    p.insert_image(fitz.Rect(0, 0, 595, 842), pixmap=fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 10, 10), False), overlay=False)
    ruta = tmp_path / "escaneo.pdf"; d.save(ruta)
    an = Anonimizador()
    salida, avisos = anonimizar_archivo(ruta, tmp_path / "out", an)
    tipos = {an.tipo_de[e] for e in an.ocurrencias}
    assert "DNI" in tipos and "PERSONA" in tipos
    texto = fitz.open(salida)[0].get_text()   # la capa OCR del resultado
    assert "12345678Z" not in texto and "García" not in texto


def test_imagenes_docx(tmp_path):
    ruta = tmp_path / "a.docx"
    w = docx.Document(); w.add_paragraph("Adjunto foto, firma y DNI.")
    for datos in (_cara(), _firma(), _imagen_texto("DNI 12345678Z"), _imagen_texto("Logotipo empresa")):
        w.add_picture(io.BytesIO(datos))
    w.save(ruta)
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    descr = " ".join(an.descripcion.values()).lower()
    assert "cara" in descr and "firma" in descr and "dni" in descr
    assert sum(1 for e in an.ocurrencias if an.tipo_de[e] == "IMAGEN") == 3   # el logotipo se deja
    assert "[IMAGEN_1]" not in an.correspondencias_usadas()


def test_imagen_desmarcada_no_se_tapa(tmp_path):
    ruta = tmp_path / "a.docx"
    w = docx.Document(); w.add_picture(io.BytesIO(_firma())); w.save(ruta)
    an = Anonimizador()
    anonimizar_archivo(ruta, tmp_path / "out", an)
    original = zipfile.ZipFile(ruta).read([n for n in zipfile.ZipFile(ruta).namelist() if "media" in n][0])
    an.excluir("[IMAGEN_1]"); an.reiniciar_estadisticas()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out2", an)
    z = zipfile.ZipFile(salida)
    assert z.read([n for n in z.namelist() if "media" in n][0]) == original


def test_imagen_en_pdf(tmp_path):
    d = fitz.open(); p = d.new_page()
    p.insert_text((50, 60), "Informe", fontsize=12)
    p.insert_image(fitz.Rect(50, 100, 250, 300), stream=_cara())
    ruta = tmp_path / "f.pdf"; d.save(ruta)
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    assert any(an.tipo_de[e] == "IMAGEN" for e in an.ocurrencias)
    pix = fitz.open(salida)[0].get_pixmap(clip=fitz.Rect(55, 105, 95, 140))
    assert len(set(pix.samples)) < 12   # la zona de la foto queda lisa


def test_pptx(tmp_path):
    pptx = pytest.importorskip("pptx")
    prs = pptx.Presentation(); s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "Cliente: Juan García López"
    s.placeholders[1].text = "DNI 12345678Z · juan@correo.es"
    s.notes_slide.notes_text_frame.text = "Llamar al 612 345 678"
    prs.core_properties.author = "Yo"
    ruta = tmp_path / "p.pptx"; prs.save(ruta)
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", Anonimizador())
    texto = extraer_texto(salida)
    assert "García" not in texto and "12345678Z" not in texto and "[PERSONA_1]" in texto
    r = pptx.Presentation(salida)
    assert "612" not in r.slides[0].notes_slide.notes_text_frame.text
    assert r.core_properties.author == ""


def _odt(ruta, texto):
    contenido = f"""<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.2">
<office:body><office:text><text:p>{texto[:20]}<text:span>{texto[20:]}</text:span></text:p></office:text></office:body>
</office:document-content>"""
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
        z.writestr("content.xml", contenido)
        z.writestr("META-INF/manifest.xml", '<?xml version="1.0"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"/>')


def test_odt(tmp_path):
    ruta = tmp_path / "a.odt"; _odt(ruta, TEXTO)
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", Anonimizador())
    texto = extraer_texto(salida)
    assert "García" not in texto and "[DNI_1]" in texto
    z = zipfile.ZipFile(salida)
    assert z.infolist()[0].filename == "mimetype" and z.infolist()[0].compress_type == zipfile.ZIP_STORED


def test_eml_con_adjunto(tmp_path):
    m = EmailMessage()
    m["From"] = "Juan García López <juan.garcia@gmail.com>"; m["To"] = "rrhh@empresa.es"
    m["Subject"] = "Baja de D. Juan García López"; m["Received"] = "from 192.168.1.10"
    m.set_content("Hola, mi DNI es 12345678Z y mi móvil 612 345 678.")
    m.add_alternative("<p>Hola, mi DNI es <b>12345678Z</b></p>", subtype="html")
    w = docx.Document(); w.add_paragraph(TEXTO); b = io.BytesIO(); w.save(b)
    m.add_attachment(b.getvalue(), maintype="application", subtype="vnd.openxmlformats-officedocument.wordprocessingml.document",
                     filename="justificante Juan García López.docx")
    ruta = tmp_path / "c.eml"; ruta.write_bytes(m.as_bytes())
    an = Anonimizador()
    salida, _ = anonimizar_archivo(ruta, tmp_path / "out", an)
    crudo = salida.read_text(errors="ignore")
    assert "12345678Z" not in crudo and "juan.garcia@gmail.com" not in crudo and "192.168" not in crudo
    from email import policy
    from email.parser import BytesParser
    r = BytesParser(policy=policy.default).parsebytes(salida.read_bytes())
    adj = next(r.iter_attachments())
    assert "García" not in adj.get_filename()
    assert "12345678Z" not in docx.Document(io.BytesIO(adj.get_payload(decode=True))).paragraphs[0].text
    # y se puede restaurar
    rest, _ = anonimizar_archivo(salida, tmp_path / "rest", Restaurador(an.originales), sufijo="_restaurado")
    assert "12345678Z" in extraer_texto(rest)


def test_perfiles():
    a = Anonimizador(PERFILES["Sanitario"])
    t, _ = a.anonimizar_texto("NHC: 1234567. Tarjeta sanitaria ANDA123456789012.")
    assert "[NHC_1]" in t and "[CIP_1]" in t
    a = Anonimizador(PERFILES["Legal"])
    t, _ = a.anonimizar_texto("Procedimiento Ordinario 123/2023. NIG 28079 42 1 2023 0012345. Ref. catastral 9872023VH5797S0001WX.")
    assert "[EXPEDIENTE_1]" in t and "[NIG_1]" in t and "[CATASTRO_1]" in t
    a = Anonimizador(PERFILES["RR. HH."])
    t, _ = a.anonimizar_texto("Nº de empleado: E-4521. Salario bruto anual de 32.500,00 €.")
    assert "[EMPLEADO_1]" in t and "[SALARIO_1]" in t
    # el perfil general no toca estos datos
    t, _ = Anonimizador(PERFILES["General"]).anonimizar_texto("Salario bruto anual de 32.500,00 €.")
    assert "32.500,00" in t


def test_ocr_tolerante():
    a = Anonimizador()
    hs = a.hallazgos("con DNI 123456787 y juan.garcia(Qgmail.com", ocr=True)
    assert {h.tipo for h in hs} >= {"DNI", "EMAIL"}
    assert not a.hallazgos("Factura 123456787", ocr=False)
