# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Análisis de imágenes 100 % local: caras (OpenCV), firmas (heurística) y texto personal (OCR de Tesseract
integrado en PyMuPDF). También genera las imágenes de sustitución."""
import hashlib
import io
import sys
from pathlib import Path


def ruta_tessdata():
    """Carpeta con los idiomas de Tesseract (OCR) incluidos en el programa, o None si no están."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    for c in (base / "tessdata", Path(__file__).resolve().parent.parent / "tessdata"):
        if (c / "spa.traineddata").exists():
            return str(c)
    return None


def idiomas_ocr():
    """Idiomas de OCR disponibles, en el formato de Tesseract («spa+cat+eng»)."""
    td = ruta_tessdata()
    if not td:
        return None
    return "spa+eng" if (Path(td) / "eng.traineddata").exists() else "spa"


def huella(datos: bytes) -> str:
    """Huella SHA-256 corta de una imagen, para reconocerla si aparece varias veces."""
    return hashlib.sha1(datos).hexdigest()[:16]


# ------------------------------------------------------------------ OCR
def ocr_pixmap(pix):
    """Devuelve el texto reconocido en un fitz.Pixmap (cadena vacía si no hay OCR disponible)."""
    import fitz
    td = ruta_tessdata()
    if not td:
        return ""
    try:
        if pix.alpha:
            pix = fitz.Pixmap(pix, 0)
        if pix.n not in (1, 3):
            pix = fitz.Pixmap(fitz.csRGB, pix)
        pdf = pix.pdfocr_tobytes(language=idiomas_ocr(), tessdata=td)
        with fitz.open("pdf", pdf) as d:
            return d[0].get_text()
    except Exception:
        return ""


# ------------------------------------------------------------------ caras
_CASCADAS = None


def _cascadas():
    """Clasificadores de caras de OpenCV (frontal y perfil), cargados una sola vez."""
    global _CASCADAS
    if _CASCADAS is None:
        try:
            import cv2
            base = Path(cv2.data.haarcascades)
            _CASCADAS = [cv2.CascadeClassifier(str(base / n)) for n in
                         ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml")]
            _CASCADAS = [c for c in _CASCADAS if not c.empty()]
        except Exception:
            _CASCADAS = []
    return _CASCADAS


def detectar_caras(gris):
    """gris: array numpy uint8. Devuelve lista de (x, y, w, h)."""
    caras = []
    alto, ancho = gris.shape[:2]
    minimo = max(24, int(min(alto, ancho) * 0.06))
    for c in _cascadas():
        try:
            for (x, y, w, h) in c.detectMultiScale(gris, scaleFactor=1.1, minNeighbors=6, minSize=(minimo, minimo)):
                caras.append((int(x), int(y), int(w), int(h)))
        except Exception:
            pass
    return caras


def _a_gris(datos: bytes):
    """Abre una imagen (con transparencia sobre fondo blanco) y devuelve (imagen, gris, HSV) como arrays."""
    import numpy as np
    from PIL import Image
    img = Image.open(io.BytesIO(datos))
    img.load()
    if img.mode in ("RGBA", "LA", "P"):
        fondo = Image.new("RGB", img.size, "white")
        img = img.convert("RGBA")
        fondo.paste(img, mask=img.split()[-1])
        img = fondo
    rgb = img.convert("RGB")
    return img, np.asarray(rgb.convert("L")), np.asarray(rgb.convert("HSV"))


def parece_firma(gris, hsv) -> bool:
    """Heurística: fondo casi blanco, pocos trazos oscuros, sin color y formato apaisado."""
    alto, ancho = gris.shape[:2]
    if alto < 20 or ancho < 60:
        return False
    proporcion = ancho / alto
    if not 1.3 <= proporcion <= 9:
        return False
    blancos = (gris > 200).mean()
    oscuros = (gris < 110).mean()
    saturacion = (hsv[..., 1] > 90).mean()
    return blancos > 0.75 and 0.004 < oscuros < 0.2 and saturacion < 0.15


def analizar_imagen(datos: bytes, an, ocr=True):
    """Devuelve una lista de motivos ('cara', 'firma', 'datos personales: DNI...') para ocultar la imagen."""
    try:
        img, gris, hsv = _a_gris(datos)
    except Exception:
        return []
    alto, ancho = gris.shape[:2]
    if ancho * alto < 40 * 40:
        return []
    motivos = []
    if detectar_caras(gris):
        motivos.append("foto con cara")
    texto = ""
    if ocr and ancho >= 120 and alto >= 40:
        import fitz
        try:
            pix = fitz.Pixmap(datos)
            if max(pix.width, pix.height) < 1000:  # OCR más fiable a mayor resolución
                factor = min(3.0, 1500 / max(pix.width, pix.height))
                buf = io.BytesIO()
                img.convert("RGB").resize((int(ancho * factor), int(alto * factor))).save(buf, "PNG")
                pix = fitz.Pixmap(buf.getvalue())
            texto = ocr_pixmap(pix)
        except Exception:
            texto = ""
    if texto.strip():
        tipos = {h.tipo for h in an.hallazgos(texto.replace("\n", " "), ocr=True) if h.tipo != "IMAGEN"}
        if tipos:
            from .detectores import CATEGORIAS
            motivos.append("contiene " + ", ".join(sorted(CATEGORIAS[t][1].lower() for t in tipos)))
    if not motivos and len(texto.strip()) < 8 and parece_firma(gris, hsv):
        motivos.append("posible firma")
    return motivos


def imagen_sustituta(datos: bytes, formato=None, etiqueta="IMAGEN OCULTA") -> bytes:
    """Imagen gris del mismo tamaño y formato con el texto de la etiqueta."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        orig = Image.open(io.BytesIO(datos))
        tam, formato = orig.size, formato or orig.format or "PNG"
    except Exception:
        tam, formato = (400, 300), formato or "PNG"
    img = Image.new("RGB", tam, (205, 210, 218))
    d = ImageDraw.Draw(img)
    texto = etiqueta
    try:
        fuente = ImageFont.load_default(size=max(10, min(tam) // 8))
    except TypeError:
        fuente = ImageFont.load_default()
    caja = d.textbbox((0, 0), texto, font=fuente)
    tw, th = caja[2] - caja[0], caja[3] - caja[1]
    if tw > tam[0] * 0.95:
        try:
            fuente = ImageFont.load_default(size=max(8, int(max(10, min(tam) // 8) * tam[0] * 0.9 / tw)))
            caja = d.textbbox((0, 0), texto, font=fuente)
            tw, th = caja[2] - caja[0], caja[3] - caja[1]
        except TypeError:
            pass
    d.text(((tam[0] - tw) / 2, (tam[1] - th) / 2), texto, fill=(55, 65, 81), font=fuente)
    buf = io.BytesIO()
    formato = {"JPG": "JPEG", "TIF": "TIFF", "MPO": "JPEG"}.get(formato.upper(), formato.upper())
    if formato not in ("PNG", "JPEG", "GIF", "BMP", "TIFF", "WEBP"):
        formato = "PNG"
    img.save(buf, formato)
    return buf.getvalue()
