# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Detección de datos personales en texto (enfocado a España). Todo se ejecuta en local."""
import re
import unicodedata
from dataclasses import dataclass

from .nombres import NOMBRES, APELLIDOS, TITULOS

NOMBRES_SET = set(NOMBRES)
APELLIDOS_SET = set(APELLIDOS)

# Categorías: clave -> (etiqueta en el texto anonimizado, descripción para la interfaz, activada por defecto)
CATEGORIAS = {
    "PERSONA":   ("PERSONA",   "Nombres de personas", True),
    "DNI":       ("DNI",       "DNI / NIE", True),
    "CIF":       ("CIF",       "CIF de empresas", False),
    "EMAIL":     ("EMAIL",     "Correos electrónicos", True),
    "TELEFONO":  ("TELEFONO",  "Teléfonos", True),
    "IBAN":      ("IBAN",      "Cuentas bancarias", True),
    "TARJETA":   ("TARJETA",   "Tarjetas de crédito", True),
    "NSS":       ("NSS",       "Nº Seguridad Social", True),
    "DIRECCION": ("DIRECCION", "Direcciones postales", True),
    "CP":        ("CP",        "Códigos postales", True),
    "MATRICULA": ("MATRICULA", "Matrículas de coche", True),
    "IP":        ("IP",        "Direcciones IP", True),
    "FECHA_NAC": ("FECHA_NAC", "Fechas de nacimiento", True),
    "PASAPORTE": ("PASAPORTE", "Pasaportes", True),
    "FECHA":     ("FECHA",     "Todas las fechas", False),
    "ID_EXT":    ("ID_EXT",    "Documentos extranjeros (SSN, NINO…)", True),
    "PERSONALIZADO": ("DATO",  "Palabras de mi lista", True),
    # --- sector sanitario
    "NHC":       ("NHC",       "Nº historia clínica / episodio", False),
    "CIP":       ("CIP",       "Tarjeta sanitaria (CIP/TSI)", False),
    "COLEGIADO": ("COLEGIADO", "Nº de colegiado", False),
    # --- sector legal
    "EXPEDIENTE": ("EXPEDIENTE", "Nº de procedimiento / expediente", False),
    "NIG":       ("NIG",       "NIG judicial", False),
    "CATASTRO":  ("CATASTRO",  "Referencia catastral", False),
    "PROTOCOLO": ("PROTOCOLO", "Nº de protocolo notarial", False),
    # --- recursos humanos
    "EMPLEADO":  ("EMPLEADO",  "Nº de empleado", False),
    "SALARIO":   ("SALARIO",   "Salarios e importes de nómina", False),
    "CCC":       ("CCC",       "Código cuenta de cotización", False),
    # --- imágenes (fotos, firmas, documentos escaneados)
    "IMAGEN":    ("IMAGEN",    "Fotos, firmas e imágenes", True),
}

# Grupos para la interfaz y perfiles por sector
SECTOR = {
    "NHC": "Sanitario", "CIP": "Sanitario", "COLEGIADO": "Sanitario / Legal",
    "EXPEDIENTE": "Legal", "NIG": "Legal", "CATASTRO": "Legal", "PROTOCOLO": "Legal",
    "EMPLEADO": "RR. HH.", "SALARIO": "RR. HH.", "CCC": "RR. HH.",
}
_GENERAL = {k for k, v in CATEGORIAS.items() if v[2]}
PERFILES = {
    "General": _GENERAL,
    "Sanitario": _GENERAL | {"NHC", "CIP", "COLEGIADO", "FECHA_NAC"},
    "Legal": _GENERAL | {"EXPEDIENTE", "NIG", "CATASTRO", "PROTOCOLO", "COLEGIADO", "CIF"},
    "RR. HH.": _GENERAL | {"EMPLEADO", "SALARIO", "CCC", "NSS", "FECHA_NAC"},
}
NO_REVERSIBLES = {"IMAGEN"}  # no se guardan en la clave


@dataclass
class Hallazgo:
    """Un dato personal encontrado en un texto: posiciones [inicio, fin), tipo (clave de CATEGORIAS) y texto."""
    inicio: int
    fin: int
    tipo: str
    texto: str


def _sin_tildes(s: str) -> str:
    """Quita tildes y diéresis (para comparar «Martínez» y «Martinez» como el mismo dato)."""
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


# ---------------------------------------------------------------- validadores
_LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"


def _valida_dni(s: str) -> bool:
    """Comprueba la letra de control de un DNI o NIE (evita marcar números cualquiera)."""
    s = re.sub(r"[\s.\-]", "", s).upper()
    if s[0] in "XYZ":
        s = str("XYZ".index(s[0])) + s[1:]
    try:
        return _LETRAS_DNI[int(s[:-1]) % 23] == s[-1]
    except (ValueError, IndexError):
        return False


def _valida_iban(s: str) -> bool:
    """Comprueba los dígitos de control de un IBAN (módulo 97)."""
    s = re.sub(r"[\s\-]", "", s).upper()
    if len(s) < 15:
        return False
    num = "".join(str(int(c, 36)) for c in s[4:] + s[:4])
    return int(num) % 97 == 1


def _valida_luhn(s: str) -> bool:
    """Comprueba un número de tarjeta con el algoritmo de Luhn."""
    d = [int(c) for c in re.sub(r"\D", "", s)]
    if not 13 <= len(d) <= 19:
        return False
    total = 0
    for i, n in enumerate(reversed(d)):
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _valida_nss(s: str) -> bool:
    """Comprueba los dígitos de control de un número de la Seguridad Social."""
    d = re.sub(r"\D", "", s)
    if len(d) != 12:
        return False
    return int(d[:10]) % 97 == int(d[10:])


# ---------------------------------------------------------------- expresiones
L = r"A-Za-zÁÉÍÓÚÜÑáéíóúüñÀÈÒÏàèòïÇç"
MAY = r"A-ZÁÉÍÓÚÜÑÀÈÒÇ"
MIN = r"a-záéíóúüñàèòïç"

_MESES = r"(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre|gener|febrer|març|maig|juny|juliol|setembre|desembre|xaneiro|febreiro|maio|xuño|xullo|setembro|outubro|novembro|decembro|urtarrila|otsaila|martxoa|apirila|maiatza|ekaina|uztaila|abuztua|iraila|urria|azaroa|abendua|january|february|march|april|may|june|july|august|september|october|november|december)"

PATRONES = [
    ("EMAIL", re.compile(r"\b[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+\b"), None),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?:[ \-]{0,2}[A-Z0-9]{4}){3,7}(?:[ \-]{0,2}[A-Z0-9]{1,4})?\b"), _valida_iban),
    ("TARJETA", re.compile(r"\b(?:\d{4}[ \-]{0,2}){3}\d{1,7}\b"), _valida_luhn),
    ("NSS", re.compile(r"\b\d{2}[ /\-]?\d{8}[ /\-]?\d{2}\b"), _valida_nss),
    ("DNI", re.compile(r"\b[XYZxyz][ \-]?\d{7}[ \-]?[A-Za-z]\b"), _valida_dni),
    ("DNI", re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}[ \-]?[A-Za-z]\b"), _valida_dni),
    ("CIF", re.compile(r"\b[ABCDEFGHJNPQRSUVW][ \-]?\d{7}[0-9A-J]\b"), None),
    ("TELEFONO", re.compile(r"(?<![\w+])(?:(?:\+|00)34[ .\-]?)?[6789](?:[ .\-]{0,2}\d){8}(?![\d])"), None),
    ("TELEFONO", re.compile(r"(?<![\w])\+\d{1,3}[ .\-]?\(?\d{1,4}\)?(?:[ .\-]?\d{2,4}){2,4}(?!\d)"), None),
    ("IP", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"), None),
    ("MATRICULA", re.compile(r"\b\d{4}[ \-]?[BCDFGHJKLMNPRSTVWXYZ]{3}\b"), None),
    ("DIRECCION", re.compile(
        r"(?:\b(?:Calle|Avda\.?|Avenida|Av\.|Plaza|Pza\.?|Pl\.|Paseo|P[º°]|Camino|Carretera|Ctra\.?|Ronda|"
        r"Traves[ií]a|Urbanizaci[oó]n|Urb\.|Glorieta|Callej[oó]n|Rambla|Carrer|Passeig|Pol[ií]gono|Pol\.|"
        r"Avinguda|Plaça|Travessera|Cam[ií]|R[uú]a|Praza|Estrada|Cami[ñn]o|Lugar)|\b[CR]/)"
        rf"\s*[{L}0-9ºª'\- ]{{2,60}}?"
        r",?\s*(?:(?:n[º°o.]*|número|num\.?)\s*)?(?:\d{1,4}[A-Za-z]?\b|s/n)"
        r"(?:,?\s*(?:\d{1,2}\s*[º°ª]\s*[A-Za-z]?\b|\d{1,2}(?:r|n|t|è|a|o)\b|"
        r"(?:piso|planta|puerta|portal|esc\.?|escalera|bajo|bloque|pis|porta|escala|andar)\s*\w{0,4}))*",
        re.IGNORECASE), None),
    # Direcciones con el tipo de vía detrás (euskera e inglés): «Nagusia kalea 12», «221B Baker Street»
    ("DIRECCION", re.compile(rf"\b(?:[{MAY}][{MIN}]+\s+){{1,4}}(?:kalea|etorbidea|hiribidea|plaza|pasealekua|bidea|enparantza)"
                             r"\s*,?\s*\d{1,4}(?:\s*[-,]\s*\d{1,2}\.?\s*[A-Za-z]?)?\b"), None),
    ("DIRECCION", re.compile(rf"\b\d{{1,5}}[A-Za-z]?,?\s+(?:[{MAY}][{MIN}]+\s+){{1,4}}"
                             r"(?:Street|St\.|Road|Rd\.|Avenue|Ave\.|Lane|Ln\.|Drive|Boulevard|Blvd\.|Way|Place|Square|Court|Crescent|Close|Terrace|Gardens)"), None),
    ("CP", re.compile(r"(?:\b(?:C\.?P\.?|c[oó]digo postal|codi postal|posta[- ]kodea)[:\s]*)(?:0[1-9]|[1-4]\d|5[0-2])\d{3}\b", re.IGNORECASE), None),
    ("CP", re.compile(r"\b(?:[A-PR-UWYZ][A-HK-Y]?\d[A-Z\d]?\s?\d[ABD-HJLNP-UW-Z]{2})\b"), None),  # código postal británico
    ("ID_EXT", re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"), None),           # SSN (EE. UU.)
    ("ID_EXT", re.compile(r"\b(?!BG|GB|NK|KN|TN|NT|ZZ)[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z] ?\d{2} ?\d{2} ?\d{2} ?[A-D]\b"), None),  # NINO (R. Unido)
    ("TELEFONO", re.compile(r"(?<![\w])\(\d{3}\)\s?\d{3}[\s.\-]\d{4}(?!\d)"), None),  # (555) 123-4567
    ("CP", re.compile(rf"(?<![\w\-/.])(?:0[1-9]|[1-4]\d|5[0-2])\d{{3}}(?=[ ,\-]+[{MAY}][{MIN}]+)"), None),  # no «AAD-38391»
    ("FECHA", re.compile(
        r"\b(?:\d{1,2}[/\-.]\d{1,2}[/\-.](?:\d{4}|\d{2})|\d{1,2}(?:st|nd|rd|th)?\s+(?:de\s+|d['’]\s*|of\s+)?" + _MESES +
        r"(?:,?\s+(?:de\s+)?\d{4})?|" + _MESES + r"\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})\b", re.IGNORECASE), None),
]

_FECHA = (r"(?:\d{1,2}[/\-.]\d{1,2}[/\-.](?:\d{4}|\d{2})|\d{1,2}(?:st|nd|rd|th)?\s+(?:de\s+|d['’]\s*|of\s+)?" + _MESES +
          r"(?:,?\s+(?:de\s+)?\d{4})?|" + _MESES + r"\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}|\d{4}[/\-.]\d{1,2}[/\-.]\d{1,2})")
PATRONES_CONTEXTO = [
    # (tipo, patrón con un grupo 1 que es el dato)
    ("FECHA_NAC", re.compile(r"(?:nacimiento|nacid[oa]s?|f\.?\s*nac\.?|natalicio|naixement|nascut|nascuda|nacemento|nad[oa]|"
                             r"jaiotze\w*|jaio|date\s+of\s+birth|d\.?o\.?b\.?|born|birth\s*date)\b[^\n\d]{0,25}?(" + _FECHA + r")", re.IGNORECASE)),
    # El número de pasaporte lleva al menos una cifra: sin eso, «passport number» marcaba la palabra «number».
    ("PASAPORTE", re.compile(r"(?:pasaporte|passaport|pasaportea|passport)\b[^\n\w]{0,5}"
                             r"(?:(?:number|n[uú]mero|num\.?|zenbakia|no\.|n[º°o.]*)\s*[:#]?\s*)?(?:es\s*)?"
                             r"((?=[A-Z]*\d)(?:[A-Z]{2,3}\d{6}[A-Z]?|[A-Z0-9]{6,9}))\b", re.IGNORECASE)),
    # --- sanitario
    ("NHC", re.compile(r"(?:\bN\.?\s?H\.?\s?C\.?|\bn[º°o.]*\s*(?:de\s+)?historia(?:\s+cl[ií]nica)?|\bhistoria\s+cl[ií]nica(?:\s+n[º°o.]*)?|"
                       r"\bH\.\s?C\.|\bepisodio|\bn[º°o.]*\s*(?:de\s+)?ingreso|\bingreso)\s*(?:n[º°o.]*|número)?\s*[:#]?\s*([A-Z]{0,3}-?\d{4,12})\b", re.IGNORECASE)),
    ("CIP", re.compile(r"(?:\bCIP(?:\s*-?\s*SNS|\s+auton[oó]mico)?|\bTSI|\btarjeta\s+sanitaria(?:\s+individual)?|\bc[oó]digo\s+de\s+identificaci[oó]n\s+personal)"
                       r"\s*(?:n[º°o.]*|número)?\s*[:#]?\s*([A-Z]{2,6}\s?\d{6,14}[A-Z0-9]{0,4}|\d{8,16})\b", re.IGNORECASE)),
    ("COLEGIADO", re.compile(r"(?:\bn[º°o.]*\s*(?:de\s+)?colegiad[oa]|\bcolegiad[oa]\s*(?:n[º°o.]*|número)?|\bn[º°]\s*col\.?)\s*[:#]?\s*(\d{3,10})\b", re.IGNORECASE)),
    # --- legal
    ("EXPEDIENTE", re.compile(r"(?:\bprocedimiento(?:\s+[^\W\d_]+){0,2}|\bautos|\brecurso(?:\s+[^\W\d_]+){0,2}|\bexpediente|\bexp\.|\bdiligencias(?:\s+previas)?|\bjuicio(?:\s+[^\W\d_]+){0,2}|"
                              r"\bsumario|\brollo|\bejecutoria|\bP\.\s?O\.|\bJ\.\s?V\.|\bD\.\s?P\.)\s*(?:n[º°o.]*|n[úu]m\.?|número)?\s*[:#]?\s*(\d{1,7}\s?/\s?\d{2,4})\b", re.IGNORECASE)),
    ("NIG", re.compile(r"\bN\.?\s?I\.?\s?G\.?\s*[:#]?\s*(\d{5}\s?\d{2}\s?\d\s?\d{4}\s?\d{7})\b")),
    ("CATASTRO", re.compile(r"\b(\d{7}[A-Z]{2}\d{4}[A-Z]\d{4}[A-Z]{2}|\d{5}[A-Z]\d{12}[A-Z]{2})\b")),
    ("PROTOCOLO", re.compile(r"\bprotocolo\s*(?:n[º°o.]*|número)?\s*[:#]?\s*(\d{1,3}(?:\.\d{3})+|\d{1,6})\b", re.IGNORECASE)),
    # --- recursos humanos
    ("EMPLEADO", re.compile(r"(?:\bn[º°o.]*\s*(?:de\s+)?(?:empleado|trabajador|personal|matr[ií]cula)|\bid\.?\s*(?:de\s+)?empleado|\bc[oó]digo\s+(?:de\s+)?empleado|\blegajo)"
                            r"\s*[:#]?\s*([A-Z]{0,3}-?\d{2,10})\b", re.IGNORECASE)),
    ("SALARIO", re.compile(r"(?:\bsalario|\bsueldo|\bretribuci[oó]n|\bn[oó]mina|\bbruto\s+anual|\bneto|\bimporte\s+l[ií]quido|\bl[ií]quido\s+a\s+percibir|"
                           r"\btotal\s+devengado|\bbase\s+de\s+cotizaci[oó]n|\bcomplemento|\bplus|\bbonus|\bindemnizaci[oó]n)[^\n\d]{0,40}?"
                           r"(\d{1,3}(?:\.\d{3})+(?:,\d{2})?\s?(?:€|euros|EUR)?|\d{3,6}(?:,\d{2})?\s?(?:€|euros|EUR))", re.IGNORECASE)),
    ("CCC", re.compile(r"(?:\bCCC|\bc[oó]digo\s+(?:de\s+)?cuenta\s+(?:de\s+)?cotizaci[oó]n|\bcuenta\s+de\s+cotizaci[oó]n)\s*[:#]?\s*(\d{2}\s?/?\s?\d{7,9}\s?/?\s?\d{2})\b", re.IGNORECASE)),
]

# Tolerancia a errores típicos de OCR (solo se usa en páginas escaneadas)
_OCR_LETRA = {"2": "Z", "7": "ZT", "5": "S", "8": "B", "6": "G", "1": "TLJ", "0": "DQ", "4": "A", "9": "GQ", "3": "B"}
RE_OCR_DNI = re.compile(r"\b(\d{8})[ \-]?(\d)\b")
RE_OCR_EMAIL = re.compile(r"\b[\w.+\-]+\s?(?:\(Q|\(W|\(a|\(@|©|®|\(0)\s?[\w\-]+(?:\.[\w\-]+)+\b")

_PAL = rf"(?:[{MAY}][{MIN}]+(?:-[{MAY}][{MIN}]+)?|[{MAY}]{{2,}}(?:-[{MAY}]{{2,}})?)"
_CONECTOR = r"(?:de\s+la|de\s+las|de\s+los|del|de|y|i|da|do|das|dos|e|DE\s+LA|DE\s+LOS|DEL|DE|Y|DA|DO)"
RE_SECUENCIA = re.compile(rf"\b{_PAL}(?:\s+(?:{_CONECTOR}\s+)?{_PAL})*")
RE_TITULO = re.compile(rf"(?<![\w.]){TITULOS}\s+({_PAL}(?:\s+(?:{_CONECTOR}\s+)?{_PAL}){{0,4}})")
RE_ETIQUETA_NOMBRE = re.compile(
    rf"(?:\b(?:Nombre(?:\s+y\s+apellidos|\s+completo)?|Apellidos(?:\s+y\s+nombre)?|Paciente|Titular|Cliente|Alumno|Alumna|"
    rf"Trabajador|Trabajadora|Empleado|Empleada|Solicitante|Interesado|Interesada|Contacto|Responsable|Firmado|Fdo\.|Atentamente|"
    rf"Nom(?:\s+i\s+cognoms)?|Cognoms|Pacient|Sol·licitant|Signat|Signatura|"          # catalán
    rf"Nome(?:\s+e\s+apelidos)?|Apelidos|Asinado|"                                      # gallego
    rf"Izena(?:\s+eta\s+abizenak)?|Abizenak|Gaixoa|Eskatzailea|Sinatua|"                # euskera
    rf"Name|Full\s+name|First\s+name|Last\s+name|Surname|Patient|Client|Customer|Employee|Applicant|Signed|Sincerely|Regards|"
    rf"Hola|Querid[oa]|Estimad[oa]|Apreciad[oa]|Benvolgud[ae]|Estimat|Estimada|Dear|Hi|Hello|Kaixo)"
    rf"[ \t]*[:,\-]?[ \t]*(?:{TITULOS}[ \t]+)?)({_PAL}(?:[ \t]+(?:{_CONECTOR}[ \t]+)?{_PAL}){{0,4}})")
RE_NOMBRE_JAUNA = re.compile(rf"\b({_PAL}(?:\s+{_PAL}){{1,3}})\s+(?:jaunak?|andreak?|anderea)\b")  # euskera: «Iker Etxeberria jauna»
RE_COMA_NOMBRE = re.compile(rf"^,\s*({_PAL}(?:\s+{_PAL})?)")


def _tiene_nombre_conocido(txt):
    """True si alguna palabra del texto está en las listas de nombres o apellidos."""
    return any(_sin_tildes(p.lower().strip(".,")) in NOMBRES_SET or _sin_tildes(p.lower().strip(".,")) in APELLIDOS_SET
               for p in txt.split())


# Expresiones con aspecto de nombre que no son personas (lugares, fiestas, marcas, hospitales…)
_NO_PERSONA_INICIO = set("""san santa santo sant sao virgen nuestra semana lunes martes miercoles jueves viernes sabado domingo
enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre
jefe jefa director directora subdirector subdirectora gerente tecnico tecnica coordinador coordinadora presidente presidenta
secretario secretaria responsable administrador administradora consejero consejera delegado delegada""".split())
_NO_PERSONA_FRASES = [re.compile(r"(?<!\w)" + f + r"(?!\w)") for f in (
    "santiago de compostela", "san sebastian", "santiago bernabeu", "don simon", "ciudad real", "castilla y leon",
    "castilla la mancha", "castilla-la mancha", "reina sofia", "virgen del rocio", "gregorio maranon", "ramon y cajal",
    "severo ochoa", "doce de octubre", "santa lucia", "juan carlos i", "rey juan carlos", "principe de asturias",
    "puerta del sol", "camp nou", "costa rica", "puerto rico", "san francisco", "santa cruz", "los angeles",
    "marques de valdecilla", "miguel servet", "lozano blesa", "clara campoamor")]
RE_LUGAR_ANTES = re.compile(
    r"(?:hospital|cl[ií]nica|calle|c/|avenida|avda\.?|av\.|plaza|pza\.|paseo|ronda|traves[ií]a|camino|carretera|colegio|"
    r"instituto|ies|ceip|cp|universidad|estadio|fundaci[oó]n|museo|teatro|premios?|aeropuerto|parque|residencia|"
    r"polideportivo|centro\s+de\s+salud|pabell[oó]n|biblioteca|auditorio|edificio|torre|barrio|urbanizaci[oó]n)"
    r"(?:\s+(?:universitario|cl[ií]nico|general|provincial|comarcal|p[uú]blico|municipal|nacional|internacional|de|del|la|el|los|las))*"
    r"\s*$", re.IGNORECASE)


def no_es_persona(h, texto):
    """Descarta falsos positivos típicos de nombre: «San Juan», «Miércoles Santo», «Santiago de Compostela»,
    «Hospital Gregorio Marañón», «Calle Juan Bravo», «Don Simón»…"""
    t = _sin_tildes(re.sub(r"\s+", " ", h.texto).strip().lower())
    palabras = [p.strip(".,;:()") for p in t.split()]
    if not palabras:
        return True
    if palabras[0] in _NO_PERSONA_INICIO:
        return True
    antes = texto[max(0, h.inicio - 45):h.inicio]
    if RE_LUGAR_ANTES.search(antes):
        return True
    if re.search(r"(?:^|\s)(?:san|santa|santo|sant|virgen|nuestra\s+se[ñn]ora)\s*$", antes, re.IGNORECASE):
        return True
    contexto = _sin_tildes((antes[-12:] + h.texto + texto[h.fin:h.fin + 20]).lower())
    return any(f.search(contexto) for f in _NO_PERSONA_FRASES)


def _detecta_nombres(texto: str):
    """Detector de nombres por reglas, sin IA: tratamientos («Sr.», «Dña.»), etiquetas como «Nombre:»
    y secuencias de nombres y apellidos conocidos. Devuelve una lista de Hallazgo de tipo PERSONA.
    """
    hallazgos = []
    for patron in (RE_TITULO, RE_ETIQUETA_NOMBRE, RE_NOMBRE_JAUNA):
        for m in patron.finditer(texto):
            if patron is RE_ETIQUETA_NOMBRE:
                # «Responsable Comercial», «Cliente Preferente»: sin «:» detrás de la etiqueta, solo si parece un nombre
                separador = texto[m.start():m.start(1)]
                if not re.search(r"[:\-]", separador) and not _tiene_nombre_conocido(m.group(1)):
                    continue
            hallazgos.append(Hallazgo(m.start(1), m.end(1), "PERSONA", m.group(1)))
    for m in RE_SECUENCIA.finditer(texto):
        palabras = re.findall(_PAL, m.group(0))
        claves = [_sin_tildes(p.lower()) for p in palabras]
        # Recortar la secuencia para que empiece en el primer nombre de pila conocido
        idx = next((i for i, c in enumerate(claves) if c in NOMBRES_SET), None)
        inicio_rel = None
        if idx is not None and len(claves) - idx >= 2:
            inicio_rel = idx
        else:
            # Formato "García López, Juan" o dos apellidos frecuentes seguidos
            for i in range(len(claves) - 1):
                if claves[i] in APELLIDOS_SET and claves[i + 1] in APELLIDOS_SET:
                    inicio_rel = i
                    break
        if inicio_rel is None:
            continue
        # posición del inicio de la palabra inicio_rel dentro del match
        pos = m.start()
        for p in palabras[:inicio_rel]:
            pos = texto.index(p, pos) + len(p)
        ini = texto.index(palabras[inicio_rel], pos)
        fin = m.end()
        resto = RE_COMA_NOMBRE.match(texto[fin:])
        if resto and _sin_tildes(resto.group(1).split()[0].lower()) in NOMBRES_SET:
            fin += resto.end()
        hallazgos.append(Hallazgo(ini, fin, "PERSONA", texto[ini:fin]))
    return hallazgos


_PALABRAS_IDIOMA = {
    "es": set("el la los las de del que y en por para con una uno es son está pero como más este esta también muy".split()),
    "ca": set("el la els les de del que i en per amb una un és són però com més aquest aquesta també molt".split()),
    "gl": set("o a os as de do da dos das que e en por para cunha unha un é son pero como máis este esta tamén moi".split()),
    "eu": set("eta da du dira ez bat bere baina ere hau hori zen dago izan beste egin edo dute nire zure".split()),
    "en": set("the and of to in is that for it with as was on be at by this are or from have an not".split()),
}
NOMBRES_IDIOMA = {"es": "Español", "ca": "Català", "gl": "Galego", "eu": "Euskara", "en": "English"}


def detectar_idioma(texto: str) -> str:
    """Idioma aproximado del texto (es, ca, gl, eu, en) contando palabras muy frecuentes."""
    palabras = re.findall(r"[a-záéíóúàèòïüñç·]+", texto[:20000].lower())
    if not palabras:
        return "es"
    cuenta = {k: sum(1 for p in palabras if p in v) for k, v in _PALABRAS_IDIOMA.items()}
    # rasgos inequívocos
    cuenta["ca"] += 3 * sum(1 for p in palabras if p in ("amb", "els", "però", "aquest", "aquesta", "molt", "perquè"))
    cuenta["gl"] += 3 * sum(1 for p in palabras if p in ("unha", "cunha", "tamén", "moi", "xa", "non", "máis", "veciña"))
    cuenta["eu"] += sum(1 for p in palabras if p.endswith(("ak", "aren", "ko", "tzen", "tik", "ari")))
    mejor = max(cuenta, key=cuenta.get)
    return mejor if cuenta[mejor] > 0 else "es"


class DetectorNombresIA:
    """Detección avanzada de nombres con spaCy (offline). Usa el modelo español por defecto y, si están
    instalados, los modelos de inglés y catalán cuando el texto está en esos idiomas."""

    MODELOS = {"es": ("es_core_news_md", "es_core_news_sm", "es_core_news_lg"),
               "en": ("en_core_web_sm", "en_core_web_md"),
               "ca": ("ca_core_news_sm", "ca_core_news_md")}
    DESACTIVAR = ["parser", "lemmatizer", "tagger", "morphologizer", "attribute_ruler", "senter", "tok2vec_"]

    def __init__(self):
        self.modelos = {}
        self.nlp = self._cargar("es")

    def _cargar(self, idioma):
        """Carga (una sola vez) el modelo de spaCy del idioma pedido, si está instalado."""
        if idioma in self.modelos:
            return self.modelos[idioma]
        nlp = None
        try:
            import spacy
            for modelo in self.MODELOS.get(idioma, ()):
                try:
                    nlp = spacy.load(modelo, disable=[c for c in self.DESACTIVAR])
                    break
                except Exception:
                    continue
        except Exception:
            pass
        self.modelos[idioma] = nlp
        return nlp

    @property
    def disponible(self):
        """True si hay al menos un modelo de spaCy instalado."""
        return self.nlp is not None

    def idiomas_disponibles(self):
        """Idiomas con modelo de spaCy instalado."""
        return [NOMBRES_IDIOMA[i] for i in ("es", "en", "ca") if self._cargar(i) is not None]

    def _valorar(self, texto, ini, txt, exigir_conocido_en_corto=True):
        """Decide si un trozo marcado como persona por la IA lo es de verdad."""
        izq = len(txt) - len(txt.lstrip())
        ini, txt = ini + izq, txt.strip().rstrip(".,;:")
        recorte = _recortar_persona(Hallazgo(ini, ini + len(txt), "PERSONA", txt)) if txt else None
        if recorte is None:
            return None
        ini, txt = recorte.inicio, recorte.texto
        palabras = txt.split()
        if not palabras:
            return None
        claves = [_sin_tildes(p.lower().strip(".,")) for p in palabras]
        mayus = sum(1 for p in palabras if p[:1].isupper())
        conocido = any(c in NOMBRES_SET or c in APELLIDOS_SET for c in claves)
        # En textos cortos sin frase alrededor (celdas, títulos, líneas de un formulario) la IA confunde mucho:
        # «Plan Estratégico», «Tornillo Hexagonal», «Online Subscription». Ahí solo vale con un nombre conocido.
        a = texto.rfind("\n", 0, ini) + 1
        b = texto.find("\n", ini + len(txt))
        linea = texto[a:b if b >= 0 else len(texto)]
        corto = len(texto.split()) <= 6 or len(linea.split()) <= 6
        if not conocido:
            if mayus < 1 or len(palabras) > 6 or (corto and exigir_conocido_en_corto) or (mayus < 2 and exigir_conocido_en_corto):
                return None
            if not all(_forma_de_nombre(p) for p in palabras) or any(c in _NO_NOMBRE_IA for c in claves):
                return None
        m = re.match(rf"{TITULOS}\s+", txt)
        if m:
            ini, txt = ini + m.end(), txt[m.end():]
        txt = re.sub(r"['’]s$", "", txt)  # «John's» -> «John»
        if len(txt.strip()) < 2:
            return None
        return Hallazgo(ini, ini + len(txt), "PERSONA", txt)

    def detecta(self, texto: str):
        """Busca personas con spaCy y aplica los mismos filtros que el resto de detectores (_valorar)."""
        if not self.nlp or not texto.strip():
            return []
        idioma = detectar_idioma(texto)
        nlp = self._cargar(idioma) if idioma in self.MODELOS else None
        nlp = nlp or self.nlp   # gallego y euskera: el modelo español funciona razonablemente
        res = []
        for ent in nlp(texto[:1_000_000]).ents:
            if ent.label_ not in ("PER", "PERSON"):
                continue
            # La IA a veces une varias líneas de un PDF o formulario («Mónica San Vicente\nCliente\nUniversidad»):
            # cada línea se valora por separado.
            pos = ent.start_char
            for trozo in ent.text.split("\n"):
                ini_t = pos
                pos += len(trozo) + 1
                h = self._valorar(texto, ini_t, trozo)
                if h:
                    res.append(h)
        return res


_NO_NOMBRE_IA = set("""online subscription fixed user users per sub edu server standard core licensing license volume unified
planner enterprise premium business professional basic plan suite cloud office apps app student faculty staff
cliente clientes universidad contrato campus numero total subtotal precio fecha iva factura presupuesto referencia
denominacion cantidad email correo telefono direccion edificio poblacion apellido apellidos nombre firma importe
concepto unidad unidades descripcion producto servicio servicios oferta pedido codigo ref tipo modelo version
hola estimado estimada estimados querido querida apreciado apreciada atentamente saludos dear hi hello
landlord landlords landlady tenant tenants lessor lessee buyer seller vendor purchaser employer employee contractor
customer client patient claimant defendant plaintiff witness guarantor party parties signed signature""".split())


def _recortar_persona(h):
    """Quita palabras que no son de nombre pegadas al principio o al final: «Apellido Jesús Pérez» -> «Jesús Pérez»,
    «Mónica Sanz Cliente Universidad» -> «Mónica Sanz» (pasa en PDF y formularios, donde las líneas se juntan)."""
    trozos = [(m.start(), m.end(), _sin_tildes(m.group(0).lower().strip(".,;:()"))) for m in re.finditer(r"\S+", h.texto)]
    while trozos and trozos[0][2] in _NO_NOMBRE_IA:
        trozos.pop(0)
    for i, t in enumerate(trozos):
        if i > 0 and t[2] in _NO_NOMBRE_IA:
            trozos = trozos[:i]
            break
    if not trozos:
        return None
    a, b = trozos[0][0], trozos[-1][1]
    txt = h.texto[a:b].rstrip(",;:")
    if len(txt) < 2:
        return None
    return Hallazgo(h.inicio + a, h.inicio + a + len(txt), h.tipo, txt)


def _forma_de_nombre(palabra):
    """Palabra con forma de nombre propio: «García», «GARCÍA», «O'Neill», «Jean-Luc». No «VL», «A3», «M365»."""
    p = palabra.strip(".,;:()")
    return bool(re.fullmatch(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*", p)) and (len(p) >= 3 or p.lower() in ("de", "la", "y", "i", "e"))


class DetectorNombresTransformer:
    """IA de nombres con RoBERTa-BNE en ONNX (más precisa que spaCy). Mismo interfaz que DetectorNombresIA."""

    def __init__(self, carpeta=None, estricto=False):
        self.estricto = estricto
        try:
            from .ner_onnx import NerOnnx
            self.ner = NerOnnx(carpeta)
        except Exception:
            self.ner = None

    @property
    def disponible(self):
        """True si el modelo se ha cargado bien."""
        return self.ner is not None

    def idiomas_disponibles(self):
        """El modelo es único para todos los idiomas."""
        return ["Español", "English", "Català", "Galego", "Euskara"] if self.ner else []

    def detecta(self, texto: str):
        """Devuelve las personas del texto como lista de Hallazgo de tipo PERSONA."""
        if not self.ner or not texto.strip():
            return []
        res = []
        for ini, fin, txt in self.ner.personas(texto[:1_000_000]):
            h = DetectorNombresIA._valorar(None, texto, ini, txt, exigir_conocido_en_corto=self.estricto)
            if h:
                res.append(h)
        return res


def crear_detector_nombres():
    """La mejor IA de nombres disponible: RoBERTa-BNE (ONNX) si está el modelo; si no, spaCy; si no, ninguna."""
    tr = DetectorNombresTransformer()
    if tr.disponible:
        return tr
    return DetectorNombresIA()


def detectar(texto: str, activas: set, personalizadas=(), excluidas=(), ia: DetectorNombresIA = None, ocr=False,
             forzados=None):
    """Devuelve una lista de Hallazgo sin solapamientos, ordenada por posición.
    forzados: {texto: tipo} que hay que ocultar siempre con su tipo (p. ej. los que señala la comprobación final)."""
    if not texto:
        return []
    hallazgos = []
    for termino, tipo in (forzados or {}).items():
        if len(termino.strip()) >= 2:
            patron = r"\s+".join(re.escape(x) for x in termino.split())
            for m in re.finditer(r"(?<!\w)" + patron + r"(?!\w)", texto, re.IGNORECASE):
                hallazgos.append(Hallazgo(m.start(), m.end(), tipo, m.group(0)))
    if ocr:
        if "DNI" in activas:
            for m in RE_OCR_DNI.finditer(texto):
                letra = _LETRAS_DNI[int(m.group(1)) % 23]
                if letra in _OCR_LETRA.get(m.group(2), ""):
                    hallazgos.append(Hallazgo(m.start(), m.end(), "DNI", m.group(0)))
        if "EMAIL" in activas:
            for m in RE_OCR_EMAIL.finditer(texto):
                hallazgos.append(Hallazgo(m.start(), m.end(), "EMAIL", m.group(0)))
    if "PERSONALIZADO" in activas:
        for termino in personalizadas:
            termino = termino.strip()
            if len(termino) < 2:
                continue
            for m in re.finditer(r"(?<!\w)" + re.escape(termino) + r"(?!\w)", texto, re.IGNORECASE):
                hallazgos.append(Hallazgo(m.start(), m.end(), "PERSONALIZADO", m.group(0)))
    for tipo, patron, validador in PATRONES:
        if tipo not in activas:
            continue
        for m in patron.finditer(texto):
            t = m.group(0).strip(" ,.-")
            if len(t) < 3:
                continue
            if validador and not validador(t):
                continue
            ini = m.start() + m.group(0).index(t)
            hallazgos.append(Hallazgo(ini, ini + len(t), tipo, t))
    for tipo, patron in PATRONES_CONTEXTO:
        if tipo in activas:
            for m in patron.finditer(texto):
                hallazgos.append(Hallazgo(m.start(1), m.end(1), tipo, m.group(1)))
    if "PERSONA" in activas:
        personas = _detecta_nombres(texto)
        if ia is not None and ia.disponible:
            personas += ia.detecta(texto)
        personas = [r for r in (_recortar_persona(h) for h in personas) if r is not None]
        hallazgos += [h for h in personas if not no_es_persona(h, texto)]

    excl = {re.sub(r"\s+", " ", e.strip().lower()) for e in excluidas if e.strip()}
    hallazgos = [h for h in hallazgos if re.sub(r"\s+", " ", h.texto.strip().lower()) not in excl]
    forz = {re.sub(r"\s+", " ", t.strip().lower()) for t in (forzados or {})}

    # Resolver solapamientos: prioridad a personalizados, luego a los más largos
    prioridad = {"PERSONALIZADO": 0, "EMAIL": 1, "IBAN": 1, "TARJETA": 1, "NSS": 1, "DNI": 1, "FECHA_NAC": 1, "PASAPORTE": 1,
                 **{k: 1 for k in SECTOR}}
    hallazgos.sort(key=lambda h: (-1 if re.sub(r"\s+", " ", h.texto.strip().lower()) in forz else prioridad.get(h.tipo, 2),
                                  -(h.fin - h.inicio)))
    ocupado = []
    final = []
    for h in hallazgos:
        if any(h.inicio < f and i < h.fin for i, f in ocupado):
            continue
        ocupado.append((h.inicio, h.fin))
        final.append(h)
    return sorted(final, key=lambda h: h.inicio)


class Anonimizador:
    """Mantiene una tabla de correspondencias coherente: el mismo dato recibe siempre la misma etiqueta
    en todos los documentos procesados en una misma tanda.

    modo = "etiqueta" -> [PERSONA_1], [DNI_1]...  (reversible con la clave)
    modo = "tachado"  -> ████████ (irreversible)
    modo = "seudonimo" -> «Lucía Romero Vidal», un DNI inventado... (reversible con la clave)
    """

    TACHADO = "\u2588" * 8

    def __init__(self, activas=None, personalizadas=(), excluidas=(), usar_ia=False, modo="etiqueta", ia=None):
        self.activas = set(activas if activas is not None else [k for k, v in CATEGORIAS.items() if v[2]])
        self.personalizadas = [p.strip() for p in personalizadas if p.strip()]
        self.excluidas = [e.strip() for e in excluidas if e.strip()]
        self.ia = ia if ia is not None else (DetectorNombresIA() if usar_ia else None)
        self.modo = modo
        self.tabla = {}        # clave normalizada -> etiqueta
        self.originales = {}   # etiqueta -> texto original
        self.tipo_de = {}      # etiqueta -> tipo
        self.contadores = {}
        self.excluidas_claves = set()  # datos que el usuario ha desmarcado en la revisión
        self.contexto = {}             # clave -> frase donde aparece el dato (para la revisión)
        self.descripcion = {}          # etiqueta -> texto a mostrar en la revisión (imágenes)
        self.opciones = {"ocr": True, "imagenes": "auto", "capa_ocr": True, "limpiar": True}
        self.cache_imagenes = {}
        self.avisos_info = []          # notas para el informe (páginas con OCR, imágenes tapadas...)
        self.forzados = {}             # texto -> tipo: datos añadidos tras la comprobación final
        self.seudonimo_de = {}         # etiqueta -> seudónimo realista (modo «seudonimo»)
        self._generador = None
        self.reiniciar_estadisticas()

    def reiniciar_estadisticas(self):
        """Vacía los contadores de la pasada actual (se llama antes de analizar y antes de guardar)."""
        self.estadisticas = {}
        self.ocurrencias = {}
        self.archivos_de = {}

    @staticmethod
    def _clave(tipo, texto):
        """Forma normalizada de un dato para reconocerlo aunque cambie la escritura: sin tildes, en minúsculas
        y, en números, sin espacios ni guiones («612 34 56 78» y «612345678» son el mismo teléfono).
        """
        t = _sin_tildes(texto.lower())
        if tipo in ("PERSONA", "PERSONALIZADO", "DIRECCION"):
            t = re.sub(r"\s+", " ", t).strip()
        else:
            t = re.sub(r"[\s.\-/()]", "", t)
            if tipo == "TELEFONO":
                t = re.sub(r"^(\+|00)34", "", t)
        return tipo + ":" + t

    def excluir(self, etiqueta):
        """Marca el dato de esa etiqueta como «no ocultar» (el usuario lo desmarcó en la revisión)."""
        for clave, etq in self.tabla.items():
            if etq == etiqueta:
                self.excluidas_claves.add(clave)

    def incluir(self, etiqueta):
        """Deshace excluir(): el dato vuelve a ocultarse."""
        self.excluidas_claves -= {c for c, e in self.tabla.items() if e == etiqueta}

    def excluido(self, tipo, texto):
        """True si el usuario desmarcó ese dato."""
        return self._clave(tipo, texto) in self.excluidas_claves

    def contexto_de(self, etiqueta):
        """Frase donde aparece el dato de esa etiqueta, para mostrarla en la revisión."""
        for clave, etq in self.tabla.items():
            if etq == etiqueta and clave in self.contexto:
                return self.contexto[clave]
        return ""

    def etiqueta(self, tipo, texto, contexto=None):
        """Devuelve el texto de sustitución. Si el usuario excluyó ese dato, devuelve el original."""
        clave = self._clave(tipo, texto)
        if contexto and clave not in self.contexto:
            self.contexto[clave] = contexto
        if clave in self.excluidas_claves:
            return texto
        if clave not in self.tabla:
            nombre = CATEGORIAS[tipo][0]
            self.contadores[nombre] = self.contadores.get(nombre, 0) + 1
            etq = f"[{nombre}_{self.contadores[nombre]}]"
            self.tabla[clave] = etq
            self.originales[etq] = re.sub(r"\s+", " ", texto).strip()
            self.tipo_de[etq] = tipo
        etq = self.tabla[clave]
        if self.modo == "seudonimo" and etq not in self.seudonimo_de:
            self.seudonimo_de[etq] = self._seudonimo(tipo, texto) or etq
        self.estadisticas[tipo] = self.estadisticas.get(tipo, 0) + 1
        self.ocurrencias[etq] = self.ocurrencias.get(etq, 0) + 1
        self.archivos_de.setdefault(etq, set()).add(getattr(self, "archivo_actual", ""))
        if self.modo == "seudonimo":
            return self.seudonimo_de.get(etq, etq)
        return self.TACHADO if self.modo == "tachado" else etq

    def _seudonimo(self, tipo, texto):
        """Genera un seudónimo realista que no coincida con ningún dato real ya visto."""
        from .seudonimos import GeneradorSeudonimos
        if self._generador is None:
            self._generador = GeneradorSeudonimos()
        self._generador.evitar = {re.sub(r"\s+", " ", o).strip().lower() for o in self.originales.values()}
        return self._generador.generar(tipo, texto)

    def sustitucion(self, etq):
        """Lo que se ve en el documento en lugar del dato: la etiqueta, el seudónimo o el tachado."""
        if self.modo == "seudonimo":
            return self.seudonimo_de.get(etq, etq)
        return self.TACHADO if self.modo == "tachado" else etq

    def reversible(self):
        """True si el modo permite recuperar los datos reales con la clave (etiquetas y seudónimos)."""
        return self.modo in ("etiqueta", "seudonimo")

    def correspondencias_clave(self):
        """Lo que se guarda en la clave para restaurar: {texto que aparece en el documento: dato original}."""
        return {self.sustitucion(e): o for e, o in self.correspondencias_usadas().items()}

    def correspondencias_usadas(self):
        """Etiqueta -> original, solo de los datos realmente sustituidos en la última pasada."""
        return {e: o for e, o in self.originales.items()
                if e in self.ocurrencias and self.tipo_de.get(e) not in NO_REVERSIBLES}

    def hallazgos(self, texto, ocr=False):
        """Detecta los datos de un texto, quita los que el usuario desmarcó y guarda su contexto."""
        hs = detectar(texto, self.activas, self.personalizadas, self.excluidas, self.ia, ocr=ocr,
                      forzados=getattr(self, "forzados", None))
        if self.excluidas_claves:
            hs = [h for h in hs if not self.excluido(h.tipo, h.texto)]
        for h in hs:
            clave = self._clave(h.tipo, h.texto)
            if clave not in self.contexto:
                a, b = max(0, h.inicio - 60), min(len(texto), h.fin + 60)
                frag = texto[a:h.inicio] + "«" + texto[h.inicio:h.fin] + "»" + texto[h.fin:b]
                frag = re.sub(r"\s+", " ", frag).strip()
                self.contexto[clave] = ("…" if a else "") + frag + ("…" if b < len(texto) else "")
        return hs

    def anonimizar_texto(self, texto):
        """Devuelve (texto con los datos sustituidos, lista de Hallazgo)."""
        hs = self.hallazgos(texto)
        partes, pos = [], 0
        for h in hs:
            partes.append(texto[pos:h.inicio])
            partes.append(self.etiqueta(h.tipo, h.texto))
            pos = h.fin
        partes.append(texto[pos:])
        return "".join(partes), hs


RE_ETIQUETA = re.compile(r"\[\s*([A-Za-z]+(?:_[A-Za-z]+)?[ _]\d+)\s*\]")


class Restaurador:
    """Hace lo contrario que Anonimizador: busca etiquetas [PERSONA_1] y pone el dato original.
    Tiene la misma interfaz, así se reutilizan los mismos procesadores de PDF, Word y Excel."""

    modo = "etiqueta"

    def __init__(self, originales: dict):
        # las claves pueden ser etiquetas ([PERSONA_1]) o seudónimos («Lucía Romero Vidal»)
        self.originales = {k.upper(): v for k, v in originales.items() if RE_ETIQUETA.fullmatch(k.strip())}
        self.seudonimos = {re.sub(r"\s+", " ", k.strip()).lower(): v for k, v in originales.items()
                           if not RE_ETIQUETA.fullmatch(k.strip()) and len(k.strip()) >= 3}
        self.re_seudonimos = None
        if self.seudonimos:
            claves = sorted(self.seudonimos, key=len, reverse=True)
            self.re_seudonimos = re.compile(
                "|".join(r"(?<!\w)" + r"\s+".join(re.escape(p) for p in k.split()) + r"(?!\w)" for k in claves),
                re.IGNORECASE)
        self.activas = set()
        self.estadisticas = {}
        self.ocurrencias = {}
        self.avisos_info = []
        self.descripcion = {}
        self.opciones = {"ocr": False, "imagenes": "no", "capa_ocr": False}

    def _orig(self, etq):
        """Dato original de una etiqueta o un seudónimo, o None si no está en la clave."""
        orig = self.originales.get("[" + re.sub(r"\s+", "_", etq.strip("[] ").upper()) + "]")
        if orig is None:
            orig = self.seudonimos.get(re.sub(r"\s+", " ", etq.strip()).lower())
        return orig

    def hallazgos(self, texto, ocr=False):
        """Busca en el texto las etiquetas y los seudónimos que están en la clave."""
        res = []
        for m in RE_ETIQUETA.finditer(texto or ""):
            if self._orig(m.group(0)) is not None:
                res.append(Hallazgo(m.start(), m.end(), "RESTAURADO", m.group(0)))
        if self.re_seudonimos is not None:
            ocupado = [(h.inicio, h.fin) for h in res]
            for m in self.re_seudonimos.finditer(texto or ""):
                if not any(m.start() < f and i < m.end() for i, f in ocupado):
                    res.append(Hallazgo(m.start(), m.end(), "RESTAURADO", m.group(0)))
            res.sort(key=lambda h: h.inicio)
        return res

    def etiqueta(self, tipo, texto, contexto=None):
        """Devuelve el dato original (es el equivalente de Anonimizador.etiqueta al revés)."""
        orig = self._orig(texto)
        if orig is None:
            return texto
        self.estadisticas["RESTAURADO"] = self.estadisticas.get("RESTAURADO", 0) + 1
        return orig

    def anonimizar_texto(self, texto):
        """Devuelve (texto con los datos reales, lista de Hallazgo). Se llama así para compartir interfaz."""
        hs = self.hallazgos(texto)
        partes, pos = [], 0
        for h in hs:
            partes += [texto[pos:h.inicio], self.etiqueta(h.tipo, h.texto)]
            pos = h.fin
        partes.append(texto[pos:])
        return "".join(partes), hs


def restaurar_texto(texto: str, originales: dict) -> str:
    """Sustituye las etiquetas [PERSONA_1] (o los seudónimos) por los datos originales (para la respuesta de la IA)."""
    return Restaurador(originales).anonimizar_texto(texto)[0]
