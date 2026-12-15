"""Genera un corpus de evaluación reproducible con datos 100 % inventados.

Cada caso es (texto, [(inicio, fin, tipo)]). Mezcla géneros reales (contratos, informes médicos, nóminas,
correos, facturas, actas, formularios y celdas de hoja de cálculo) con distractores que NO son datos personales
(empresas, lugares, productos, cargos, leyes, importes, códigos de producto, fechas que no son de nacimiento).
Los nombres incluyen nombres poco comunes que no están en las listas internas del programa, para medir de
verdad a la IA y no solo a las listas."""
import random

from anonimizador.seudonimos import GeneradorSeudonimos

NOMBRES_COMUNES = ("Lucía Martín", "Javier Romero", "Carmen Navarro", "Pablo Sanz", "Elena Castro", "Sergio Ortega",
                   "Marta Delgado", "Raúl Molina", "Ana Belén Prieto", "José Luis Herrero", "María Ángeles Cano",
                   "Francisco Javier Ruiz", "Laura Gil", "Daniel Vega", "Isabel Morales", "Alberto Ramos")
# Nombres y apellidos poco frecuentes (comprobado en test_precision que no están en las listas del programa)
NOMBRES_RAROS = ("Eneko Arrizurieta", "Yaiza Tabares", "Ximena Castañeira", "Ruymán Afonso", "Itziar Goñibarrena",
                 "Leire Ugalde", "Oihan Zabalegui", "Tasio Berrocal", "Nayra Cubillo", "Gaizka Olabarrieta",
                 "Brais Couceiro", "Uxía Penedo", "Anxo Lamela", "Aitana Escudé", "Pau Rovellat", "Queralt Bosom",
                 "Wilmer Quintero", "Yeray Machín", "Dafne Aranguren", "Ismael Benjelloun", "Chiara Bellomo",
                 "Mihai Popescu", "Ngozi Okafor", "Kenji Watanabe", "Svetlana Orlova", "Fatoumata Diallo")
EMPRESAS = ("Construcciones Levante S.L.", "Grupo Alfaro Logística", "Banco Santander", "Mapfre", "Telefónica",
            "El Corte Inglés", "Iberdrola", "Mercadona", "Seguros Santa Lucía", "Transportes Hermanos Ríos S.A.",
            "Clínica Dental Sonrisa", "Talleres Montalbán", "Laboratorios Cinfa", "Deloitte", "SoftwareOne Spain S.A.")
LUGARES = ("Santiago de Compostela", "San Sebastián", "Ciudad Real", "Alcalá de Henares", "Valladolid",
           "Las Palmas de Gran Canaria", "Torrejón de Ardoz", "Puerto de Santa María", "Getafe", "Pamplona")
PRODUCTOS = ("M365 A3 Unified Edu Sub Per User", "Silla Ergonómica Gris", "Tornillo Hexagonal Inox",
             "Online Subscription Fixed Lic VL", "Mesa Oficina Roble", "Licencia Adobe Acrobat Pro",
             "Volume Licensing SQL Server Standard Core", "Portátil Lenovo ThinkPad T14")
CARGOS = ("Jefe de Servicio", "Directora de Recursos Humanos", "Técnico Superior", "Responsable Comercial",
          "Coordinadora de Calidad", "Gerente", "Administrador Único")
INSTITUCIONES = ("Juzgado de Primera Instancia nº 4 de Sevilla", "Hospital Universitario La Paz", "Agencia Tributaria",
                 "Tesorería General de la Seguridad Social", "Hospital Virgen del Rocío", "Universidad de Navarra",
                 "Ayuntamiento de Getafe", "Hospital Gregorio Marañón", "Colegio Santa María del Pilar")
CALLES = ("Calle Mayor", "Avenida de la Constitución", "Calle del Pez", "Paseo de Gracia", "Calle Real",
          "Avenida de América", "Calle San Bernardo", "Plaza de España")
CIUDADES_CP = (("28013", "Madrid"), ("41001", "Sevilla"), ("08007", "Barcelona"), ("46002", "Valencia"),
               ("31006", "Pamplona"), ("15703", "Santiago de Compostela"), ("48001", "Bilbao"))


class _Texto:
    def __init__(self):
        self.partes, self.oro, self.n = [], [], 0

    def __call__(self, s, tipo=None):
        if tipo:
            self.oro.append((self.n, self.n + len(s), tipo))
        self.partes.append(s)
        self.n += len(s)
        return self

    def caso(self):
        return "".join(self.partes), self.oro


def generar(semilla=2026, repeticiones=15):
    rnd = random.Random(semilla)
    g = GeneradorSeudonimos(semilla)
    nombre = lambda: rnd.choice(NOMBRES_RAROS if rnd.random() < 0.5 else NOMBRES_COMUNES)
    apellidos2 = lambda n: n if len(n.split()) >= 3 else n + " " + rnd.choice(("Pérez", "Villalobos", "Echeverri", "Lago", "Iturbe"))
    dni = lambda: g.generar("DNI", "12345678Z")
    nie = lambda: g.generar("DNI", "X1234567L")
    tel = lambda: g.generar("TELEFONO", rnd.choice(("612 345 678", "+34 913 456 789", "699112233")))
    iban = lambda: g.generar("IBAN", "ES91 2100 0418 4502 0005 1332")
    email = lambda n: _ascii(n.split()[0]).lower() + "." + _ascii(n.split()[-1]).lower() + rnd.choice(("@gmail.com", "@hotmail.es", "@empresa.es"))
    nss = lambda: g.generar("NSS", "281234567840")
    fecha_nac = lambda: f"{rnd.randint(1, 28)}/{rnd.randint(1, 12):02d}/{rnd.randint(1950, 2004)}"
    casos = []
    plantillas = [_contrato, _informe_medico, _nomina, _correo, _factura, _acta, _formulario, _celdas, _juzgado,
                  _distractores, _otros_idiomas, _carta]
    for _ in range(repeticiones):
        for p in plantillas:
            casos.append(p(rnd, _Texto(), nombre, apellidos2, dni, nie, tel, iban, email, nss, fecha_nac).caso())
    return casos


def _ascii(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _dir(rnd, t):
    cp, ciudad = rnd.choice(CIUDADES_CP)
    t(f"{rnd.choice(CALLES)} {rnd.randint(1, 120)}", "DIRECCION")(", ")(cp, "CP")(f" {ciudad}")


def _contrato(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    a, b = ap2(nombre()), ap2(nombre())
    t(f"En {rnd.choice(LUGARES)}, a {rnd.randint(1, 28)} de marzo de 2026. REUNIDOS. De una parte, D. ")(a, "PERSONA")
    t(", mayor de edad, con DNI ")(dni(), "DNI")(" y domicilio en ")
    _dir(rnd, t)
    t(". De otra parte, Dña. ")(b, "PERSONA")(", con NIE ")(nie(), "DNI")(", en nombre de ")(rnd.choice(EMPRESAS))
    t(". La renta se abonará en la cuenta ")(iban(), "IBAN")(" del ")(rnd.choice(EMPRESAS))(".")
    return t


def _informe_medico(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    p, d = nombre(), nombre()
    t("INFORME DE ALTA\nPaciente: ")(p, "PERSONA")("\nFecha de nacimiento: ")(fnac(), "FECHA_NAC")
    t("\nNº Seguridad Social: ")(nss(), "NSS")(f"\nIngresa en el {rnd.choice(INSTITUCIONES)} por neumonía. ")
    t("Antecedentes: enfermedad de Parkinson. Tratamiento con Sintrom.\nFirmado: Dra. ")(d, "PERSONA")
    t(f", {rnd.choice(CARGOS)} de Neumología.")
    return t


def _nomina(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    e = ap2(nombre())
    t("RECIBO DE SALARIOS\nEmpresa: ")(rnd.choice(EMPRESAS))("\nTrabajador: ")(e, "PERSONA")("\nNIF: ")(dni(), "DNI")
    t("\nNº afiliación: ")(nss(), "NSS")(f"\nCategoría: {rnd.choice(CARGOS)}\nSalario base 1.850,00 €  IRPF 14 %")
    t("\nTransferencia a ")(iban(), "IBAN")
    return t


def _correo(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    a, b = nombre(), nombre()
    t("Hola ")(a.split()[0], "PERSONA")(", te paso el contrato revisado. Si tienes dudas llámame al ")(tel(), "TELEFONO")
    t(" o escríbeme a ")(email(b), "EMAIL")(". La reunión será por Microsoft Teams con el equipo de ")
    t(rnd.choice(EMPRESAS))(".\nUn saludo,\n")(b, "PERSONA")(f"\n{rnd.choice(CARGOS)}")
    return t


def _factura(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    c = ap2(nombre())
    t(f"FACTURA Nº {rnd.randint(2026000, 2026999)}\nEmisor: {rnd.choice(EMPRESAS)}\nCliente: ")(c, "PERSONA")
    t("\nDirección: ")
    _dir(rnd, t)
    t(f"\nConcepto: {rnd.choice(PRODUCTOS)}  Ref. AAD-{rnd.randint(10000, 99999)}  Cantidad {rnd.randint(1, 50)}")
    t(f"\nBase imponible {rnd.randint(100, 9000)},00 €  IVA 21 %\nTeléfono de contacto: ")(tel(), "TELEFONO")
    return t


def _acta(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    a, b, c = nombre(), nombre(), nombre()
    t("ACTA DE LA JUNTA GENERAL ORDINARIA\nAsistentes: ")(a, "PERSONA")(", ")(b, "PERSONA")(" y ")(c, "PERSONA")
    t(f". Preside la sesión el {rnd.choice(CARGOS)}. Se aprueba el Plan Estratégico y el Presupuesto Anual. ")
    t("Ruegos y Preguntas: sin intervenciones. Fecha: 12 de mayo de 2026.")
    return t


def _formulario(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    # líneas juntadas como salen de muchos PDF
    n = ap2(nombre())
    t("SOLICITUD Nombre y apellidos ")(n, "PERSONA")(" DNI/NIE ")(dni(), "DNI")(" Teléfono ")(tel(), "TELEFONO")
    t(" Correo electrónico ")(email(n), "EMAIL")(" Tipo de Contrato Campus Número de Contrato ")
    t(f"{rnd.randint(10000000, 99999999)} Producto {rnd.choice(PRODUCTOS)}")
    return t


def _celdas(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    filas = [rnd.choice(("Total General", "Base Imponible", "Responsable Comercial", "Zona Norte", "Forma Pago",
                         "Fecha Alta", "Plan Estratégico", rnd.choice(PRODUCTOS), rnd.choice(LUGARES)))]
    t(filas[0])("\n")(nombre(), "PERSONA")("\n")(rnd.choice(CARGOS))("\n")(dni(), "DNI")("\n")(rnd.choice(EMPRESAS))
    return t


def _juzgado(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    a = ap2(nombre())
    t(f"El {rnd.choice(INSTITUCIONES)} dictó sentencia en el procedimiento interpuesto por ")(a, "PERSONA")
    t(" contra la mercantil ")(rnd.choice(EMPRESAS))(", conforme a la Ley Orgánica 3/2018 y al Real Decreto 1/2015.")
    t(" El testigo, Sr. ")(nombre().split()[-1], "PERSONA")(", declaró en la Audiencia Provincial.")
    return t


def _distractores(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    t(f"La sede de {rnd.choice(EMPRESAS)} está en {rnd.choice(LUGARES)}, junto al {rnd.choice(INSTITUCIONES)}. ")
    t(f"Las fiestas de San Juan y la Semana Santa cierran la oficina. El {rnd.choice(CARGOS)} aprobó la compra de ")
    t(f"{rnd.choice(PRODUCTOS)} (ref. 5RS-{rnd.randint(10000, 99999)}) por {rnd.randint(1000, 90000)} € el 3/4/2026.")
    return t


def _otros_idiomas(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    a, b = nombre(), nombre()
    opcion = rnd.randint(0, 2)
    if opcion == 0:
        t("Benvolguda ")(a, "PERSONA")(", us confirmem la reserva a l'Hotel Miramar de Barcelona. Atentament, ")(b, "PERSONA")
    elif opcion == 1:
        t("Dear ")(a, "PERSONA")(", thank you for your application to Goldman Sachs. Best regards, ")(b, "PERSONA")
    else:
        t("O alcalde ")(a, "PERSONA")(" reuniuse coa Xunta de Galicia. Asinado: ")(b, "PERSONA")
    return t


def _carta(rnd, t, nombre, ap2, dni, nie, tel, iban, email, nss, fnac):
    a, b = nombre(), nombre()
    t("Estimada ")(a.split()[0], "PERSONA")(": le comunicamos que su solicitud ha sido aprobada por la ")
    t(f"{rnd.choice(INSTITUCIONES)}. Para cualquier consulta, contacte con ")(b, "PERSONA")(" en el ")(tel(), "TELEFONO")
    t(".\nAtentamente,\nDepartamento de Atención al Cliente")
    return t
