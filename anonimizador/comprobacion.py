# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Comprobación final: una segunda pasada sobre los archivos ya guardados que avisa si queda algo
con pinta de dato personal (en el texto, en comentarios, propiedades, enlaces, textos alternativos...)."""
import re
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

from lxml import etree

from .detectores import CATEGORIAS, NO_REVERSIBLES, RE_ETIQUETA, detectar


@dataclass
class Sospecha:
    """Un posible dato personal que sigue a la vista en un archivo ya anonimizado."""
    archivo: str
    tipo: str        # clave de CATEGORIAS
    texto: str
    donde: str       # «texto», «comentarios», «propiedades del archivo»...
    contexto: str

    @property
    def tipo_legible(self):
        """Nombre del tipo de dato para mostrarlo al usuario."""
        return CATEGORIAS.get(self.tipo, ("", self.tipo))[1]


# partes de Office/ODF que no contienen texto del usuario
_PARTES_FUERA = re.compile(r"(\[Content_Types\]|styles|theme\d*|fontTable|numbering|webSettings|settings|"
                           r"presProps|viewProps|tableStyles|slideMasters?/|slideLayouts?/|notesMasters?/|handoutMasters?/|"
                           r"manifest|calcChain|printerSettings|customXml/item\w*Props)", re.I)
# etiquetas «en línea»: su texto se une al de alrededor (un nombre puede estar partido en varios fragmentos)
_EN_LINEA = {"t", "r", "span", "s", "a", "hyperlink", "ins", "del", "delText", "instrText", "fldSimple", "smartTag",
             "rPr", "bookmarkStart", "bookmarkEnd", "proofErr", "soft-page-break", "tab", "line-break", "fld",
             "sequence", "bookmark", "bookmark-start", "bookmark-end", "note-citation", "date", "time", "page-number",
             "author-name", "lastRenderedPageBreak", "noProof", "lang", "b", "i", "u", "sz", "szCs", "rFonts", "color",
             "highlight", "vertAlign", "endParaRPr"}
_ATRIBUTOS = {"descr", "title", "author", "initials", "Target", "name"}
_TAG_NOMBRE = {"cmAuthor", "author", "person"}


def _donde(nombre: str) -> str:
    """Nombre legible de la parte de un Office/ODF («encabezado», «comentarios», «propiedades del archivo»...)."""
    n = nombre.lower()
    reglas = [("header", "encabezado"), ("footer", "pie de página"), ("comment", "comentarios"),
              ("footnote", "notas al pie"), ("endnote", "notas finales"), ("docprops", "propiedades del archivo"),
              ("meta.xml", "propiedades del archivo"), (".rels", "enlaces"), ("notesslide", "notas del orador"),
              ("sharedstrings", "celdas"), ("worksheets/sheet", "hoja"), ("slides/slide", "diapositiva"),
              ("people", "autores"), ("authors", "autores"), ("externallink", "vínculos externos"),
              ("pivot", "tablas dinámicas"), ("chart", "gráficos"), ("drawing", "dibujos"), ("diagrams", "diagramas")]
    for clave, texto in reglas:
        if clave in n:
            return texto
    return "texto"


_ATR_DONDE = {"descr": "textos alternativos", "title": "textos alternativos", "author": "autores de comentarios o cambios",
              "initials": "autores de comentarios o cambios", "name": "autores de comentarios o cambios",
              "Target": "enlaces"}


def _texto_xml(datos: bytes, donde: str) -> dict:
    """{dónde: texto} de una parte XML. Lo borrado con control de cambios, el texto oculto y los atributos
    (autores, textos alternativos, enlaces) se separan para poder decir dónde está cada cosa."""
    raiz = etree.fromstring(datos)
    cubos = {}

    def poner(cubo, texto):
        cubos.setdefault(cubo, []).append(texto)

    def recorrer(e, cubo):
        if not isinstance(e.tag, str):
            return
        local = etree.QName(e).localname
        if local in ("delText", "del", "moveFrom", "tracked-changes", "deletion"):
            cubo = "texto borrado con control de cambios"
        elif local == "r" and any(etree.QName(x).localname == "vanish" for x in e.iter() if isinstance(x.tag, str)):
            cubo = "texto oculto"
        elif local in ("hidden-text", "hidden-paragraph"):
            cubo = "texto oculto"
        elif local == "annotation":
            cubo = "comentarios"
        bloque = local not in _EN_LINEA
        if bloque:
            poner(cubo, "\n")
        for atr, valor in e.attrib.items():
            nombre = etree.QName(atr).localname
            if nombre in _ATRIBUTOS and valor and (nombre != "name" or local in _TAG_NOMBRE):
                poner(_ATR_DONDE[nombre], "\n" + unquote(valor) + "\n")
        if e.text:
            poner(cubo, e.text)
        for hijo in e:
            recorrer(hijo, cubo)
            if hijo.tail:
                poner(cubo, hijo.tail)
        if bloque:
            poner(cubo, "\n")
    recorrer(raiz, donde)
    return {k: "".join(v) for k, v in cubos.items()}


def _bloques_zip(ruta: Path):
    """(dónde, texto) de cada parte XML de un documento Office u OpenDocument."""
    with zipfile.ZipFile(ruta) as z:
        for nombre in z.namelist():
            if not nombre.endswith((".xml", ".rels")) or _PARTES_FUERA.search(nombre):
                continue
            try:
                partes = _texto_xml(z.read(nombre), _donde(nombre))
            except Exception:
                continue
            yield from partes.items()


def _bloques_pdf(ruta: Path):
    """(dónde, texto) de cada página de un PDF y de sus anotaciones, enlaces y metadatos."""
    import fitz
    with fitz.open(ruta) as doc:
        for pagina in doc:
            yield f"página {pagina.number + 1}", pagina.get_text("text")
            extra = []
            for annot in pagina.annots() or []:
                info = annot.info
                extra += [info.get("content", ""), info.get("title", ""), info.get("subject", "")]
            for w in pagina.widgets() or []:
                extra += [str(w.field_value or ""), w.field_name or ""]
            if extra:
                yield f"anotaciones de la página {pagina.number + 1}", "\n".join(x for x in extra if x)
            enlaces = [unquote(e.get("uri", "")) for e in pagina.get_links() if e.get("uri")]
            if enlaces:
                yield f"enlaces de la página {pagina.number + 1}", "\n".join(enlaces)
        meta = "\n".join(v for v in (doc.metadata or {}).values() if v)
        try:
            meta += "\n" + (doc.get_xml_metadata() or "")
        except Exception:
            pass
        if meta.strip():
            yield "propiedades del archivo", re.sub(r"<[^>]+>", "\n", meta)
        for i in range(doc.embfile_count()):
            yield "archivos adjuntos", doc.embfile_info(i).get("filename", "")


def _bloques_eml(ruta: Path):
    """(dónde, texto) de las cabeceras, el cuerpo y los adjuntos de un correo."""
    from email import policy
    from email.parser import BytesParser
    msg = BytesParser(policy=policy.default).parsebytes(ruta.read_bytes())
    yield "cabeceras del correo", "\n".join(f"{k}: {v}" for k, v in msg.items()
                                            if not k.lower().startswith(("content-", "mime-version")))
    for parte in msg.walk():
        if parte.is_multipart():
            continue
        nombre = parte.get_filename()
        tipo = parte.get_content_type()
        if nombre:
            yield "adjuntos", nombre
            ext = Path(nombre).suffix.lower()
            if ext in _LECTORES:
                with tempfile.TemporaryDirectory() as tmp:
                    ruta_adj = Path(tmp) / ("adjunto" + ext)
                    ruta_adj.write_bytes(parte.get_payload(decode=True) or b"")
                    for donde, texto in bloques(ruta_adj):
                        yield f"adjunto {nombre} ({donde})", texto
        elif tipo in ("text/plain", "text/html"):
            try:
                texto = parte.get_content()
            except Exception:
                continue
            if tipo == "text/html":
                texto = re.sub(r"<[^>]+>", " ", texto)
                yield "cuerpo del correo", re.sub(r"&nbsp;", " ", texto)
            else:
                yield "cuerpo del correo", texto


def _bloques_texto(ruta: Path):
    """(dónde, texto) de un archivo de texto, CSV o Markdown."""
    from .procesadores import _leer_texto
    yield "texto", _leer_texto(ruta)[0]


_LECTORES = {".pdf": _bloques_pdf, ".docx": _bloques_zip, ".xlsx": _bloques_zip, ".xlsm": _bloques_zip,
             ".pptx": _bloques_zip, ".odt": _bloques_zip, ".ods": _bloques_zip, ".odp": _bloques_zip,
             ".eml": _bloques_eml, ".txt": _bloques_texto, ".csv": _bloques_texto, ".md": _bloques_texto}


def bloques(ruta: Path):
    """(dónde, texto) de todos los sitios de un archivo donde puede quedar un dato."""
    ruta = Path(ruta)
    lector = _LECTORES.get(ruta.suffix.lower())
    if lector:
        yield from lector(ruta)


def _sin_etiquetas(texto: str, re_seudonimos=None) -> str:
    """Tapa las etiquetas, los seudónimos y los tachados para no confundirlos con datos reales."""
    texto = RE_ETIQUETA.sub(lambda m: "·" * len(m.group(0)), texto)
    if re_seudonimos is not None:  # los seudónimos inventados tampoco son datos reales
        texto = re_seudonimos.sub(lambda m: "·" * len(m.group(0)), texto)
    texto = texto.replace("oculto@example.invalid", "·" * 22)  # dirección de relleno de las cabeceras de correo
    return texto.replace("█", "·")


def _contexto(texto, ini, fin):
    """Fragmento de unas 50 letras a cada lado del dato, con el dato entre «»."""
    a, b = max(0, ini - 50), min(len(texto), fin + 50)
    frag = texto[a:ini] + "«" + texto[ini:fin] + "»" + texto[fin:b]
    frag = re.sub(r"\s+", " ", frag).strip()
    return ("…" if a else "") + frag + ("…" if b < len(texto) else "")


def comprobar(rutas, an) -> list:
    """Busca en los archivos ya anonimizados datos que sigan a la vista.
    Ignora lo que el usuario desmarcó en la revisión y su lista «No ocultar nunca»."""
    # valores originales que se han sustituido: si aparecen tal cual en la salida, algo se ha escapado
    originales = {}
    for etq, orig in an.originales.items():
        tipo = an.tipo_de.get(etq)
        if tipo in NO_REVERSIBLES or len(orig.strip()) < 4 or an.excluido(tipo, orig):
            continue
        originales[re.sub(r"\s+", " ", orig.strip()).lower()] = (tipo, orig)
    resultado, vistos = [], set()
    seud = [v for v in getattr(an, "seudonimo_de", {}).values() if not RE_ETIQUETA.fullmatch(v)]
    re_seud = None
    if seud:
        re_seud = re.compile("|".join(r"(?<!\w)" + r"\s+".join(re.escape(p) for p in v.split()) + r"(?!\w)"
                                      for v in sorted(seud, key=len, reverse=True)), re.IGNORECASE)
    for ruta in rutas:
        ruta = Path(ruta)
        try:
            lista = list(bloques(ruta))
        except Exception:
            continue
        for donde, texto in lista:
            if not texto or not texto.strip():
                continue
            limpio = _sin_etiquetas(texto, re_seud)
            hs = detectar(limpio, an.activas, an.personalizadas, an.excluidas, getattr(an, "ia", None), ocr=True,
                          forzados=getattr(an, "forzados", None))
            for h in hs:
                if "\n" in h.texto.strip():  # un nombre no sigue en la línea siguiente
                    h.fin = h.inicio + len(h.texto.strip().split("\n")[0]) + (len(h.texto) - len(h.texto.lstrip()))
                    h.texto = h.texto.strip().split("\n")[0]
                if len(h.texto.strip()) < 3 or an.excluido(h.tipo, h.texto):
                    continue
                clave = (ruta.name, an._clave(h.tipo, h.texto))
                if clave not in vistos:
                    vistos.add(clave)
                    resultado.append(Sospecha(ruta.name, h.tipo, h.texto.strip(), donde,
                                              _contexto(limpio, h.inicio, h.fin)))
            plano = re.sub(r"\s+", " ", limpio).lower()
            for valor, (tipo, orig) in originales.items():
                pos = plano.find(valor)
                if pos < 0:
                    continue
                antes = plano[pos - 1] if pos else " "
                despues = plano[pos + len(valor)] if pos + len(valor) < len(plano) else " "
                if antes.isalnum() or despues.isalnum():
                    continue
                clave = (ruta.name, an._clave(tipo, orig))
                if clave not in vistos:
                    vistos.add(clave)
                    plano_ctx = re.sub(r"\s+", " ", limpio)
                    resultado.append(Sospecha(ruta.name, tipo, orig, donde, _contexto(plano_ctx, pos, pos + len(valor))))
    return resultado


def resumen(sospechas) -> str:
    """Frase para el informe con el resultado de la comprobación final."""
    if not sospechas:
        return "Comprobación final: no queda nada con pinta de dato personal."
    return f"Comprobación final: {len(sospechas)} posible(s) dato(s) personal(es) siguen a la vista."
