# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Prueba de funcionamiento del programa ya instalado:  Anonimizador.exe --autotest [carpeta]
Genera documentos de ejemplo, los anonimiza con todas las funciones y comprueba el resultado."""
import io
import sys
import tempfile
import traceback
import zipfile
from email.message import EmailMessage
from pathlib import Path

TEXTO = "Contrato entre D. Juan Carlos García López, con DNI 12345678Z, móvil 612 345 678 y correo juan.garcia@gmail.com."


def _png_texto(texto, tam=(1700, 200)):
    """Imagen PNG con un texto (para comprobar que el OCR encuentra datos en imágenes)."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", tam, "white")
    ImageDraw.Draw(img).text((20, 50), texto, fill="black", font=ImageFont.load_default(size=48))
    b = io.BytesIO(); img.save(b, "PNG")
    return b.getvalue()


def _png_firma():
    """Imagen PNG que imita una firma manuscrita."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (500, 160), "white")
    ImageDraw.Draw(img).line([(30, 120), (90, 40), (130, 130), (190, 50), (260, 110), (330, 60), (420, 100)],
                             fill=(20, 20, 60), width=5)
    b = io.BytesIO(); img.save(b, "PNG")
    return b.getvalue()


def crear_ejemplos(d: Path):
    """Crea en la carpeta d documentos de ejemplo con datos inventados en todos los formatos admitidos."""
    import docx
    import fitz
    import openpyxl
    d.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(); doc.new_page().insert_text((50, 72), TEXTO, fontsize=9); doc.save(d / "texto.pdf")
    doc = fitz.open(); p = doc.new_page()
    p.insert_image(fitz.Rect(0, 0, 595, 842), pixmap=fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 10, 10), False))
    p.insert_image(fitz.Rect(20, 20, 575, 90), pixmap=fitz.Pixmap(_png_texto("Paciente D. Juan Carlos García López, DNI 12345678Z")))
    doc.save(d / "escaneado.pdf")
    w = docx.Document(); w.add_paragraph(TEXTO); w.add_picture(io.BytesIO(_png_firma()))
    w.add_picture(io.BytesIO(_png_texto("DNI 12345678Z", (900, 160)))); w.save(d / "word.docx")
    wb = openpyxl.Workbook(); ws = wb.active; ws.append(["Nombre", "DNI", "Importe"]); ws.append(["Lucía Moreno", "11111111H", 10])
    wb.save(d / "excel.xlsx")
    try:
        import pptx
        prs = pptx.Presentation(); s = prs.slides.add_slide(prs.slide_layouts[1])
        s.shapes.title.text = "Cliente: Juan García López"; s.placeholders[1].text = "DNI 12345678Z"
        prs.save(d / "presentacion.pptx")
    except Exception:
        pass
    m = EmailMessage(); m["From"] = "Juan García López <juan.garcia@gmail.com>"; m["To"] = "rrhh@empresa.es"
    m["Subject"] = "Mi DNI"; m.set_content(TEXTO); (d / "correo.eml").write_bytes(m.as_bytes())
    contenido = ('<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
                 f'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:text><text:p>{TEXTO}</text:p>'
                 '</office:text></office:body></office:document-content>')
    with zipfile.ZipFile(d / "libreoffice.odt", "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
        z.writestr("content.xml", contenido)


def ejecutar(carpeta=None):
    """Ejecuta la prueba completa y muestra cada comprobación. Devuelve 0 si todo va bien (código de salida)."""
    from . import __version__
    from .detectores import Anonimizador, DetectorNombresTransformer, Restaurador
    from .imagenes import _cascadas, ruta_tessdata
    from .informe import generar_informe
    from .procesadores import anonimizar_archivo, extraer_texto

    base = Path(carpeta) if carpeta else Path(tempfile.mkdtemp(prefix="anonimizador_autotest_"))
    lineas, fallos = [f"Anonimizador {__version__} - autotest en {base}"], 0

    def comprobar(nombre, ok, detalle=""):
        nonlocal fallos
        fallos += 0 if ok else 1
        lineas.append(f"[{'OK' if ok else 'FALLO'}] {nombre}" + (f" - {detalle}" if detalle else ""))

    try:
        ia = DetectorNombresTransformer()
        comprobar("IA local de nombres (RoBERTa-BNE, ONNX)", ia.disponible)
        if ia.disponible:
            p = ia.detecta("Informe de la paciente Yaiza Tabares Cubillo, atendida por el Dr. Eneko Arrizurieta.")
            comprobar("IA de nombres reconoce nombres poco comunes", len(p) == 2, ", ".join(h.texto for h in p))
        from .detectores import detectar_idioma
        prueba = Anonimizador(ia=ia).anonimizar_texto(
            "Dear Mr. John Smith, DOB: March 5, 1990. Nom i cognoms: Núria Vila Costa. Iker Etxeberria jauna. "
            "Dona Uxía Varela Lema, Rúa do Franco 12.")[0]
        comprobar("Detección en catalán, gallego, euskera e inglés",
                  all(x not in prueba for x in ("Smith", "March 5", "Núria", "Etxeberria", "Uxía", "Franco 12")), prueba[:80] + "…")
        comprobar("Datos de OCR (tessdata)", bool(ruta_tessdata()), str(ruta_tessdata()))
        comprobar("Detector de caras (OpenCV)", bool(_cascadas()))
        crear_ejemplos(base / "ejemplos")
        an = Anonimizador(ia=ia if ia.disponible else None)
        originales, salidas = [], []
        for ruta in sorted((base / "ejemplos").iterdir()):
            try:
                salida, avisos = anonimizar_archivo(ruta, base / "Anonimizados", an)
                texto = extraer_texto(salida)
                limpio = all(x not in texto for x in ("12345678Z", "García", "612 345 678", "juan.garcia@gmail.com"))
                comprobar(f"Anonimizar {ruta.name}", limpio, salida.name)
                originales.append(ruta); salidas.append(salida)
            except Exception as e:
                comprobar(f"Anonimizar {ruta.name}", False, repr(e))
        imagenes = sum(1 for e in an.ocurrencias if an.tipo_de[e] == "IMAGEN")
        comprobar("Imágenes con datos detectadas (firma + DNI escaneado)", imagenes >= 2, f"{imagenes} imágenes")
        from .comprobacion import comprobar as comprobacion_final
        sospechas = comprobacion_final(salidas, an)
        comprobar("Comprobación final sin datos a la vista", not sospechas,
                  "; ".join(f"{x.archivo}: {x.texto} ({x.donde})" for x in sospechas[:5]))
        informe = generar_informe(base / "Anonimizados" / "INFORME.pdf", an, originales, salidas, [], {"perfil": "General"})
        comprobar("Informe PDF", informe.exists() and informe.stat().st_size > 2000)
        docx_out = next((s for s in salidas if s.suffix == ".docx"), None)
        if docx_out:
            rest, _ = anonimizar_archivo(docx_out, base / "Restaurados", Restaurador(an.originales), sufijo="_restaurado")
            comprobar("Restaurar Word", "12345678Z" in extraer_texto(rest))
    except Exception:
        fallos += 1
        lineas.append("[FALLO] Error inesperado:\n" + traceback.format_exc())
    lineas.append("RESULTADO: " + ("TODO CORRECTO" if fallos == 0 else f"{fallos} FALLO(S)"))
    informe_txt = base / "autotest_resultado.txt"
    informe_txt.write_text("\n".join(lineas), encoding="utf-8")
    try:
        print("\n".join(lineas))
    except Exception:
        pass
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    sys.exit(ejecutar(sys.argv[1] if len(sys.argv) > 1 else None))
