# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Seudónimos realistas: en lugar de [PERSONA_1] pone «Lucía Romero Vidal», un DNI inventado con letra válida,
un correo @example.com, etc. Son coherentes (el mismo dato recibe siempre el mismo seudónimo) y reversibles con
la tabla de correspondencias.

Los valores se eligen para no apuntar a nadie real cuando es posible: correos en el dominio reservado example.com,
IP de documentación (192.0.2.x), tarjetas con prefijo de pruebas, cuentas con un banco inexistente (código 9999)."""
import random
import re
import unicodedata

NOMBRES = ("Lucía Martina Sofía Julia Paula Valeria Daniela Alba Carmen Elena Laura Marta Irene Clara Noelia "
           "Andrea Beatriz Silvia Rosa Inés Nuria Teresa Pilar Olga Ainhoa Hugo Martín Pablo Mateo Álvaro "
           "Adrián Diego Mario Leo Manuel Javier Sergio Raúl Jorge Andrés Óscar Rubén Víctor Iván Gonzalo "
           "Tomás Ignacio Marcos Héctor Íñigo").split()
APELLIDOS = ("Romero Vidal Navarro Molina Ortega Delgado Castro Ortiz Rubio Marín Sanz Iglesias Medina Garrido "
             "Cortés Castillo Santos Lozano Guerrero Cano Prieto Méndez Cruz Calvo Gallego Vega León Herrera "
             "Márquez Peña Flores Cabrera Campos Fuentes Carrasco Diez Caballero Reyes Nieto Aguilar Pascual "
             "Santana Herrero Montero Hidalgo Lorenzo Giménez Ibáñez Ferrer Durán Vicente Benítez Mora Arias "
             "Varela Soler Esteban Bravo Rojas Pastor Parra Crespo").split()
_MUJERES = NOMBRES[:NOMBRES.index("Hugo")]
_HOMBRES = NOMBRES[NOMBRES.index("Hugo"):]
_FEMENINOS_SIN_A = set("""carmen pilar isabel ines raquel beatriz belen mercedes dolores consuelo rocio nieves soledad
montserrat esther ester lourdes ruth noemi maite itziar miren elisabet mar sol luz rosario amparo asuncion
concepcion encarnacion abigail mariluz araceli inmaculada""".split())
_MASCULINOS_CON_A = set("borja luca joshua jonatan".split())


def _es_apellido(palabra):
    """True si la palabra está en la lista de apellidos y no en la de nombres."""
    from .nombres import APELLIDOS as APELLIDOS_REALES, NOMBRES as NOMBRES_REALES
    p = _ascii(palabra).lower().strip(".,")
    return (p in {_ascii(a).lower() for a in APELLIDOS} or p in APELLIDOS_REALES) and p not in NOMBRES_REALES


def _genero(nombre):
    """«f», «m» o None según el primer nombre (heurística sencilla para que «Dña. María» no pase a «Dña. Hugo»)."""
    n = _ascii(nombre).lower().strip(".,")
    if not n.isalpha() or len(n) < 2:
        return None
    if n in _FEMENINOS_SIN_A:
        return "f"
    if n.endswith("a") and n not in _MASCULINOS_CON_A:
        return "f"
    return "m"


_CALLES = ("Calle", "Avenida", "Plaza", "Paseo", "Calle", "Calle")
_LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"
_CONSONANTES = "BCDFGHJKLMNPRSTVWXYZ"
_MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
          "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def _ascii(s):
    """Quita tildes y signos para usar el texto en un correo inventado."""
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _como(original, nuevo):
    """Copia el estilo de mayúsculas del original."""
    letras = [c for c in original if c.isalpha()]
    if letras and all(c.isupper() for c in letras) and len(letras) > 3:
        return nuevo.upper()
    return nuevo


def _digitos_como(original, digitos):
    """Pone los dígitos nuevos respetando los separadores (espacios, puntos, guiones) del original."""
    it = iter(digitos)
    salida = []
    for c in original:
        if c.isdigit():
            salida.append(next(it, "0"))
        else:
            salida.append(c)
    return "".join(salida)


class GeneradorSeudonimos:
    """Fabrica seudónimos realistas sin repetir ninguno y sin coincidir con datos reales.

    Con una semilla fija (semilla=...) genera siempre los mismos valores, útil en las pruebas.
    """
    def __init__(self, semilla=None):
        self.rnd = random.Random(semilla)
        self.usados = set()          # seudónimos ya dados (en minúsculas)
        self.evitar = set()          # datos reales (en minúsculas): un seudónimo nunca coincide con uno de ellos
        self._n = {}

    def _num(self, tipo):
        """Contador por tipo, para numerar valores que deben ser distintos."""
        self._n[tipo] = self._n.get(tipo, 0) + 1
        return self._n[tipo]

    def _unico(self, fabricar, intentos=200):
        """Llama a fabricar() hasta obtener un valor no usado ni real; None si no lo consigue."""
        for _ in range(intentos):
            v = fabricar()
            k = v.lower()
            if k not in self.usados and k not in self.evitar:
                self.usados.add(k)
                return v
        return None

    # ------------------------------------------------------------------ tipos
    def persona(self, original):
        """Nombre inventado del mismo género y con el mismo número de palabras que el original
        («Dña. María Pérez» -> «Lucía Romero»). Si es una sola palabra con pinta de apellido, otro apellido.
        """
        palabras = [p for p in re.split(r"\s+", original.strip()) if p]
        n = len(palabras)

        genero = _genero(palabras[0]) if palabras else None
        lista = _MUJERES if genero == "f" else _HOMBRES if genero == "m" else NOMBRES

        def fab():
            nombre = self.rnd.choice(lista)
            if n <= 1:
                # un solo nombre o un solo apellido: se respeta (si parece apellido, otro apellido)
                return self.rnd.choice(APELLIDOS) if _es_apellido(original) else nombre
            ap = self.rnd.sample(APELLIDOS, 2)
            return f"{nombre} {ap[0]}" if n == 2 else f"{nombre} {ap[0]} {ap[1]}"

        def parecido():
            # de varios candidatos, el de longitud más parecida: en un PDF cabe en el mismo hueco sin encoger la letra
            candidatos = [fab() for _ in range(10)]
            return min(candidatos, key=lambda c: abs(len(c) - len(original.strip())))
        v = self._unico(parecido)
        return _como(original, v) if v else None

    def dni(self, original):
        """DNI o NIE inventado, con letra de control válida y el mismo separador antes de la letra que el original."""
        t = original.strip().upper()
        nie = t[:1] in "XYZ"

        def fab():
            if nie:
                pref = self.rnd.choice("XYZ")
                num = f"{self.rnd.randint(0, 9999999):07d}"
                letra = _LETRAS_DNI[int(str("XYZ".index(pref)) + num) % 23]
                return pref + num + letra
            num = f"{self.rnd.randint(10000000, 99999999):08d}"
            return num + _LETRAS_DNI[int(num) % 23]
        v = self._unico(fab)
        if not v:
            return None
        if "-" in t or " " in t:  # 12345678-Z
            sep = "-" if "-" in t else " "
            v = v[:-1] + sep + v[-1]
        return v

    def email(self, original):
        """Correo inventado en el dominio reservado example.com."""
        def fab():
            nombre = _ascii(self.rnd.choice(NOMBRES)).lower()
            ap = _ascii(self.rnd.choice(APELLIDOS)).lower()
            return f"{nombre}.{ap}{self.rnd.randint(1, 99)}@example.com"
        return self._unico(fab)

    def telefono(self, original):
        """Teléfono inventado con el mismo prefijo internacional, el mismo primer dígito (móvil o fijo) y el mismo formato."""
        digitos = re.sub(r"\D", "", original)
        prefijo = ""
        if original.strip().startswith("+") or digitos.startswith("0034"):
            prefijo = digitos[:4] if digitos.startswith("0034") else digitos[:2]
        local = digitos[len(prefijo):]
        primero = local[:1] if local[:1] in "6789" else "6"

        def fab():
            nuevo = prefijo + primero + "".join(str(self.rnd.randint(0, 9)) for _ in range(max(len(local) - 1, 8)))
            return _digitos_como(original, nuevo)
        return self._unico(fab)

    def iban(self, original):
        """IBAN inventado del mismo país, con dígitos de control válidos y un código de banco inexistente (9999)."""
        t = re.sub(r"\s", "", original.upper())
        pais = t[:2] if t[:2].isalpha() else "ES"
        largo = max(len(t) - 4, 20)

        def fab():
            # banco 9999: no existe en España
            cuerpo = "9999" + "".join(str(self.rnd.randint(0, 9)) for _ in range(largo - 4))
            numero = int("".join(str(int(c, 36)) for c in cuerpo + pais + "00"))
            control = 98 - numero % 97
            return _digitos_como_iban(original, f"{pais}{control:02d}{cuerpo}")
        return self._unico(fab)

    def tarjeta(self, original):
        """Número de tarjeta de pruebas que pasa el algoritmo de Luhn."""
        digitos = re.sub(r"\D", "", original)
        largo = len(digitos) if 13 <= len(digitos) <= 19 else 16

        def fab():
            base = "4000" + "".join(str(self.rnd.randint(0, 9)) for _ in range(largo - 5))
            return _digitos_como(original, base + _luhn(base))
        return self._unico(fab)

    def nss(self, original):
        """Número de la Seguridad Social inventado con dígitos de control válidos."""
        def fab():
            prov = self.rnd.randint(1, 52)
            num = self.rnd.randint(1000000, 99999999)
            diez = f"{prov:02d}{num:08d}"
            return _digitos_como(original, f"{diez}{int(diez) % 97:02d}")
        return self._unico(fab)

    def direccion(self, original):
        """Dirección postal inventada."""
        def fab():
            return f"{self.rnd.choice(_CALLES)} {self.rnd.choice(APELLIDOS)} {self.rnd.randint(1, 120)}"
        return self._unico(fab)

    def cp(self, original):
        """Código postal inventado."""
        return self._unico(lambda: f"{self.rnd.randint(1, 52):02d}{self.rnd.randint(0, 999):03d}")

    def matricula(self, original):
        """Matrícula española inventada (4 cifras y 3 consonantes)."""
        def fab():
            letras = "".join(self.rnd.choice(_CONSONANTES) for _ in range(3))
            sep = " " if " " in original else ("-" if "-" in original else "")
            return f"{self.rnd.randint(0, 9999):04d}{sep}{letras}"
        return self._unico(fab)

    def ip(self, original):
        """Dirección IP de documentación (192.0.2.x o 2001:db8::), que no pertenece a nadie."""
        if ":" in original:
            return self._unico(lambda: f"2001:db8::{self.rnd.randint(1, 65535):x}")
        return self._unico(lambda: f"192.0.2.{self.rnd.randint(1, 254)}")

    def pasaporte(self, original):
        """Número de pasaporte inventado."""
        return self._unico(lambda: "".join(self.rnd.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(3))
                           + f"{self.rnd.randint(0, 999999):06d}")

    def fecha(self, original):
        """Otra fecha con el mismo formato (numérico o con el mes en letra)."""
        m = re.search(r"(\d{1,2})([/.\-])(\d{1,2})\2(\d{2,4})", original)
        if m:
            def fab():
                dia, mes = self.rnd.randint(1, 28), self.rnd.randint(1, 12)
                anio = int(m.group(4))
                anio = anio + self.rnd.randint(-3, 3) if anio > 99 else (anio + self.rnd.randint(-3, 3)) % 100
                ancho = len(m.group(4))
                nuevo = f"{dia:0{len(m.group(1))}d}{m.group(2)}{mes:0{len(m.group(3))}d}{m.group(2)}{anio:0{ancho}d}"
                return original[:m.start()] + nuevo + original[m.end():]
            return self._unico(fab)
        m = re.search(r"(\d{1,2})( de )(\w+)( de )(\d{4})", original, re.IGNORECASE)
        if m and m.group(3).lower() in _MESES:
            def fab2():
                mes = self.rnd.choice(list(_MESES))
                mes = mes.capitalize() if m.group(3)[0].isupper() else mes
                nuevo = f"{self.rnd.randint(1, 28)}{m.group(2)}{mes}{m.group(4)}{int(m.group(5)) + self.rnd.randint(-3, 3)}"
                return original[:m.start()] + nuevo + original[m.end():]
            return self._unico(fab2)
        return None

    # ------------------------------------------------------------------ entrada
    def generar(self, tipo, original):
        """Devuelve un seudónimo para el dato, o None si para ese tipo no hay generador (se usa la etiqueta)."""
        f = {"PERSONA": self.persona, "DNI": self.dni, "EMAIL": self.email, "TELEFONO": self.telefono,
             "IBAN": self.iban, "TARJETA": self.tarjeta, "NSS": self.nss, "DIRECCION": self.direccion,
             "CP": self.cp, "MATRICULA": self.matricula, "IP": self.ip, "PASAPORTE": self.pasaporte,
             "FECHA_NAC": self.fecha, "FECHA": self.fecha}.get(tipo)
        if not f:
            return None
        try:
            return f(original)
        except Exception:
            return None


def _luhn(base):
    """Dígito de control de Luhn para una base numérica."""
    total = 0
    for i, c in enumerate(reversed(base)):
        d = int(c)
        if i % 2 == 0:
            d *= 2
            d -= 9 if d > 9 else 0
        total += d
    return str((10 - total % 10) % 10)


def _digitos_como_iban(original, nuevo):
    """Agrupa el IBAN como el original (de 4 en 4 si tenía espacios)."""
    if re.search(r"\s", original.strip()):
        return " ".join(nuevo[i:i + 4] for i in range(0, len(nuevo), 4))
    return nuevo
