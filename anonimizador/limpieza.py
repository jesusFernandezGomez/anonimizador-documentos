# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Limpieza de datos ocultos: control de cambios, comentarios, texto oculto, hojas y filas ocultas,
tablas dinámicas, anotaciones, formularios, adjuntos, variables de documento y enlaces."""
import re
import zipfile
from pathlib import Path
from urllib.parse import quote, unquote

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"


def _w(tag):
    """Nombre completo de una etiqueta de WordprocessingML (con su espacio de nombres)."""
    return f"{{{W}}}{tag}"


def _quitar(e):
    """Elimina un elemento XML conservando el texto que tenía detrás (tail)."""
    padre = e.getparent()
    if padre is None:
        return
    # conservar el texto que venga detrás (tail) para no romper el XML mixto
    if e.tail:
        anterior = e.getprevious()
        if anterior is not None:
            anterior.tail = (anterior.tail or "") + e.tail
        else:
            padre.text = (padre.text or "") + e.tail
    padre.remove(e)


def _desenvolver(e):
    """Sustituye el elemento por sus hijos (p. ej. aceptar una inserción del control de cambios)."""
    padre = e.getparent()
    if padre is None:
        return
    pos = padre.index(e)
    for hijo in list(e):
        padre.insert(pos, hijo)
        pos += 1
    _quitar(e)


def _serializar(raiz):
    """XML a bytes, con la declaración que esperan Office y LibreOffice."""
    return etree.tostring(raiz, xml_declaration=True, encoding="UTF-8", standalone=True)


def _sumar(cuenta, clave, n=1):
    """Suma n al contador de un tipo de limpieza (para el resumen del informe)."""
    if n:
        cuenta[clave] = cuenta.get(clave, 0) + n


def _resumen(nombre, cuenta, an):
    """Añade al informe una línea con todo lo eliminado en ese archivo."""
    if cuenta:
        partes = ", ".join(f"{v} {k}" for k, v in cuenta.items())
        an.avisos_info.append(f"{nombre}: datos ocultos eliminados ({partes}).")


def _reescribir(ruta: Path, cambios: dict, quitar=()):
    """Reescribe un zip sustituyendo las partes de cambios y omitiendo las de quitar."""
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    with zipfile.ZipFile(ruta) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            if info.filename in quitar:
                continue
            datos = cambios.get(info.filename, zin.read(info))
            tipo = zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
            zout.writestr(info, datos, compress_type=tipo)
    tmp.replace(ruta)


def _anonimizar_url(url, an):
    """mailto:juan@x.com -> mailto:[EMAIL_1]; también datos dentro de cualquier enlace."""
    plano = unquote(url)
    nuevo, hs = an.anonimizar_texto(plano)
    if not hs:
        return url, False
    if plano.lower().startswith("mailto:"):
        return "mailto:" + nuevo[7:], True
    return quote(nuevo, safe=":/?&=#%@+,;~"), True


def limpiar_atributos(raiz, an, cuenta):
    """Textos alternativos y títulos de imágenes y formas (descr/title), que no se ven pero se leen."""
    tocado = False
    for e in raiz.iter():
        if not isinstance(e.tag, str):
            continue
        for atr in ("descr", "title"):
            valor = e.get(atr)
            if valor:
                nuevo, hs = an.anonimizar_texto(valor)
                if hs:
                    e.set(atr, nuevo)
                    tocado = True
                    _sumar(cuenta, "textos alternativos con datos")
    return tocado


def limpiar_rels(ruta: Path, an, cuenta: dict):
    """Enlaces externos (hipervínculos, mailto) guardados en los .rels de Office."""
    cambios = {}
    with zipfile.ZipFile(ruta) as z:
        for nombre in z.namelist():
            if not nombre.endswith(".rels"):
                continue
            raiz = etree.fromstring(z.read(nombre))
            tocado = False
            for r in raiz.iter(f"{{{REL}}}Relationship"):
                if r.get("TargetMode") == "External":
                    nuevo, cambio = _anonimizar_url(r.get("Target", ""), an)
                    if cambio:
                        r.set("Target", nuevo)
                        tocado = True
                        _sumar(cuenta, "enlaces con datos")
            if tocado:
                cambios[nombre] = _serializar(raiz)
    if cambios:
        _reescribir(ruta, cambios)


# ======================================================================= Word
_CAMBIOS_FUERA = ("del", "moveFrom", "moveFromRangeStart", "moveFromRangeEnd", "moveToRangeStart", "moveToRangeEnd",
                  "customXmlDelRangeStart", "customXmlDelRangeEnd", "customXmlInsRangeStart", "customXmlInsRangeEnd",
                  "customXmlMoveFromRangeStart", "customXmlMoveFromRangeEnd", "customXmlMoveToRangeStart",
                  "customXmlMoveToRangeEnd")
_PROPIEDADES_CAMBIO = ("rPrChange", "pPrChange", "sectPrChange", "tblPrChange", "tblPrExChange", "trPrChange",
                       "tcPrChange", "tblGridChange", "numberingChange")


def limpiar_docx(ruta: Path, an):
    """Elimina de un Word los datos ocultos: acepta el control de cambios y quita comentarios, texto oculto
    y variables de documento; anonimiza enlaces y textos alternativos. Modifica el zip en su sitio.
    """
    cuenta = {}
    cambios, quitar = {}, set()
    with zipfile.ZipFile(ruta) as z:
        nombres = z.namelist()
        for nombre in nombres:
            if not re.match(r"word/(document|header\d*|footer\d*|footnotes|endnotes|comments\w*|glossary/document)\.xml$", nombre):
                continue
            raiz = etree.fromstring(z.read(nombre))
            # control de cambios: se aceptan (se borra lo eliminado y se deja lo insertado)
            for tag in _CAMBIOS_FUERA:
                for e in list(raiz.iter(_w(tag))):
                    if tag in ("del", "moveFrom"):
                        _sumar(cuenta, "cambios sin aceptar")
                    _quitar(e)
            for tag in ("ins", "moveTo"):
                for e in list(raiz.iter(_w(tag))):
                    _desenvolver(e)
                    _sumar(cuenta, "cambios sin aceptar")
            for tag in _PROPIEDADES_CAMBIO:
                for e in list(raiz.iter(_w(tag))):
                    _quitar(e)
            # comentarios
            if nombre.startswith("word/comments"):
                n = len(list(raiz))
                for hijo in list(raiz):
                    raiz.remove(hijo)
                if nombre == "word/comments.xml":
                    _sumar(cuenta, "comentarios", n)
            else:
                for tag in ("commentRangeStart", "commentRangeEnd"):
                    for e in list(raiz.iter(_w(tag))):
                        _quitar(e)
                for ref in list(raiz.iter(_w("commentReference"))):
                    run = ref.getparent()
                    _quitar(run if run is not None and run.tag == _w("r") else ref)
            # texto oculto (formato «Oculto»)
            for vanish in list(raiz.iter(_w("vanish"))):
                rpr = vanish.getparent()
                run = rpr.getparent() if rpr is not None else None
                if vanish.get(_w("val"), "true") in ("0", "false", "off"):
                    continue
                if run is not None and run.tag == _w("r"):
                    if "".join(run.itertext()).strip():
                        _sumar(cuenta, "textos ocultos")
                    _quitar(run)
            limpiar_atributos(raiz, an, cuenta)
            cambios[nombre] = _serializar(raiz)
        if "word/settings.xml" in nombres:
            raiz = etree.fromstring(z.read("word/settings.xml"))
            for tag in ("trackRevisions", "docVars", "rsids", "attachedTemplate"):
                for e in list(raiz.iter(_w(tag))):
                    if tag == "docVars":
                        _sumar(cuenta, "variables de documento", len(list(e)))
                    _quitar(e)
            cambios["word/settings.xml"] = _serializar(raiz)
        for nombre in ("word/people.xml",):
            if nombre in nombres:
                raiz = etree.fromstring(z.read(nombre))
                for hijo in list(raiz):
                    raiz.remove(hijo)
                cambios[nombre] = _serializar(raiz)
        _propiedades_office(z, nombres, cambios, cuenta)
    _reescribir(ruta, cambios, quitar)
    limpiar_rels(ruta, an, cuenta)
    _resumen(ruta.name, cuenta, an)


def _propiedades_office(z, nombres, cambios, cuenta):
    """Vacía las propiedades personalizadas y la empresa, el responsable y la plantilla de un Office."""
    if "docProps/custom.xml" in nombres:
        raiz = etree.fromstring(z.read("docProps/custom.xml"))
        _sumar(cuenta, "propiedades personalizadas", len(list(raiz)))
        for hijo in list(raiz):
            raiz.remove(hijo)
        cambios["docProps/custom.xml"] = _serializar(raiz)
    if "docProps/app.xml" in nombres:
        raiz = etree.fromstring(z.read("docProps/app.xml"))
        for e in raiz:
            if etree.QName(e).localname in ("Company", "Manager", "HyperlinkBase", "Template"):
                e.text = ""
        cambios["docProps/app.xml"] = _serializar(raiz)


# ======================================================================= PowerPoint
def limpiar_pptx(ruta: Path, an):
    """Quita de un PowerPoint los comentarios y sus autores, anonimiza enlaces y textos alternativos y
    avisa de las diapositivas ocultas (que se anonimizan igual que las visibles)."""
    cuenta, cambios = {}, {}
    with zipfile.ZipFile(ruta) as z:
        nombres = z.namelist()
        for nombre in nombres:
            if re.match(r"ppt/(comments/[^/]+|commentAuthors|authors)\.xml$", nombre):
                raiz = etree.fromstring(z.read(nombre))
                n = len(list(raiz))
                for hijo in list(raiz):
                    raiz.remove(hijo)
                if "comments/" in nombre:
                    _sumar(cuenta, "comentarios", n)
                cambios[nombre] = _serializar(raiz)
            elif re.match(r"ppt/slides/slide\d+\.xml$", nombre):
                raiz = etree.fromstring(z.read(nombre))
                if raiz.get("show") in ("0", "false"):
                    _sumar(cuenta, "diapositivas ocultas (se han anonimizado)")
                if limpiar_atributos(raiz, an, cuenta):
                    cambios[nombre] = _serializar(raiz)
        _propiedades_office(z, nombres, cambios, cuenta)
    _reescribir(ruta, cambios)
    limpiar_rels(ruta, an, cuenta)
    _resumen(ruta.name, cuenta, an)


# ======================================================================= OpenDocument
def limpiar_odf(ruta: Path, an):
    """Quita de un documento de LibreOffice el control de cambios, los comentarios, el texto y las secciones
    ocultas, y anonimiza los textos alternativos."""
    cuenta, cambios = {}, {}
    with zipfile.ZipFile(ruta) as z:
        for nombre in ("content.xml", "styles.xml"):
            if nombre not in z.namelist():
                continue
            raiz = etree.fromstring(z.read(nombre))
            for e in list(raiz.iter(f"{{{TEXT}}}tracked-changes")):
                _sumar(cuenta, "cambios registrados", len(list(e)))
                _quitar(e)
            for tag in ("change", "change-start", "change-end"):
                for e in list(raiz.iter(f"{{{TEXT}}}{tag}")):
                    _quitar(e)
            for tag in ("annotation", "annotation-end"):
                for e in list(raiz.iter(f"{{{OFFICE}}}{tag}")):
                    if tag == "annotation":
                        _sumar(cuenta, "comentarios")
                    _quitar(e)
            for tag in ("hidden-text", "hidden-paragraph"):
                for e in list(raiz.iter(f"{{{TEXT}}}{tag}")):
                    _sumar(cuenta, "textos ocultos")
                    _quitar(e)
            svg = "urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"
            for e in raiz.iter(f"{{{svg}}}title", f"{{{svg}}}desc"):
                if e.text:
                    nuevo, hs = an.anonimizar_texto(e.text)
                    if hs:
                        e.text = nuevo
                        _sumar(cuenta, "textos alternativos con datos")
            for e in list(raiz.iter(f"{{{TEXT}}}section")):
                if e.get(f"{{{TEXT}}}display") == "none":
                    _sumar(cuenta, "secciones ocultas")
                    _quitar(e)
            cambios[nombre] = etree.tostring(raiz, xml_declaration=True, encoding="UTF-8")
    _reescribir(ruta, cambios)
    _resumen(ruta.name, cuenta, an)


# ======================================================================= Excel (con openpyxl, antes de guardar)
def limpiar_libro(wb, an, nombre):
    """Limpia un Excel abierto con openpyxl: borra hojas ocultas, tablas dinámicas y vínculos a otros
    libros, anonimiza las celdas de filas y columnas ocultas, encabezados y pies, enlaces y nombres de hoja.
    """
    cuenta = {}
    for ws in list(wb.worksheets):
        if ws.sheet_state != "visible" and len(wb.worksheets) > 1:
            wb.remove(ws)
            _sumar(cuenta, "hojas ocultas")
    for ws in wb.worksheets:
        nuevo, hs = an.anonimizar_texto(ws.title)
        if hs:  # en el nombre de una hoja no se admiten corchetes
            try:
                ws.title = re.sub(r"[\\/*?:\[\]]", lambda m: {"[": "(", "]": ")"}.get(m.group(0), "-"), nuevo)[:31]
                _sumar(cuenta, "nombres de hoja con datos")
            except Exception:
                pass
        filas = {r for r, d in ws.row_dimensions.items() if d.hidden}
        columnas = set()
        for clave, d in ws.column_dimensions.items():
            if d.hidden:
                ini, fin = (d.min or 0), (d.max or 0)
                if not ini:
                    from openpyxl.utils import column_index_from_string
                    ini = fin = column_index_from_string(clave)
                columnas.update(range(ini, fin + 1))
        if filas or columnas:
            for fila in ws.iter_rows():
                for c in fila:
                    if c.value is not None and (c.row in filas or c.column in columnas):
                        c.value = None
                        _sumar(cuenta, "celdas en filas o columnas ocultas")
        if getattr(ws, "_pivots", None):
            _sumar(cuenta, "tablas dinámicas (con copia de los datos)", len(ws._pivots))
            ws._pivots = []
        for hf in (ws.oddHeader, ws.oddFooter, ws.evenHeader, ws.evenFooter, ws.firstHeader, ws.firstFooter):
            for parte in (hf.left, hf.center, hf.right):
                if parte.text:
                    nuevo, hs = an.anonimizar_texto(parte.text)
                    if hs:
                        parte.text = nuevo
                        _sumar(cuenta, "encabezados o pies con datos")
        for c in (cel for fila in ws.iter_rows() for cel in fila if cel.hyperlink is not None):
            destino = c.hyperlink.target
            if destino:
                nuevo, cambio = _anonimizar_url(destino, an)
                if cambio:
                    c.hyperlink.target = nuevo
                    _sumar(cuenta, "enlaces con datos")
    if getattr(wb, "_external_links", None):
        _sumar(cuenta, "vínculos a otros libros", len(wb._external_links))
        wb._external_links = []
    for campo in ("title", "subject", "description", "keywords", "category"):
        try:
            setattr(wb.properties, campo, None)
        except Exception:
            pass
    try:
        wb.custom_doc_props.props.clear()
    except Exception:
        pass
    _resumen(nombre, cuenta, an)


# ======================================================================= PDF (con PyMuPDF, antes de guardar)
def limpiar_pdf(doc, an, nombre):
    """Elimina de un PDF anotaciones, campos de formulario, adjuntos, JavaScript, miniaturas y metadatos,
    y anonimiza las direcciones de los enlaces.
    """
    import fitz
    cuenta = {}
    for pagina in doc:
        for annot in list(pagina.annots() or []):
            if annot.type[0] in (fitz.PDF_ANNOT_LINK, fitz.PDF_ANNOT_REDACT):
                continue
            pagina.delete_annot(annot)
            _sumar(cuenta, "anotaciones o comentarios")
        for w in list(pagina.widgets() or []):
            pagina.delete_widget(w)
            _sumar(cuenta, "campos de formulario")
        for enlace in pagina.get_links():
            uri = enlace.get("uri")
            if uri:
                nuevo, cambio = _anonimizar_url(uri, an)
                if cambio:
                    enlace["uri"] = nuevo
                    pagina.update_link(enlace)
                    _sumar(cuenta, "enlaces con datos")
    if doc.embfile_count():
        _sumar(cuenta, "archivos adjuntos", doc.embfile_count())
    try:
        doc.scrub(attached_files=True, clean_pages=False, embedded_files=True, hidden_text=False, javascript=True,
                  metadata=True, redactions=False, remove_links=False, reset_fields=True, reset_responses=True,
                  thumbnails=True, xml_metadata=True)
    except Exception:
        pass
    _resumen(nombre, cuenta, an)
