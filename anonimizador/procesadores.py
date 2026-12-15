# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Anonimización de PDF (también escaneados, con OCR local), Word, Excel, PowerPoint, OpenDocument,
correos (.eml/.msg), CSV y texto."""
import csv
import io
import re
import zipfile
from pathlib import Path

from .detectores import Anonimizador, _sin_tildes

FORMATOS = (".pdf", ".docx", ".xlsx", ".xlsm", ".pptx", ".odt", ".ods", ".odp", ".eml", ".msg", ".txt", ".csv", ".md")
EXT_IMAGEN = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".webp")


def _opciones(an):
    """Opciones de procesado del anonimizador (OCR, imágenes, limpieza). El Restaurador no tiene: se usan valores neutros."""
    return getattr(an, "opciones", None) or {"ocr": False, "imagenes": "no", "capa_ocr": False}


def _limpiar(an):
    """True si hay que eliminar datos ocultos (comentarios, control de cambios, hojas ocultas...)."""
    return _opciones(an).get("limpiar", False)


def _modo_imagenes(an):
    """Qué hacer con las imágenes: «no» (no tocarlas), «auto» (solo las que tienen datos) o «todas»."""
    if "IMAGEN" not in getattr(an, "activas", set()):
        return "no"
    return _opciones(an).get("imagenes", "auto")


def _registrar_imagen(an, datos_huella, descripcion):
    """Da de alta la imagen en la tabla (para poder revisarla) y dice si hay que taparla."""
    clave = an._clave("IMAGEN", datos_huella)
    res = an.etiqueta("IMAGEN", datos_huella, contexto=descripcion)
    if res == datos_huella:  # el usuario la desmarcó en la revisión
        return None
    etq = an.tabla.get(clave)
    if etq and etq not in an.descripcion:
        an.descripcion[etq] = descripcion
    return etq or "[IMAGEN]"


def decidir_imagen(an, datos: bytes, donde: str, cache: dict):
    """Devuelve la etiqueta si la imagen debe ocultarse, o None."""
    from .imagenes import analizar_imagen, huella
    modo = _modo_imagenes(an)
    if modo == "no":
        return None
    h = huella(datos)
    cache = getattr(an, "cache_imagenes", cache)  # se reutiliza entre el análisis y el guardado
    if h not in cache:
        cache[h] = ["imagen"] if modo == "todas" else analizar_imagen(datos, an, ocr=_opciones(an).get("ocr", True))
    motivos = cache[h]
    if not motivos:
        return None
    return _registrar_imagen(an, h, f"{', '.join(motivos).capitalize()} · {donde}")


# ======================================================================= PDF
_FUENTES_BASE14 = {("sans", False, False): "helv", ("sans", True, False): "hebo", ("sans", False, True): "heit",
                   ("sans", True, True): "hebi", ("serif", False, False): "tiro", ("serif", True, False): "tibo",
                   ("serif", False, True): "tiit", ("serif", True, True): "tibi", ("mono", False, False): "cour",
                   ("mono", True, False): "cobo", ("mono", False, True): "coit", ("mono", True, True): "cobi"}


def _estilo_original(spans, r):
    """Fuente, tamaño y color del texto original que hay bajo r, para que la sustitución se parezca."""
    import fitz
    mejor, area = None, 0.0
    for sp in spans:
        a = abs(fitz.Rect(sp["bbox"]) & r)
        if a > area:
            mejor, area = sp, a
    if not mejor:
        return "helv", None, (0, 0, 0), None
    nombre = (mejor.get("font") or "").lower()
    if any(x in nombre for x in ("cour", "mono", "consol", "code")):
        familia = "mono"
    elif any(x in nombre for x in ("times", "serif", "roman", "tiro", "tibo", "georgia", "garamond", "cambria", "book",
                                  "minion", "palatino")) and "sans" not in nombre:
        familia = "serif"
    else:
        familia = "sans"
    flags = mejor.get("flags", 0)
    negrita = bool(flags & 16) or "bold" in nombre or "black" in nombre or nombre.endswith(("bo", "bi"))
    cursiva = bool(flags & 2) or "italic" in nombre or "oblique" in nombre
    c = mejor.get("color", 0)
    color = ((c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255)
    base = mejor.get("origin", (0, None))[1]
    return _FUENTES_BASE14[(familia, negrita, cursiva)], mejor.get("size"), color, base


def _marcar(pagina, r, etq, an, spans=(), pendientes=None):
    """Marca r para borrar de verdad lo que hay debajo. El texto sustituto se escribe después, con la fuente,
    el tamaño, el color y la línea base del original (así no se descuadran tablas ni párrafos)."""
    import fitz
    if an.modo == "tachado":
        pagina.add_redact_annot(r, fill=(0, 0, 0))
        return
    # Etiquetas: fondo gris claro para que se vea qué se ha ocultado. Seudónimos: sin fondo, que parezca el original.
    relleno = False if an.modo == "seudonimo" else (0.92, 0.92, 0.92)
    if not etq or pendientes is None:
        pagina.add_redact_annot(r, fill=relleno if etq else (0.92, 0.92, 0.92))
        return
    pagina.add_redact_annot(r, fill=relleno)
    fuente, tam, color, base = _estilo_original(spans, r)
    tam = tam or r.height * 0.8
    ancho = fitz.get_text_length(etq, fontname=fuente, fontsize=tam)
    if ancho > r.width + 1:
        tam *= (r.width + 1) / ancho
    tam = max(4, tam)
    if base is None or not (r.y0 - 1 <= base <= r.y1 + 1):
        base = r.y1 - (r.height - tam) / 2 - tam * 0.22
    pendientes.append((fitz.Point(r.x0, base), etq, fuente, tam, color))


def _limite_de_palabra(r, palabras):
    """True si el rectángulo encontrado empieza y acaba en límite de palabra («Gil» no dentro de «Gilberto»)."""
    import fitz
    tol = 1.5
    dentro = [w for w in palabras if fitz.Rect(w[:4]).intersects(r) and abs(fitz.Rect(w[:4]) & r) > 0.3 * abs(fitz.Rect(w[:4]))]
    if not dentro:
        return True
    ini = min(dentro, key=lambda w: w[0])
    fin = max(dentro, key=lambda w: w[2])
    texto_ini, texto_fin = ini[4], fin[4]

    def letra(c):
        return c.isalnum()
    # el principio de r coincide con el principio de la palabra (o lo que hay antes no es letra)
    ok_ini = r.x0 <= ini[0] + tol or not letra(texto_ini[max(0, int((r.x0 - ini[0]) / max(1e-3, (ini[2] - ini[0]) / max(1, len(texto_ini)))) - 1)])
    ok_fin = r.x1 >= fin[2] - tol or not letra(texto_fin[min(len(texto_fin) - 1, int((r.x1 - fin[0]) / max(1e-3, (fin[2] - fin[0]) / max(1, len(texto_fin)))))])
    return ok_ini and ok_fin


def _no_cruzar_lineas_cortas(h, texto):
    """En PDF las líneas se juntan para encontrar datos partidos en dos líneas. Pero en tablas y formularios
    eso pega celdas: «Ana Gil Romero» + «Empleado» + «DNI». Si un nombre cruza un salto de línea y la línea
    es corta (celda, título), se corta en el salto."""
    from .detectores import Hallazgo, _recortar_persona
    if h.tipo != "PERSONA" or "\n" not in texto[h.inicio:h.fin]:
        return h
    corte = texto.index("\n", h.inicio)
    linea = texto[texto.rfind("\n", 0, h.inicio) + 1:corte]
    siguiente = texto[corte + 1:h.fin]
    from .detectores import _tiene_nombre_conocido
    if len(linea.split()) > 6 and len(siguiente.split()) <= 2 and _tiene_nombre_conocido(siguiente):
        return h   # párrafo normal: «… firmado por Juan García\nLópez» sigue siendo un nombre
    nuevo = _recortar_persona(Hallazgo(h.inicio, corte, h.tipo, texto[h.inicio:corte]))
    return nuevo


def anonimizar_pdf(ruta_in: Path, ruta_out: Path, an: Anonimizador, avisos: list):
    """Anonimiza un PDF conservando su maquetación.

    Por cada página: se extrae el texto (con OCR local si la página es escaneada), se detectan los datos y
    se buscan sus rectángulos en la página. Cada zona se marca como redacción de PyMuPDF, que borra de verdad
    el texto y los píxeles de debajo pero no las líneas ni los fondos de las tablas. Después se escribe el texto
    de sustitución con la fuente, el tamaño y el color originales (ver _estilo_original y _marcar). También
    tapa fotos con caras, firmas e imágenes con datos, vacía los metadatos y, si hubo OCR, añade una capa de
    texto invisible para que la IA pueda leer las páginas escaneadas.
    """
    import fitz  # PyMuPDF (usar 1.26.x: la 2.x desplaza el texto al aplicar las redacciones)
    from .imagenes import detectar_caras, huella, idiomas_ocr, ruta_tessdata

    opciones = _opciones(an)
    tessdata = ruta_tessdata() if opciones.get("ocr") else None
    doc = fitz.open(ruta_in)
    if doc.needs_pass:
        raise ValueError("el PDF está protegido con contraseña")
    if _limpiar(an):
        from .limpieza import limpiar_pdf
        limpiar_pdf(doc, an, ruta_in.name)
    sin_texto, paginas_ocr, cache, n_imagenes = 0, set(), {}, 0
    for pagina in doc:
        num = pagina.number + 1
        texto = pagina.get_text("text")
        tp, es_ocr = None, False
        area_pagina = abs(pagina.rect)
        imagenes = pagina.get_image_info(xrefs=True)
        escaneada = not texto.strip() and any(abs(fitz.Rect(i["bbox"]) & pagina.rect) > 0.5 * area_pagina for i in imagenes)
        if not texto.strip() and imagenes:
            if tessdata:
                try:
                    tp = pagina.get_textpage_ocr(language=idiomas_ocr(), dpi=300, full=True, tessdata=tessdata)
                    texto = pagina.get_text("text", textpage=tp)
                    es_ocr = True
                    paginas_ocr.add(pagina.number)
                except Exception:
                    sin_texto += 1
            else:
                sin_texto += 1
        # Se sustituyen los saltos de línea por espacios (misma longitud) para detectar datos partidos en dos líneas
        hallazgos = [_no_cruzar_lineas_cortas(h, texto) for h in an.hallazgos(texto.replace("\n", " "), ocr=es_ocr)]
        hallazgos = sorted((h for h in hallazgos if h), key=lambda h: -(h.fin - h.inicio))
        usados, pendientes = [], []
        try:
            spans = [sp for b in pagina.get_text("dict", textpage=tp)["blocks"] for ln in b.get("lines", ())
                     for sp in ln.get("spans", ()) if sp.get("text", "").strip()]
            palabras = pagina.get_text("words", textpage=tp)
        except Exception:
            spans, palabras = [], []
        for h in hallazgos:
            etq = an.etiqueta(h.tipo, h.texto)
            fragmentos = [f for f in texto[h.inicio:h.fin].split("\n") if f.strip()]
            for frag in fragmentos:
                rects = pagina.search_for(frag.strip(), textpage=tp)
                if not rects and " " in frag:
                    rects = [r for palabra in frag.split() if len(palabra) > 2 for r in pagina.search_for(palabra, textpage=tp)]
                for r in rects:
                    if any(abs((r & u).get_area()) > 0.5 * r.get_area() for u in usados if r.intersects(u)):
                        continue
                    if not _limite_de_palabra(r, palabras):
                        continue
                    usados.append(r)
                    _marcar(pagina, r, etq, an, spans, pendientes)
        # Imágenes: fotos, firmas, DNI escaneados...
        if _modo_imagenes(an) != "no":
            for info in imagenes:
                bbox = fitz.Rect(info["bbox"]) & pagina.rect
                if bbox.is_empty or abs(bbox) < 400:
                    continue
                if abs(bbox) > 0.5 * area_pagina:
                    # página escaneada completa: se tapan solo las caras que aparezcan en ella
                    try:
                        import numpy as np
                        pix = pagina.get_pixmap(dpi=100, colorspace=fitz.csGRAY, clip=bbox)
                        gris = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
                        for (x, y, w, hh) in detectar_caras(gris):
                            f = 72 / 100
                            r = fitz.Rect(bbox.x0 + x * f, bbox.y0 + y * f, bbox.x0 + (x + w) * f, bbox.y0 + (y + hh) * f)
                            r = r + (-r.width * 0.25, -r.height * 0.35, r.width * 0.25, r.height * 0.25)
                            etq = _registrar_imagen(an, huella(pix.samples) + f"{x}{y}", f"Foto con cara · {ruta_in.name}, pág. {num}")
                            if etq:
                                _marcar(pagina, r & pagina.rect, etq, an)
                                n_imagenes += 1
                    except Exception:
                        pass
                    continue
                xref = info.get("xref") or 0
                if xref <= 0:
                    continue
                try:
                    pix = fitz.Pixmap(doc, xref)
                    if pix.n - pix.alpha > 3:
                        pix = fitz.Pixmap(fitz.csRGB, pix)
                    datos = pix.tobytes("png")
                except Exception:
                    continue
                etq = decidir_imagen(an, datos, f"{ruta_in.name}, pág. {num}", cache)
                if etq:
                    _marcar(pagina, bbox, etq if an.modo != "tachado" else "", an)
                    n_imagenes += 1
        # Se elimina de verdad lo que hay bajo las zonas marcadas (texto y píxeles), no es un recuadro encima
        # (las líneas y fondos de tablas no se tocan: solo texto e imágenes bajo las zonas marcadas)
        pagina.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
        for punto, etq, fuente, tam, color in pendientes:
            try:
                pagina.insert_text(punto, etq, fontname=fuente, fontsize=tam, color=color)
            except Exception:
                pagina.insert_text(punto, etq, fontname="helv", fontsize=tam, color=color)
    if sin_texto:
        avisos.append(f"{sin_texto} página(s) escaneadas no se han podido leer con OCR: revísalas a mano.")
    if paginas_ocr:
        an.avisos_info.append(f"{ruta_in.name}: {len(paginas_ocr)} página(s) escaneadas leídas con OCR local.")
    if n_imagenes:
        an.avisos_info.append(f"{ruta_in.name}: {n_imagenes} imagen(es) tapadas.")
    doc.set_metadata({})
    try:
        doc.del_xml_metadata()
    except Exception:
        pass
    if paginas_ocr and opciones.get("capa_ocr") and tessdata:
        # Capa de texto invisible en las páginas escaneadas, para que la IA pueda leerlas
        nuevo = fitz.open()
        for pagina in doc:
            if pagina.number in paginas_ocr:
                try:
                    pix = pagina.get_pixmap(dpi=200)
                    with fitz.open("pdf", pix.pdfocr_tobytes(language=idiomas_ocr(), tessdata=tessdata)) as tmp:
                        nuevo.insert_pdf(tmp)
                    continue
                except Exception:
                    pass
            nuevo.insert_pdf(doc, from_page=pagina.number, to_page=pagina.number)
        doc.close()
        doc = nuevo
    doc.save(ruta_out, garbage=4, deflate=True, clean=True)
    doc.close()


# ======================================================================= utilidades XML
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
TEXT_NS = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"


class _Hueco:
    """Un trozo de texto dentro del XML (el .text de un nodo o el .tail)."""
    __slots__ = ("nodo", "attr")

    def __init__(self, nodo, attr):
        self.nodo, self.attr = nodo, attr

    def get(self):
        return getattr(self.nodo, self.attr) or ""

    def set(self, v):
        setattr(self.nodo, self.attr, v)


def _reemplazar_en_huecos(huecos, an):
    """Reemplaza los datos de un párrafo aunque estén repartidos en varios trozos, conservando el formato."""
    if not huecos:
        return
    texto = "".join(h.get() for h in huecos)
    hallazgos = an.hallazgos(texto)
    if not hallazgos:
        return
    limites, pos = [], 0
    for h in huecos:
        n = len(h.get())
        limites.append((pos, pos + n))
        pos += n
    nuevos = [list(h.get()) for h in huecos]
    for hz in reversed(hallazgos):
        etq = an.etiqueta(hz.tipo, hz.texto)
        primero = True
        for i, (a, b) in enumerate(limites):
            if b <= hz.inicio or a >= hz.fin:
                continue
            ini, fin = max(a, hz.inicio) - a, min(b, hz.fin) - a
            nuevos[i][ini:fin] = [etq] if primero else []
            primero = False
    for h, chars in zip(huecos, nuevos):
        h.set("".join(chars))


def _anonimizar_parrafo_xml(p, an: Anonimizador, ns=W_NS):
    """Anonimiza un párrafo de Word, PowerPoint u OpenDocument juntando el texto de todos sus fragmentos
    (un mismo nombre puede estar partido en varios w:t por cambios de formato).
    """
    nodos = list(p.iter(f"{{{ns}}}t"))
    _reemplazar_en_huecos([_Hueco(t, "text") for t in nodos], an)
    if ns == W_NS:
        for t in nodos:
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def _procesar_imagenes_zip(ruta: Path, an, avisos, carpetas=("word/media/", "ppt/media/", "Pictures/")):
    """Analiza las imágenes de un .docx/.pptx/.odt y sustituye las que contienen datos personales."""
    if _modo_imagenes(an) == "no":
        return
    from .imagenes import imagen_sustituta
    cache, cambios = {}, {}
    with zipfile.ZipFile(ruta) as z:
        for info in z.infolist():
            if info.filename.startswith(carpetas) and info.filename.lower().endswith(EXT_IMAGEN):
                datos = z.read(info)
                etq = decidir_imagen(an, datos, f"{ruta.name.replace('_anonimizado', '')}, {Path(info.filename).name}", cache)
                if etq:
                    texto = "IMAGEN OCULTA" if an.modo == "tachado" else etq.strip("[]").replace("_", " ") + " OCULTA"
                    cambios[info.filename] = imagen_sustituta(datos, Path(info.filename).suffix[1:], texto)
    if cambios:
        _reescribir_zip(ruta, cambios)
        an.avisos_info.append(f"{ruta.name}: {len(cambios)} imagen(es) sustituidas.")


def _reescribir_zip(ruta: Path, cambios: dict):
    """Reescribe un archivo zip (docx, pptx, odt...) sustituyendo las partes indicadas en cambios."""
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    with zipfile.ZipFile(ruta) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            datos = cambios.get(info.filename, zin.read(info))
            # en OpenDocument el «mimetype» debe ir el primero y sin comprimir
            tipo = zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
            zout.writestr(info, datos, compress_type=tipo)
    tmp.replace(ruta)


def anonimizar_docx(ruta_in: Path, ruta_out: Path, an: Anonimizador, avisos: list):
    """Anonimiza un Word: cuerpo, encabezados, pies, notas al pie, comentarios, propiedades e imágenes."""
    import docx

    if _limpiar(an):
        from .limpieza import limpiar_docx
        ruta_out.write_bytes(ruta_in.read_bytes())
        limpiar_docx(ruta_out, an)
        ruta_in = ruta_out
    d = docx.Document(ruta_in)
    partes = [d.part]
    for s in d.sections:
        for hf in (s.header, s.footer, s.first_page_header, s.first_page_footer, s.even_page_header, s.even_page_footer):
            try:
                if not hf.is_linked_to_previous:
                    partes.append(hf.part)
            except Exception:
                pass
    # Notas al pie, comentarios, etc.
    for rel in d.part.rels.values():
        if rel.is_external:
            continue
        nombre = str(rel.target_part.partname)
        if any(x in nombre for x in ("footnotes", "endnotes", "comments")):
            partes.append(rel.target_part)
    vistos = set()
    for parte in partes:
        if id(parte) in vistos:
            continue
        vistos.add(id(parte))
        elemento = getattr(parte, "element", None)
        if elemento is None:
            try:
                from docx.oxml import parse_xml
                elemento = parse_xml(parte.blob)
                for p in elemento.iter(f"{{{W_NS}}}p"):
                    _anonimizar_parrafo_xml(p, an)
                from lxml import etree
                parte._blob = etree.tostring(elemento, xml_declaration=True, encoding="UTF-8", standalone=True)
            except Exception:
                avisos.append(f"No se pudo revisar la parte {parte.partname}")
            continue
        for p in elemento.iter(f"{{{W_NS}}}p"):
            _anonimizar_parrafo_xml(p, an)
    cp = d.core_properties
    for campo in ("author", "last_modified_by", "title", "subject", "keywords", "comments", "category"):
        try:
            setattr(cp, campo, "")
        except Exception:
            pass
    d.save(ruta_out)
    _limpiar_core_xml(ruta_out)
    _procesar_imagenes_zip(ruta_out, an, avisos)


# ======================================================================= PPTX (PowerPoint)
def _limpiar_core_xml(ruta: Path):
    """Vacía autor, último en modificar, etc. de docProps/core.xml (Office)."""
    from lxml import etree
    with zipfile.ZipFile(ruta) as z:
        if "docProps/core.xml" not in z.namelist():
            return
        raiz = etree.fromstring(z.read("docProps/core.xml"))
    for e in raiz:
        nombre = etree.QName(e).localname
        if nombre in ("creator", "lastModifiedBy", "title", "subject", "keywords", "description", "category"):
            e.text = ""
    _reescribir_zip(ruta, {"docProps/core.xml": etree.tostring(raiz, xml_declaration=True, encoding="UTF-8", standalone=True)})


def anonimizar_pptx(ruta_in: Path, ruta_out: Path, an: Anonimizador, avisos: list):
    """Anonimiza un PowerPoint: diapositivas, notas del orador, propiedades e imágenes."""
    from lxml import etree
    if _limpiar(an):
        from .limpieza import limpiar_pptx
        ruta_out.write_bytes(ruta_in.read_bytes())
        limpiar_pptx(ruta_out, an)
        ruta_in = ruta_out
    cambios = {}
    with zipfile.ZipFile(ruta_in) as z:
        for nombre in z.namelist():
            if re.match(r"ppt/(slides/slide|notesSlides/notesSlide|comments/comment|commentAuthors|diagrams/data)\w*\.xml$", nombre) \
                    or nombre in ("ppt/commentAuthors.xml",):
                raiz = etree.fromstring(z.read(nombre))
                for p in raiz.iter(f"{{{A_NS}}}p"):
                    _anonimizar_parrafo_xml(p, an, A_NS)
                # comentarios: el texto está en <p:text>
                for t in raiz.iter("{http://schemas.openxmlformats.org/presentationml/2006/main}text"):
                    _reemplazar_en_huecos([_Hueco(t, "text")], an)
                for autor in raiz.iter("{http://schemas.openxmlformats.org/presentationml/2006/main}cmAuthor"):
                    autor.set("name", "Autor"); autor.set("initials", "A")
                cambios[nombre] = etree.tostring(raiz, xml_declaration=True, encoding="UTF-8", standalone=True)
    ruta_out.write_bytes(ruta_in.read_bytes())
    _reescribir_zip(ruta_out, cambios)
    _limpiar_core_xml(ruta_out)
    _procesar_imagenes_zip(ruta_out, an, avisos)


# ======================================================================= OpenDocument (.odt, .ods, .odp)
def _huecos_odf(p):
    """Lista de trozos de texto (.text y .tail) de un párrafo OpenDocument, sin entrar en párrafos anidados."""
    huecos = []

    def recorrer(e):
        huecos.append(_Hueco(e, "text"))
        for hijo in e:
            if hijo.tag in (f"{{{TEXT_NS}}}p", f"{{{TEXT_NS}}}h"):
                continue  # los párrafos anidados (notas) se procesan aparte
            recorrer(hijo)
            huecos.append(_Hueco(hijo, "tail"))
    recorrer(p)
    return huecos


def anonimizar_odf(ruta_in: Path, ruta_out: Path, an: Anonimizador, avisos: list):
    """Anonimiza documentos de LibreOffice (.odt, .ods, .odp): content.xml, styles.xml, metadatos e imágenes."""
    from lxml import etree
    if _limpiar(an):
        from .limpieza import limpiar_odf
        ruta_out.write_bytes(ruta_in.read_bytes())
        limpiar_odf(ruta_out, an)
        ruta_in = ruta_out
    cambios = {}
    with zipfile.ZipFile(ruta_in) as z:
        for nombre in ("content.xml", "styles.xml"):
            if nombre not in z.namelist():
                continue
            raiz = etree.fromstring(z.read(nombre))
            for p in list(raiz.iter(f"{{{TEXT_NS}}}p", f"{{{TEXT_NS}}}h")):
                _reemplazar_en_huecos(_huecos_odf(p), an)
            cambios[nombre] = etree.tostring(raiz, xml_declaration=True, encoding="UTF-8")
        if "meta.xml" in z.namelist():
            raiz = etree.fromstring(z.read("meta.xml"))
            for e in raiz.iter():
                if etree.QName(e).localname in ("initial-creator", "creator", "title", "subject", "keyword", "description"):
                    e.text = ""
            cambios["meta.xml"] = etree.tostring(raiz, xml_declaration=True, encoding="UTF-8")
    ruta_out.write_bytes(ruta_in.read_bytes())
    _reescribir_zip(ruta_out, cambios)
    _procesar_imagenes_zip(ruta_out, an, avisos)


# ======================================================================= Correo (.eml, .msg)
_CABECERAS_FUERA = ("received", "return-path", "x-", "dkim-signature", "arc-", "authentication-results", "message-id",
                    "in-reply-to", "references", "thread-", "delivered-to", "list-", "received-spf")


def _sustituir_conocidos_html(html, an):
    """Datos ya conocidos (p. ej. de la parte de texto del correo) partidos por etiquetas HTML o &nbsp;:
    «Juan <b>García</b>» también se sustituye."""
    import html as html_mod
    if not (hasattr(an, "etiqueta") and hasattr(an, "tipo_de")):
        return html   # restauración: no hay datos nuevos que buscar
    sep = r"(?:\s|&nbsp;|&#160;|<[^>]+>)+"
    for etq, original in sorted(an.originales.items(), key=lambda x: -len(x[1])):
        palabras = original.split()
        tipo = an.tipo_de.get(etq, "")
        if len(palabras) < 2 or tipo == "IMAGEN" or an.excluido(tipo, original):
            continue
        patron = re.compile(r"(?<![\w@])" + sep.join(re.escape(html_mod.escape(p, quote=False)) for p in palabras)
                            + r"(?![\w@])", re.IGNORECASE)
        if patron.search(html):
            html = patron.sub(lambda m: html_mod.escape(an.etiqueta(tipo, original), quote=False), html)
    return html


def _anonimizar_html(html, an):
    """Anonimiza el cuerpo HTML de un correo conservando las etiquetas: primero los datos ya conocidos
    (por si el HTML parte un nombre en varios trozos) y luego el texto de cada nodo.
    """
    import html as html_mod
    html = _sustituir_conocidos_html(html, an)
    partes = re.split(r"(<[^>]+>)", html)
    for i, parte in enumerate(partes):
        if parte.startswith("<"):
            partes[i] = re.sub(r"mailto:[^\"'>\s]+", lambda m: "mailto:" + an.anonimizar_texto(m.group(0)[7:])[0], parte)
        elif parte.strip():
            # se decodifican las entidades (&quot;, &aacute;, &nbsp;…) para que no corten nombres ni correos
            texto = html_mod.unescape(parte).replace("\xa0", " ")
            nuevo = an.anonimizar_texto(texto)[0]
            partes[i] = parte if nuevo == texto else html_mod.escape(nuevo, quote=False)
    return "".join(partes)


_CABECERAS_DIRECCION = ("From", "To", "Cc", "Bcc", "Reply-To", "Sender")


def _anonimizar_direcciones(valor, an):
    """«Nombre Apellido <correo@dominio>» -> cabecera válida sin datos. Las etiquetas no son direcciones válidas
    (el módulo email las descartaría), así que en ese caso van en el nombre visible y la dirección queda como
    oculto@example.invalid. El nombre visible de un remitente o destinatario se trata siempre como persona."""
    from email.utils import formataddr, getaddresses
    excl = {e.strip().lower() for e in getattr(an, "excluidas", [])}
    salida = []
    for nombre, correo in getaddresses([str(valor)]):
        nombre, correo = (nombre or "").strip(), (correo or "").strip()
        if not nombre and not correo:
            continue
        n2 = an.anonimizar_texto(nombre)[0] if nombre else ""
        if (nombre and n2 == nombre and hasattr(an, "etiqueta") and "PERSONA" in getattr(an, "activas", ()) and re.search(r"[^\W\d_]", nombre)
                and nombre.lower() not in excl and not an.excluido("PERSONA", nombre)):
            n2 = an.etiqueta("PERSONA", nombre, contexto=f"cabecera del correo: {nombre}")
        c2 = an.anonimizar_texto(correo)[0] if correo else ""
        if c2 and re.fullmatch(r"[^@\s<>\[\]]+@[^@\s<>\[\]]+", c2):
            salida.append(formataddr((n2, c2)) if n2 else c2)
        elif c2:
            visible = f"{n2} {c2}".strip() if n2 != c2 else c2
            salida.append(formataddr((visible, "oculto@example.invalid")))
        else:
            salida.append(formataddr((n2, "oculto@example.invalid")))
    return ", ".join(salida)


def _anonimizar_mensaje(msg, an, avisos, nombre):
    """Anonimiza un correo (email.message): quita cabeceras técnicas con datos, anonimiza remitente,
    destinatarios y asunto, el cuerpo en texto y HTML, y los adjuntos que sean de un formato admitido.
    """
    import tempfile
    from email.message import EmailMessage
    for clave in list(msg.keys()):
        if clave.lower().startswith(_CABECERAS_FUERA):
            del msg[clave]
    for cab in ("From", "To", "Cc", "Bcc", "Reply-To", "Sender", "Subject"):
        valores = msg.get_all(cab)
        if valores:
            del msg[cab]
            for v in valores:
                if cab in _CABECERAS_DIRECCION:
                    nuevo = _anonimizar_direcciones(v, an)
                    if nuevo:
                        msg[cab] = nuevo
                else:
                    msg[cab] = an.anonimizar_texto(str(v))[0]
    partes = list(msg.walk()) if msg.is_multipart() else [msg]
    for parte in partes:
        if parte.is_multipart():
            continue
        tipo = parte.get_content_type()
        archivo = parte.get_filename()
        if archivo:
            ext = Path(archivo).suffix.lower()
            datos = parte.get_payload(decode=True) or b""
            nuevo_nombre = an.anonimizar_texto(Path(archivo).stem)[0] + ext
            if ext in PROCESADORES:
                with tempfile.TemporaryDirectory() as tmp:
                    origen = Path(tmp) / f"adjunto{ext}"
                    origen.write_bytes(datos)
                    actual = getattr(an, "archivo_actual", "")
                    salida, av = anonimizar_archivo(origen, Path(tmp) / "out", an)
                    an.archivo_actual = actual
                    avisos += [f"adjunto {archivo}: {a}" for a in av]
                    parte.set_payload(salida.read_bytes())
            elif ext in EXT_IMAGEN:
                etq = decidir_imagen(an, datos, f"{nombre}, adjunto {nuevo_nombre}", {})
                if etq:
                    from .imagenes import imagen_sustituta
                    parte.set_payload(imagen_sustituta(datos, ext[1:]))
            else:
                parte.set_payload(b"")
                avisos.append(f"Adjunto {archivo} eliminado (formato que no se puede anonimizar).")
            from email import encoders
            del parte["Content-Transfer-Encoding"]
            encoders.encode_base64(parte)
            parte.set_param("filename", nuevo_nombre, header="Content-Disposition")
            if parte.get_param("name"):
                parte.set_param("name", nuevo_nombre)
        elif tipo == "text/plain":
            parte.set_content(an.anonimizar_texto(parte.get_content())[0], subtype="plain")
        elif tipo == "text/html":
            parte.set_content(_anonimizar_html(parte.get_content(), an), subtype="html")
    return msg


def anonimizar_eml(ruta_in: Path, ruta_out: Path, an: Anonimizador, avisos: list):
    """Anonimiza un correo .eml."""
    from email import policy
    from email.parser import BytesParser
    msg = BytesParser(policy=policy.default).parsebytes(ruta_in.read_bytes())
    msg = _anonimizar_mensaje(msg, an, avisos, ruta_in.name)
    ruta_out.write_bytes(msg.as_bytes(policy=policy.default))


def _limpio(v):
    """Texto de una propiedad de .msg sin caracteres nulos ni espacios sobrantes."""
    return str(v).replace("\x00", "").replace("\r", " ").replace("\n", " ").strip() if v else ""


def _prop_msg(m, nombre, cabecera=None):
    """Lee una propiedad de un .msg sin fallar: algunos correos reales traen textos con una codificación
    declarada incorrecta (p. ej. gb2312). Si no se puede decodificar, se usa la cabecera de transporte o
    la lista de destinatarios."""
    try:
        return getattr(m, nombre)
    except Exception:
        pass
    try:
        if cabecera and m.header is not None and m.header.get(cabecera):
            return str(m.header.get(cabecera))
    except Exception:
        pass
    if nombre in ("to", "cc", "bcc"):
        tipo = {"to": 1, "cc": 2, "bcc": 3}[nombre]
        partes = []
        try:
            for r in m.recipients:
                if int(getattr(r, "type", 0) or 0) % 4 != tipo:
                    continue
                for campo in ("formatted", "email", "name"):
                    try:
                        v = getattr(r, campo)
                        if v:
                            partes.append(_limpio(v))
                            break
                    except Exception:
                        continue
        except Exception:
            pass
        return "; ".join(partes)
    return ""


def _msg_a_mensaje(m):
    """Convierte un correo de Outlook (.msg, con extract-msg) en un email.message equivalente, con sus adjuntos."""
    from email.message import EmailMessage
    from email.utils import format_datetime
    e = EmailMessage()
    for cab, nombre in (("From", "sender"), ("To", "to"), ("Cc", "cc"), ("Subject", "subject")):
        valor = _limpio(_prop_msg(m, nombre, cab))
        if valor:
            try:
                e[cab] = valor
            except Exception:
                e[cab] = valor.encode("ascii", "replace").decode()
    try:
        if m.date:
            e["Date"] = format_datetime(m.date) if not isinstance(m.date, str) else _limpio(m.date)
    except Exception:
        pass
    cuerpo = _prop_msg(m, "body") or ""
    e.set_content(str(cuerpo).replace("\x00", ""))
    html = _prop_msg(m, "htmlBody")
    if html:
        html = html.decode("utf-8", "replace") if isinstance(html, bytes) else str(html)
        e.add_alternative(html.replace("\x00", ""), subtype="html")
    try:
        adjuntos = list(m.attachments)
    except Exception:
        adjuntos = []
    for adj in adjuntos:
        try:
            nombre = _limpio(getattr(adj, "longFilename", None) or getattr(adj, "shortFilename", None)) or "adjunto"
            datos = getattr(adj, "data", None)
        except Exception:
            continue
        if isinstance(datos, (bytes, bytearray)):
            e.add_attachment(bytes(datos), maintype="application", subtype="octet-stream", filename=nombre)
        elif datos is not None and hasattr(datos, "attachments"):
            # correo de Outlook incrustado: se convierte en .eml para anonimizarlo también
            from email import policy
            interno = _msg_a_mensaje(datos)
            asunto = _limpio(interno["Subject"]) or "correo adjunto"
            base = Path(nombre).stem if nombre != "adjunto" else asunto
            e.add_attachment(interno.as_bytes(policy=policy.default), maintype="application", subtype="octet-stream",
                             filename=f"{base[:60]}.eml")
    return e


def msg_a_eml(ruta: Path):
    """Convierte un correo de Outlook (.msg) en un EmailMessage estándar."""
    import extract_msg
    m = extract_msg.openMsg(str(ruta))
    try:
        return _msg_a_mensaje(m)
    finally:
        m.close()


def anonimizar_msg(ruta_in: Path, ruta_out: Path, an: Anonimizador, avisos: list):
    """Anonimiza un correo de Outlook (.msg). El resultado se guarda como .eml, que se abre igual en Outlook."""
    from email import policy
    msg = _anonimizar_mensaje(msg_a_eml(ruta_in), an, avisos, ruta_in.name)
    ruta_out.write_bytes(msg.as_bytes(policy=policy.default))
    avisos.append("El correo de Outlook se ha guardado como .eml (se abre con Outlook, Thunderbird o el Bloc de notas).")


# ======================================================================= XLSX
CABECERAS = {
    "PERSONA": ("nombre", "apellido", "apellidos", "titular", "cliente", "paciente", "empleado", "trabajador",
                "contacto", "responsable", "persona", "nombre completo", "alumno", "usuario",
                "nom", "cognom", "cognoms", "nom i cognoms", "pacient", "client", "treballador",      # catalán
                "nome", "apelido", "apelidos", "nome e apelidos", "traballador",                       # gallego
                "izena", "abizena", "abizenak", "izen abizenak", "langilea", "bezeroa", "gaixoa",      # euskera
                "name", "first name", "last name", "surname", "full name", "patient", "customer",       # inglés
                "employee", "contact", "given name", "family name"),
    "DNI": ("dni", "nie", "nif", "documento", "doc identidad", "pasaporte", "dni/nie", "nif/nie", "nan",
            "passaport", "passport", "id number", "national id"),
    "EMAIL": ("email", "e-mail", "correo", "correo electronico", "mail", "correu", "correu electronic",
              "posta elektronikoa", "helbide elektronikoa", "email address"),
    "TELEFONO": ("telefono", "tel", "tlf", "tfno", "movil", "celular", "phone", "telf", "telefon", "mobil",
                 "telefonoa", "mugikorra", "mobile", "telephone", "phone number"),
    "DIRECCION": ("direccion", "domicilio", "calle", "address", "direccion postal", "adreca", "domicili",
                  "enderezo", "helbidea", "street", "home address"),
    "IBAN": ("iban", "cuenta", "cuenta bancaria", "ccc", "n cuenta"),
    "NSS": ("nss", "seguridad social", "n seguridad social", "naf", "n afiliacion", "afiliacion"),
    "NHC": ("nhc", "historia", "historia clinica", "n historia", "episodio", "n episodio"),
    "CIP": ("cip", "tsi", "tarjeta sanitaria"),
    "EXPEDIENTE": ("expediente", "n expediente", "procedimiento", "autos"),
    "EMPLEADO": ("n empleado", "id empleado", "codigo empleado", "matricula empleado", "legajo"),
    "SALARIO": ("salario", "sueldo", "salario bruto", "bruto anual", "retribucion", "neto", "liquido", "salary", "sou", "soldata"),
    "ID_EXT": ("ssn", "social security number", "ni number", "national insurance number", "nino"),
}


def _tipo_por_cabecera(valor, activas):
    """Si el encabezado de una columna indica un dato personal («Nombre», «DNI», «Teléfono»...),
    devuelve su tipo; así toda la columna se oculta aunque el valor suelto no lo parezca.
    """
    if not isinstance(valor, str):
        return None
    v = re.sub(r"[^a-z0-9/ ]", " ", _sin_tildes(valor.lower()))
    v = re.sub(r"\s+", " ", v).strip()
    if not v or len(v) > 30 or len(v.split()) > 4 or re.search(r"\d", v) or "@" in valor:
        return None
    for tipo, claves in CABECERAS.items():
        if tipo in activas and (v in claves or any(v.startswith(c + " ") for c in claves)):
            return tipo
    return None


def anonimizar_xlsx(ruta_in: Path, ruta_out: Path, an: Anonimizador, avisos: list):
    """Anonimiza un Excel: celdas (por contenido y por el encabezado de la columna), nombres de hoja,
    comentarios y propiedades. Las fórmulas no se tocan. En .xlsm se conservan las macros.
    """
    import openpyxl

    keep_vba = ruta_in.suffix.lower() == ".xlsm"
    wb = openpyxl.load_workbook(ruta_in, keep_vba=keep_vba)
    if _limpiar(an):
        from .limpieza import limpiar_libro
        limpiar_libro(wb, an, ruta_in.name)
    for ws in wb.worksheets:
        # Columnas cuyo encabezado indica datos personales (busca en las 5 primeras filas)
        columnas = {}
        fila_cabecera = {}
        nombre_cabecera = {}
        for fila in ws.iter_rows(min_row=1, max_row=min(5, ws.max_row)):
            for c in fila:
                tipo = _tipo_por_cabecera(c.value, an.activas)
                if tipo and c.column not in columnas:
                    columnas[c.column] = tipo
                    fila_cabecera[c.column] = c.row
                    nombre_cabecera[c.column] = str(c.value).strip()
        for fila in ws.iter_rows():
            for c in fila:
                v = c.value
                if v is None or c.data_type == "f" or (isinstance(v, str) and v.startswith("=")):
                    continue
                if c.column in columnas and c.row > fila_cabecera[c.column] and str(v).strip():
                    nuevo = an.etiqueta(columnas[c.column], str(v).strip(),
                                        contexto=f"Hoja «{ws.title}», columna «{nombre_cabecera[c.column]}», celda {c.coordinate}")
                    if nuevo != str(v).strip():
                        c.value = nuevo
                    continue
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    s = str(int(v)) if float(v).is_integer() else str(v)
                    if len(s) >= 9:
                        nuevo, hs = an.anonimizar_texto(s)
                        if hs:
                            c.value = nuevo
                    continue
                if isinstance(v, str):
                    nuevo, hs = an.anonimizar_texto(v)
                    if hs:
                        c.value = nuevo
        # Comentarios de celdas
        for fila in ws.iter_rows():
            for c in fila:
                if c.comment:
                    c.comment = None
    wb.properties.creator = ""
    wb.properties.lastModifiedBy = ""
    wb.save(ruta_out)


# ======================================================================= TXT / CSV
def _leer_texto(ruta: Path):
    """Lee un archivo de texto probando UTF-8, Windows-1252 y Latin-1. Devuelve (texto, codificación)."""
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return ruta.read_text(encoding=enc), enc
        except UnicodeDecodeError:
            continue
    return ruta.read_text(encoding="utf-8", errors="replace"), "utf-8"


def anonimizar_txt(ruta_in: Path, ruta_out: Path, an: Anonimizador, avisos: list):
    """Anonimiza un archivo de texto o Markdown."""
    texto, enc = _leer_texto(ruta_in)
    nuevo, _ = an.anonimizar_texto(texto)
    ruta_out.write_text(nuevo, encoding="utf-8")


def anonimizar_csv(ruta_in: Path, ruta_out: Path, an: Anonimizador, avisos: list):
    """Anonimiza un CSV detectando el separador; las columnas con encabezado personal se ocultan enteras."""
    texto, enc = _leer_texto(ruta_in)
    try:
        dialecto = csv.Sniffer().sniff(texto[:5000], delimiters=",;\t|")
    except csv.Error:
        dialecto = csv.excel
    filas = list(csv.reader(io.StringIO(texto), dialecto))
    columnas = {}
    if filas:
        for i, v in enumerate(filas[0]):
            t = _tipo_por_cabecera(v, an.activas)
            if t:
                columnas[i] = t
    salida = io.StringIO()
    w = csv.writer(salida, dialecto)
    for n, fila in enumerate(filas):
        nueva = []
        for i, v in enumerate(fila):
            if n > 0 and i in columnas and v.strip():
                nueva.append(an.etiqueta(columnas[i], v.strip(), contexto=f"Columna «{filas[0][i]}», fila {n + 1}"))
            else:
                nueva.append(an.anonimizar_texto(v)[0])
        w.writerow(nueva)
    ruta_out.write_text(salida.getvalue(), encoding="utf-8-sig")


PROCESADORES = {
    ".pdf": anonimizar_pdf,
    ".pptx": anonimizar_pptx,
    ".odt": anonimizar_odf,
    ".ods": anonimizar_odf,
    ".odp": anonimizar_odf,
    ".eml": anonimizar_eml,
    ".msg": anonimizar_msg,
    ".docx": anonimizar_docx,
    ".xlsx": anonimizar_xlsx,
    ".xlsm": anonimizar_xlsx,
    ".txt": anonimizar_txt,
    ".md": anonimizar_txt,
    ".csv": anonimizar_csv,
}


def anonimizar_archivo(ruta: Path, carpeta_salida: Path, an: Anonimizador, sufijo="_anonimizado"):
    """Devuelve (ruta_salida, lista_de_avisos). Con un Restaurador en lugar de un Anonimizador
    hace la operación inversa (sustituye las etiquetas por los datos reales)."""
    ruta = Path(ruta)
    ext = ruta.suffix.lower()
    if ext not in PROCESADORES:
        raise ValueError(f"Formato no admitido: {ext}")
    carpeta_salida.mkdir(parents=True, exist_ok=True)
    base = ruta.stem
    for suf in ("_anonimizado", "_restaurado"):
        if base.endswith(suf):
            base = base[: -len(suf)]
    salida = carpeta_salida / f"{base}{sufijo}{'.eml' if ext == '.msg' else ext}"
    avisos = []
    an.archivo_actual = ruta.name
    try:
        PROCESADORES[ext](ruta, salida, an, avisos)
    except BaseException:
        # Un archivo a medio hacer puede tener datos sin ocultar (en Word, por ejemplo, se empieza copiando el
        # original para limpiarlo): si algo falla no se deja nada, ni en la carpeta de destino ni en la temporal.
        for resto in (salida, salida.with_suffix(salida.suffix + ".tmp")):
            try:
                resto.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    return salida, avisos


# ======================================================================= texto plano para pegar en la IA
def extraer_texto(ruta: Path) -> str:
    """Texto legible de un documento (se usa con los ya anonimizados para copiarlos al chat de la IA)."""
    ruta = Path(ruta)
    ext = ruta.suffix.lower()
    if ext == ".pdf":
        import fitz
        with fitz.open(ruta) as d:
            texto = "\n\n".join(p.get_text("text", sort=True).strip() for p in d).strip()
        texto = re.sub(r"[ \t]{2,}", " ", texto)
        return re.sub(r"[ \t]+([,.;:)])", r"\1", texto)
    if ext == ".docx":
        import docx
        d = docx.Document(ruta)
        partes = []
        cuerpo = d.element.body
        for hijo in cuerpo.iterchildren():
            if hijo.tag == f"{{{W_NS}}}p":
                partes.append("".join(t.text or "" for t in hijo.iter(f"{{{W_NS}}}t")))
            elif hijo.tag == f"{{{W_NS}}}tbl":
                for fila in hijo.iter(f"{{{W_NS}}}tr"):
                    celdas = ["".join(t.text or "" for t in c.iter(f"{{{W_NS}}}t")) for c in fila.iter(f"{{{W_NS}}}tc")]
                    partes.append(" | ".join(celdas))
        return "\n".join(partes).strip()
    if ext in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(ruta, data_only=False, read_only=True)
        partes = []
        for ws in wb.worksheets:
            partes.append(f"## Hoja: {ws.title}")
            for fila in ws.iter_rows(values_only=True):
                if any(v is not None for v in fila):
                    partes.append(" | ".join("" if v is None else str(v) for v in fila))
        wb.close()
        return "\n".join(partes).strip()
    if ext == ".pptx":
        from lxml import etree
        partes = []
        with zipfile.ZipFile(ruta) as z:
            nombres = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                             key=lambda n: int(re.findall(r"\d+", n)[-1]))
            for i, n in enumerate(nombres, 1):
                raiz = etree.fromstring(z.read(n))
                partes.append(f"## Diapositiva {i}")
                for p in raiz.iter(f"{{{A_NS}}}p"):
                    t = "".join(x.text or "" for x in p.iter(f"{{{A_NS}}}t"))
                    if t.strip():
                        partes.append(t)
        return "\n".join(partes).strip()
    if ext in (".odt", ".ods", ".odp"):
        from lxml import etree
        with zipfile.ZipFile(ruta) as z:
            raiz = etree.fromstring(z.read("content.xml"))
        return "\n".join("".join(p.itertext()) for p in raiz.iter(f"{{{TEXT_NS}}}p", f"{{{TEXT_NS}}}h")).strip()
    if ext == ".eml":
        from email import policy
        from email.parser import BytesParser
        msg = BytesParser(policy=policy.default).parsebytes(ruta.read_bytes())
        cab = "\n".join(f"{k}: {msg[k]}" for k in ("From", "To", "Cc", "Subject", "Date") if msg[k])
        cuerpo = msg.get_body(preferencelist=("plain", "html"))
        texto = cuerpo.get_content() if cuerpo else ""
        if cuerpo is not None and cuerpo.get_content_type() == "text/html":
            texto = re.sub(r"<[^>]+>", " ", texto)
        adjuntos = [p.get_filename() for p in msg.iter_attachments() if p.get_filename()]
        return (cab + "\n\n" + texto.strip() + ("\n\nAdjuntos: " + ", ".join(adjuntos) if adjuntos else "")).strip()
    if ext == ".msg":
        m = msg_a_eml(ruta)
        cab = "\n".join(f"{k}: {m[k]}" for k in ("From", "To", "Cc", "Subject", "Date") if m[k])
        cuerpo = m.get_body(preferencelist=("plain", "html"))
        return (cab + "\n\n" + (cuerpo.get_content() if cuerpo else "")).strip()
    return _leer_texto(ruta)[0].strip()
