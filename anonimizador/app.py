# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Interfaz gráfica del Anonimizador de documentos (Windows, macOS y Linux, 100 % local)."""
import copy
import json
import re
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import traceback
from datetime import datetime
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from . import __version__
from .detectores import CATEGORIAS, PERFILES, SECTOR, Anonimizador, Restaurador, crear_detector_nombres, restaurar_texto
from . import actualizaciones
from . import i18n
from . import plataforma
from .plataforma import MASCARA_ATAJO, MASCARA_SELECCION, TECLA_ATAJO
from .i18n import _
from .comprobacion import comprobar, resumen as resumen_comprobacion
from .informe import generar_informe
from .procesadores import FORMATOS, anonimizar_archivo, extraer_texto

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    ctk.set_ctk_parent_class(TkinterDnD.Tk)
    HAY_DND = True
except Exception:  # la app funciona igual sin arrastrar y soltar
    HAY_DND = False

APP = "Anonimizador"
def _carpeta_datos():
    """Normalmente %APPDATA%\\Anonimizador en Windows, ~/Library/Application Support/Anonimizador en macOS y
    ~/.local/share/Anonimizador en Linux. En la versión portable (hay un archivo «portable.txt» junto al
    programa) todo se guarda en la subcarpeta «datos», para poder llevarlo en un USB sin dejar rastro en el PC."""
    return plataforma.carpeta_portable() or plataforma.carpeta_datos_sistema()


DATOS = _carpeta_datos()
PORTABLE = DATOS.name == "datos"
CONFIG = DATOS / "config.json"
LOG = DATOS / "anonimizador.log"
CLAVES = DATOS / "claves"

REPO = "https://github.com/jesusFernandezGomez/anonimizador-documentos"
PRIMARIO = ("#2563eb", "#3b82f6")
PRIMARIO_HOVER = ("#1d4ed8", "#2563eb")
VERDE = ("#16a34a", "#22c55e")
TARJETA = ("#ffffff", "#1f2937")
FONDO = ("#f1f5f9", "#111827")
TEXTO = ("#111827", "#e5e7eb")
TEXTO_SUAVE = ("#64748b", "#9ca3af")
BORDE = ("#cbd5e1", "#374151")
COLOR_EXT = {".pdf": "#dc2626", ".docx": "#2563eb", ".xlsx": "#16a34a", ".xlsm": "#16a34a",
             ".csv": "#0d9488", ".txt": "#6b7280", ".md": "#6b7280", ".pptx": "#ea580c", ".odt": "#0284c7",
             ".ods": "#059669", ".odp": "#c2410c", ".eml": "#7c3aed", ".msg": "#7c3aed"}


PREFIJO_TEMPORAL = "anonimizador_"


def limpiar_temporales_antiguos(horas=12):
    """Borra carpetas temporales del programa que quedaron de sesiones anteriores (si se cerró de golpe o
    se apagó el PC, no llegó a borrarlas). Solo las de más de unas horas, para no tocar las de otra ventana
    del programa que esté abierta a la vez."""
    import time
    limite = time.time() - horas * 3600
    try:
        for carpeta in Path(tempfile.gettempdir()).glob(PREFIJO_TEMPORAL + "*"):
            try:
                if carpeta.is_dir() and not carpeta.name.startswith(PREFIJO_TEMPORAL + "autotest") \
                        and carpeta.stat().st_mtime < limite:
                    shutil.rmtree(carpeta, ignore_errors=True)
            except OSError:
                pass
    except OSError:
        pass


def recurso(nombre):
    """Ruta de un archivo que viaja con el programa (icono, modelos...), dentro o fuera del ejecutable."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / nombre


def cargar_config():
    """Lee config.json (ajustes del usuario). Si no existe o está dañado, devuelve {}."""
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {}


i18n.establecer(cargar_config().get("idioma"))
MODOS = {_("Etiquetas"): "etiqueta", _("Seudónimos"): "seudonimo", _("Tachado"): "tachado"}
TEMAS = {"System": _("Sistema"), "Light": _("Claro"), "Dark": _("Oscuro")}
IMAGENES = {"auto": _("Solo con datos"), "todas": _("Todas"), "no": _("No tocar")}
PERFIL_ETQ = {k: _(k) for k in list(PERFILES) + ["Personalizado"]}
TODOS_TIPOS = _("Todos los tipos")


def nombre_categoria(clave):
    """Nombre de una categoría de dato en el idioma de la interfaz."""
    return _(CATEGORIAS[clave][1])


def guardar_config(cfg):
    """Guarda los ajustes en config.json. Un fallo al escribir no debe cerrar el programa."""
    try:
        DATOS.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def reiniciar():
    """Vuelve a abrir el programa (tras cambiar el idioma)."""
    try:
        if getattr(sys, "frozen", False):
            subprocess.Popen([sys.executable])
        else:
            subprocess.Popen([sys.executable, "-m", "anonimizador.app"])
    except Exception:
        registrar_error()


def registrar_error():
    """Añade el error actual (con su traza) a anonimizador.log, en la carpeta de datos."""
    try:
        DATOS.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"\n--- {datetime.now():%Y-%m-%d %H:%M:%S}\n{traceback.format_exc()}")
    except Exception:
        pass


def guardar_clave(correspondencias, archivos):
    """Guarda la tabla de correspondencias en la subcarpeta «claves» de la carpeta de datos (fuera de la carpeta
    de los documentos)."""
    try:
        CLAVES.mkdir(parents=True, exist_ok=True)
        ruta = CLAVES / f"clave_{datetime.now():%Y%m%d_%H%M%S_%f}.json"
        ruta.write_text(json.dumps({"creado": datetime.now().isoformat(timespec="seconds"), "archivos": archivos,
                                    "correspondencias": correspondencias}, ensure_ascii=False, indent=2), encoding="utf-8")
        return ruta
    except Exception:
        registrar_error()
        return None


def abrir(ruta):
    """Abre un archivo o carpeta con el programa predeterminado del sistema."""
    ruta = str(ruta)
    if sys.platform.startswith("win"):
        os.startfile(ruta)  # noqa
    elif sys.platform == "darwin":
        subprocess.Popen(["open", ruta])
    else:
        subprocess.Popen(["xdg-open", ruta])


def _maximizar(ventana):
    """Maximiza una ventana: en Windows y macOS con el estado «zoomed», en Linux con el atributo «-zoomed»."""
    try:
        if plataforma.LINUX:
            ventana.attributes("-zoomed", True)
        else:
            ventana.state("zoomed")
    except tk.TclError:
        pass


def tam_legible(n):
    """Tamaño en bytes a texto legible («1.4 MB»)."""
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


def fuente(tam=13, peso="normal"):
    """Fuente de la interfaz (Segoe UI en Windows, la del sistema en macOS y Linux) con el tamaño y el grosor pedidos."""
    return ctk.CTkFont(family=plataforma.familia_letra(), size=tam, weight=peso)


def boton_secundario(master, **kw):
    """Botón sin relleno, con borde, para acciones secundarias."""
    return ctk.CTkButton(master, fg_color="transparent", border_width=1, border_color=BORDE,
                         text_color=TEXTO, hover_color=BORDE, **kw)


class Tarjeta(ctk.CTkFrame):
    """Marco blanco con borde redondeado y título opcional, el bloque básico de la ventana."""
    def __init__(self, master, titulo=None, **kw):
        super().__init__(master, fg_color=TARJETA, corner_radius=12, border_width=1, border_color=BORDE, **kw)
        if titulo:
            ctk.CTkLabel(self, text=titulo, font=fuente(14, "bold"), anchor="w").pack(fill="x", padx=16, pady=(14, 6))


class App:
    """Ventana principal del programa.

    Tiene tres pestañas: «Documentos» (paso 1 elegir archivos y ajustes, paso 2 revisar lo detectado,
    paso 3 resultado), «Texto rápido» y «Restaurar». El trabajo pesado (análisis, guardado, vista previa, carga
    de la IA, búsqueda de versiones) se hace en hilos aparte que dejan sus resultados en self.cola; la ventana
    los recoge cada 120 ms en _revisar_cola, porque tkinter solo se puede tocar desde el hilo principal.

    El flujo de documentos se hace en dos pasadas con el mismo Anonimizador: «analisis» procesa los archivos
    en una carpeta temporal para llenar la tabla de revisión, y «guardar» los vuelve a procesar con lo que el
    usuario dejó marcado y los escribe en su carpeta de destino.
    """
    def __init__(self):
        self.cfg = cargar_config()
        ctk.set_appearance_mode(self.cfg.get("tema", "System"))
        ctk.set_default_color_theme("blue")
        self.root = ctk.CTk()
        if HAY_DND:
            try:
                self.root.TkdndVersion = TkinterDnD._require(self.root)
            except Exception:
                pass
        self.root.title(_('{0} de documentos').format(APP))
        self.root.geometry("1100x800")
        self.root.minsize(960, 680)
        self.root.configure(fg_color=FONDO)
        try:
            if plataforma.WINDOWS:
                self.root.iconbitmap(str(recurso("icono.ico")))
            else:  # macOS y Linux no admiten .ico: se usa el PNG
                self._icono = tk.PhotoImage(file=str(recurso("icono.png")))
                self.root.iconphoto(True, self._icono)
        except Exception:
            pass

        self.archivos = []
        self.cola = queue.Queue()
        self.ia = None
        self.an = None
        self.temporal = None
        self.salidas = []
        self.clave = None
        self.carpeta_salida = self.cfg.get("carpeta_salida", "")
        self.marcados = {}
        self.avisos_analisis = []
        self.pares_finales = []

        self._cabecera()
        self.tabs = ctk.CTkTabview(self.root, fg_color="transparent", segmented_button_selected_color=PRIMARIO,
                                   segmented_button_selected_hover_color=PRIMARIO_HOVER, anchor="w")
        self.tabs.pack(fill="both", expand=True, padx=18, pady=(0, 4))
        self.tab_anon = self.tabs.add(_("  Documentos  "))
        self.tab_texto = self.tabs.add(_("  Texto rápido  "))
        self.tab_rest = self.tabs.add(_("  Restaurar respuesta de la IA  "))
        try:
            self.tabs._segmented_button.configure(font=fuente(13, "bold"))
        except Exception:
            pass

        self.contenedor = ctk.CTkFrame(self.tab_anon, fg_color="transparent")
        self.contenedor.pack(fill="both", expand=True)
        self._paso1()
        self._paso2()
        self._paso3()
        self._pestana_texto()
        self._pestana_restaurar()
        self._barra_estado()
        self.root.bind_all(f"<{TECLA_ATAJO}-o>", lambda e: self.elegir_archivos())
        self.root.bind_all(f"<{TECLA_ATAJO}-Return>", lambda e: self._accion_principal())
        self.mostrar(1)

        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.root.after(120, self._revisar_cola)
        threading.Thread(target=lambda: self.cola.put(("ia", crear_detector_nombres())), daemon=True).start()
        threading.Thread(target=limpiar_temporales_antiguos, daemon=True).start()
        if not self.cfg.get("bienvenida_vista"):
            self.root.after(600, self.bienvenida)
        self.root.after(3000, self._arranque_actualizaciones)

    # ================================================================ estructura
    def _cabecera(self):
        """Logotipo, título, menús de idioma y tema, y botones de ayuda y «Acerca de»."""
        cab = ctk.CTkFrame(self.root, fg_color="transparent")
        cab.pack(fill="x", padx=24, pady=(16, 4))
        try:
            from PIL import Image
            img = ctk.CTkImage(Image.open(recurso("icono.png")), size=(42, 42))
            ctk.CTkLabel(cab, image=img, text="").pack(side="left", padx=(0, 12))
        except Exception:
            registrar_error()
        textos = ctk.CTkFrame(cab, fg_color="transparent")
        ctk.CTkLabel(textos, text=_('Anonimizador de documentos'), font=fuente(22, "bold")).pack(anchor="w")
        ctk.CTkLabel(textos, text=_('Prepara PDF, Word y Excel para subirlos a la IA sin datos personales  ·  100 % local: tus documentos no salen del PC'),
                     font=fuente(12), text_color=TEXTO_SUAVE, wraplength=560, justify="left").pack(anchor="w")
        boton_secundario(cab, text=_('Acerca de'), width=90, command=self.acerca_de).pack(side="right")
        boton_secundario(cab, text=_('?  Ayuda'), width=80, command=self.bienvenida).pack(side="right", padx=(8, 0))
        tema = ctk.CTkOptionMenu(cab, values=list(TEMAS.values()), width=110, command=self.cambiar_tema)
        tema.set(TEMAS.get(self.cfg.get("tema", "System"), TEMAS["System"]))
        tema.pack(side="right", padx=8)
        idioma = ctk.CTkOptionMenu(cab, values=list(i18n.IDIOMAS.values()), width=100, command=self.cambiar_idioma)
        idioma.set(i18n.IDIOMAS[i18n.actual()])
        idioma.pack(side="right")
        textos.pack(side="left", fill="x", expand=True)  # al final, para que los menús de la derecha no se encojan

    def _barra_estado(self):
        """Barra inferior: mensaje de estado, barra de progreso y estado de la IA de nombres."""
        barra = ctk.CTkFrame(self.root, fg_color="transparent", height=28)
        barra.pack(fill="x", padx=24, pady=(0, 10))
        self.lbl_estado = ctk.CTkLabel(barra, text=_('Listo'), font=fuente(12), text_color=TEXTO_SUAVE, anchor="w")
        self.lbl_estado.pack(side="left")
        self.lbl_ia = ctk.CTkLabel(barra, text=_('Cargando IA local de nombres…'), font=fuente(12), text_color=TEXTO_SUAVE)
        self.lbl_ia.pack(side="right")
        self.barra = ctk.CTkProgressBar(barra, width=220, progress_color=PRIMARIO)
        self.barra.set(0)

    def mostrar(self, paso):
        """Muestra el paso 1, 2 o 3 de la pestaña «Documentos»."""
        for p in (self.p1, self.p2, self.p3):
            p.pack_forget()
        {1: self.p1, 2: self.p2, 3: self.p3}[paso].pack(fill="both", expand=True)

    def estado(self, texto, progreso=None):
        """Cambia el mensaje de la barra de estado y, si se indica, el progreso (0 a 1)."""
        self.lbl_estado.configure(text=texto)
        if progreso is None:
            self.barra.pack_forget()
        else:
            self.barra.pack(side="left", padx=12)
            self.barra.set(progreso)

    # ================================================================ paso 1
    def _paso1(self):
        """Paso 1: zona para soltar archivos, lista de archivos, carpeta de destino y todos los ajustes."""
        self.p1 = ctk.CTkFrame(self.contenedor, fg_color="transparent")
        self.p1.grid_columnconfigure(0, weight=1, uniform="c")
        self.p1.grid_columnconfigure(1, weight=1, uniform="c")
        self.p1.grid_rowconfigure(0, weight=1)

        izq = Tarjeta(self.p1, _("1. Elige los documentos"))
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.zona = ctk.CTkFrame(izq, fg_color=("#eff6ff", "#172554"), corner_radius=12, border_width=2,
                                 border_color=("#93c5fd", "#1e40af"), height=150, cursor="hand2")
        self.zona.pack(fill="x", padx=16, pady=(0, 10))
        self.zona.pack_propagate(False)
        ctk.CTkLabel(self.zona, text="⇪", font=fuente(34), text_color=PRIMARIO).pack(pady=(18, 0))
        ctk.CTkLabel(self.zona, text=_('Arrastra aquí archivos o carpetas') if HAY_DND else _('Haz clic para elegir archivos'),
                     font=fuente(15, "bold")).pack()
        ctk.CTkLabel(self.zona, text=_('o haz clic para buscarlos  ·  PDF, Word, Excel, PowerPoint, correos y más'),
                     font=fuente(12), text_color=TEXTO_SUAVE).pack()
        widgets = [self.zona] + list(self.zona.winfo_children())
        for w in list(widgets):
            widgets += list(w.winfo_children())
        for w in widgets:
            w.bind("<Button-1>", lambda e: self.elegir_archivos())
            if HAY_DND:
                try:
                    w.drop_target_register(DND_FILES)
                    w.dnd_bind("<<Drop>>", self._soltar)
                except Exception:
                    pass

        cab = ctk.CTkFrame(izq, fg_color="transparent")
        cab.pack(fill="x", padx=16)
        self.lbl_num = ctk.CTkLabel(cab, text="", font=fuente(12), text_color=TEXTO_SUAVE)
        self.lbl_num.pack(side="left")
        ctk.CTkButton(cab, text=_('Vaciar lista'), width=90, height=26, fg_color="transparent", text_color=TEXTO_SUAVE,
                      hover_color=BORDE, command=self.vaciar).pack(side="right")
        self.lista = ctk.CTkScrollableFrame(izq, fg_color="transparent")
        self.lista.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self._actualizar_num()

        salida = ctk.CTkFrame(izq, fg_color="transparent")
        salida.pack(fill="x", padx=16, pady=(0, 14))
        ctk.CTkLabel(salida, text=_('Guardar en:'), font=fuente(12)).pack(side="left")
        self.lbl_salida = ctk.CTkLabel(salida, text="", font=fuente(12), text_color=TEXTO_SUAVE, anchor="w")
        self.lbl_salida.pack(side="left", padx=6, fill="x", expand=True)
        ctk.CTkButton(salida, text=_('Cambiar…'), width=80, height=26, command=self.elegir_salida).pack(side="right")
        self._actualizar_salida()

        marco_der = Tarjeta(self.p1, _("2. Qué quieres ocultar"))
        marco_der.grid(row=0, column=1, sticky="nsew")
        der = ctk.CTkScrollableFrame(marco_der, fg_color="transparent")
        der.pack(fill="both", expand=True, padx=(0, 4), pady=(0, 8))
        fila_perfil = ctk.CTkFrame(der, fg_color="transparent")
        fila_perfil.pack(fill="x", padx=10, pady=(0, 6))
        ctk.CTkLabel(fila_perfil, text=_('Perfil:'), font=fuente(12, "bold")).pack(side="left")
        self.perfil = ctk.CTkSegmentedButton(fila_perfil, values=list(PERFIL_ETQ.values()), font=fuente(12),
                                             selected_color=PRIMARIO, command=self.aplicar_perfil)
        self.perfil.set(PERFIL_ETQ.get(self.cfg.get("perfil", "General"), PERFIL_ETQ["General"]))
        self.perfil.pack(side="left", padx=8, fill="x", expand=True)
        cajas = ctk.CTkFrame(der, fg_color="transparent")
        cajas.pack(fill="x", padx=10)
        guardadas = self.cfg.get("categorias", {})
        self.vars = {}
        generales = [k for k in CATEGORIAS if k not in SECTOR]
        sectoriales = [k for k in CATEGORIAS if k in SECTOR]
        fila = 0
        for grupo, claves in (("", generales), (_("Datos de sector"), sectoriales)):
            if grupo:
                ctk.CTkLabel(cajas, text=grupo, font=fuente(11, "bold"), text_color=TEXTO_SUAVE).grid(
                    row=fila, column=0, columnspan=2, sticky="w", pady=(8, 0))
                fila += 1
            for i, clave in enumerate(claves):
                desc, defecto = nombre_categoria(clave), CATEGORIAS[clave][2]
                v = tk.BooleanVar(value=guardadas.get(clave, defecto))
                self.vars[clave] = v
                ctk.CTkCheckBox(cajas, text=desc, variable=v,
                                font=fuente(12), checkbox_width=18, checkbox_height=18,
                                command=lambda: self.perfil.set(PERFIL_ETQ["Personalizado"])
                                ).grid(row=fila + i // 2, column=i % 2, sticky="w", padx=(0, 10), pady=2)
            fila += (len(claves) + 1) // 2

        self.var_ia = tk.BooleanVar(value=self.cfg.get("usar_ia", True))
        self.sw_ia = ctk.CTkSwitch(der, text=_('IA local para nombres (más precisa)'), variable=self.var_ia,
                                   font=fuente(12), state="disabled")
        self.sw_ia.pack(anchor="w", padx=10, pady=(10, 2))

        ctk.CTkLabel(der, text=_('Cómo sustituir los datos'), font=fuente(12, "bold"), anchor="w").pack(fill="x", padx=10, pady=(10, 2))
        self.modo = ctk.CTkSegmentedButton(der, values=list(MODOS), selected_color=PRIMARIO, font=fuente(12))
        self.modo.set(next((k for k, v in MODOS.items() if v == self.cfg.get("modo")), _("Etiquetas")))
        self.modo.pack(fill="x", padx=10)
        ctk.CTkLabel(der, text=_('Etiquetas: [PERSONA_1]. Seudónimos: datos inventados y realistas (Lucía Romero, un DNI falso…). Con ambos la IA entiende quién es quién y luego recuperas los datos reales. Tachado: ████, sin vuelta atrás.'),
                     font=fuente(11), text_color=TEXTO_SUAVE, wraplength=340, justify="left", anchor="w"
                     ).pack(fill="x", padx=10, pady=(2, 0))

        ctk.CTkLabel(der, text=_('Fotos, firmas e imágenes'), font=fuente(12, "bold"), anchor="w").pack(fill="x", padx=10, pady=(10, 2))
        self.img_modo = ctk.CTkSegmentedButton(der, values=list(IMAGENES.values()),
                                               selected_color=PRIMARIO, font=fuente(12))
        self.img_modo.set(IMAGENES.get(self.cfg.get("imagenes", "auto"), IMAGENES["auto"]))
        self.img_modo.pack(fill="x", padx=10)
        ctk.CTkLabel(der, text=_('«Solo con datos» tapa las fotos con caras, las firmas y las imágenes con texto personal (p. ej. un DNI escaneado).'), font=fuente(11), text_color=TEXTO_SUAVE, wraplength=340,
                     justify="left", anchor="w").pack(fill="x", padx=10, pady=(2, 0))
        self.var_ocr = tk.BooleanVar(value=self.cfg.get("ocr", True))
        ctk.CTkSwitch(der, text=_('Leer PDF escaneados con OCR local'), variable=self.var_ocr, font=fuente(12)
                      ).pack(anchor="w", padx=10, pady=(8, 2))
        self.var_limpiar = tk.BooleanVar(value=self.cfg.get("limpiar", True))
        ctk.CTkSwitch(der, text=_('Eliminar datos ocultos (comentarios, cambios, hojas y texto ocultos)'),
                      variable=self.var_limpiar, font=fuente(12)).pack(anchor="w", padx=10, pady=2)
        self.var_comprobar = tk.BooleanVar(value=self.cfg.get("comprobar", True))
        ctk.CTkSwitch(der, text=_('Comprobación final antes de dar por terminado'), variable=self.var_comprobar,
                      font=fuente(12)).pack(anchor="w", padx=10, pady=2)
        self.var_informe = tk.BooleanVar(value=self.cfg.get("informe", True))
        ctk.CTkSwitch(der, text=_('Crear informe de anonimización en PDF (RGPD)'), variable=self.var_informe, font=fuente(12)
                      ).pack(anchor="w", padx=10, pady=2)

        ctk.CTkLabel(der, text=_('Mis listas (se recuerdan entre usos). Una por línea o separadas por comas.'),
                     font=fuente(11), text_color=TEXTO_SUAVE, anchor="w").pack(fill="x", padx=10, pady=(10, 0))
        ctk.CTkLabel(der, text=_('Ocultar siempre'), font=fuente(12, "bold"), anchor="w").pack(fill="x", padx=10, pady=(4, 2))
        self.txt_pers = ctk.CTkTextbox(der, height=70, font=fuente(12), border_width=1, border_color=BORDE)
        self.txt_pers.insert("1.0", self.cfg.get("personalizadas", ""))
        self.txt_pers.pack(fill="x", padx=10)
        ctk.CTkLabel(der, text=_('No ocultar nunca  (p. ej. Madrid, Banco Santander, tu empresa)'), font=fuente(12, "bold"),
                     anchor="w").pack(fill="x", padx=10, pady=(8, 2))
        self.txt_excl = ctk.CTkTextbox(der, height=70, font=fuente(12), border_width=1, border_color=BORDE)
        self.txt_excl.insert("1.0", self.cfg.get("excluidas", ""))
        self.txt_excl.pack(fill="x", padx=10, pady=(0, 14))

        pie = ctk.CTkFrame(self.p1, fg_color="transparent")
        pie.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.btn_analizar = ctk.CTkButton(pie, text=_('Analizar documentos  →'), height=46, font=fuente(15, "bold"),
                                          fg_color=PRIMARIO, hover_color=PRIMARIO_HOVER, command=self.analizar)
        self.btn_analizar.pack(side="right")
        ctk.CTkLabel(pie, text=_('Podrás revisar todo lo detectado antes de guardar.'), font=fuente(12),
                     text_color=TEXTO_SUAVE).pack(side="right", padx=14)

    def _fila_archivo(self, ruta: Path, contenedor=None, boton=True):
        """Una fila de la lista de archivos (tipo, nombre, tamaño y botón para quitar o abrir)."""
        fila = ctk.CTkFrame(contenedor or self.lista, fg_color=("#f8fafc", "#273244"), corner_radius=8)
        fila.pack(fill="x", pady=3, padx=4)
        ext = ruta.suffix.lower()
        ctk.CTkLabel(fila, text=ext[1:].upper(), width=48, height=24, corner_radius=6, fg_color=COLOR_EXT.get(ext, "#6b7280"),
                     text_color="white", font=fuente(11, "bold")).pack(side="left", padx=8, pady=6)
        try:
            tam = tam_legible(ruta.stat().st_size)
        except OSError:
            tam = ""
        ctk.CTkLabel(fila, text=ruta.name, font=fuente(12), anchor="w").pack(side="left", fill="x", expand=True)
        if boton:
            ctk.CTkButton(fila, text="✕", width=28, height=24, fg_color="transparent", text_color=TEXTO_SUAVE,
                          hover_color=("#fee2e2", "#7f1d1d"), command=lambda: self.quitar(ruta, fila)).pack(side="right", padx=6)
        else:
            ctk.CTkButton(fila, text=_('Abrir'), width=70, height=26, command=lambda: abrir(ruta)).pack(side="right", padx=8)
        ctk.CTkLabel(fila, text=tam, font=fuente(11), text_color=TEXTO_SUAVE).pack(side="right", padx=8)

    def _actualizar_num(self):
        """Actualiza el texto con el número de archivos de la lista."""
        n = len(self.archivos)
        self.lbl_num.configure(text=_('Todavía no has añadido archivos') if n == 0 else
                               _('{0} archivo{1} en la lista').format(n, 's' if n != 1 else ''))

    def _actualizar_salida(self):
        """Muestra la carpeta de destino elegida."""
        self.lbl_salida.configure(text=self.carpeta_salida or _("carpeta «Anonimizados» junto a cada archivo"))

    # ================================================================ paso 2
    def _paso2(self):
        """Paso 2: tabla de revisión con filtros, búsqueda, añadir datos a mano y las listas recordadas."""
        self.p2 = ctk.CTkFrame(self.contenedor, fg_color="transparent")
        t = Tarjeta(self.p2)
        t.pack(fill="both", expand=True)
        cab = ctk.CTkFrame(t, fg_color="transparent")
        cab.pack(fill="x", padx=16, pady=(14, 4))
        ctk.CTkLabel(cab, text=_('3. Revisa lo que se va a ocultar'), font=fuente(16, "bold")).pack(anchor="w")
        self.lbl_resumen = ctk.CTkLabel(cab, text="", font=fuente(12), text_color=TEXTO_SUAVE, anchor="w", justify="left")
        self.lbl_resumen.pack(anchor="w")

        filtros = ctk.CTkFrame(t, fg_color="transparent")
        filtros.pack(fill="x", padx=16, pady=6)
        self.ent_buscar = ctk.CTkEntry(filtros, placeholder_text=_('Buscar…'), width=200, font=fuente(12))
        self.ent_buscar.pack(side="left")
        self.ent_buscar.bind("<KeyRelease>", lambda e: self._rellenar_tabla())
        self.filtro_tipo = ctk.CTkOptionMenu(filtros, values=[TODOS_TIPOS], width=180,
                                             command=lambda _valor: self._rellenar_tabla())
        self.filtro_tipo.pack(side="left", padx=8)
        ctk.CTkButton(filtros, text=_('Marcar todo'), width=100, command=lambda: self._marcar_todo(True)).pack(side="left", padx=(8, 4))
        boton_secundario(filtros, text=_('Desmarcar todo'), width=110, command=lambda: self._marcar_todo(False)).pack(side="left")
        self.ent_anadir = ctk.CTkEntry(filtros, placeholder_text=_('¿Falta algo? Escribe el dato…'), width=220, font=fuente(12))
        self.ent_anadir.pack(side="right")
        self.ent_anadir.bind("<Return>", lambda e: self.anadir_dato())
        ctk.CTkButton(filtros, text=_('+ Añadir'), width=80, command=self.anadir_dato).pack(side="right", padx=6)

        marco = ctk.CTkFrame(t, fg_color="transparent")
        marco.pack(fill="both", expand=True, padx=16, pady=(4, 8))
        cols = ("ok", "tipo", "dato", "sust", "veces", "archivos")
        self.tabla = ttk.Treeview(marco, columns=cols, show="headings", style="Rev.Treeview", selectmode="extended")
        for c, txt, ancho, st in (("ok", _("Ocultar"), 70, False), ("tipo", _("Tipo"), 185, False), ("dato", _("Dato detectado"), 300, True),
                                  ("sust", _("Se sustituye por"), 150, False), ("veces", _("Veces"), 60, False),
                                  ("archivos", _("Archivo(s)"), 220, True)):
            self.tabla.heading(c, text=txt)
            self.tabla.column(c, width=ancho, stretch=st, anchor="center" if c in ("ok", "veces") else "w")
        sb = ctk.CTkScrollbar(marco, command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=sb.set)
        self.tabla.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tabla.bind("<Button-1>", self._clic_tabla)
        self.tabla.bind("<space>", self._espacio_tabla)
        self.tabla.bind("<<TreeviewSelect>>", self._mostrar_contexto)
        self.tabla.bind("<Button-3>", self._menu_tabla)
        if plataforma.MAC:  # en macOS el clic derecho es el botón 2, o Control + clic
            self.tabla.bind("<Button-2>", self._menu_tabla)
            self.tabla.bind("<Control-Button-1>", self._menu_tabla)
        self.tabla.bind(f"<{TECLA_ATAJO}-a>", lambda e: (self.tabla.selection_set(self.tabla.get_children()), "break")[1])
        self._estilo_tabla()
        listas = ctk.CTkFrame(t, fg_color="transparent")
        listas.pack(fill="x", padx=16, pady=(0, 6))
        ctk.CTkLabel(listas, text=_('Con lo seleccionado:'), font=fuente(12, "bold")).pack(side="left")
        boton_secundario(listas, text=_('🚫  No ocultar nunca'), width=150,
                         command=lambda: self._recordar_seleccion(False)).pack(side="left", padx=(8, 4))
        boton_secundario(listas, text=_('🔒  Ocultar siempre'), width=150,
                         command=lambda: self._recordar_seleccion(True)).pack(side="left", padx=4)
        ctk.CTkLabel(listas, text=_('Se guarda en tus listas y se aplica la próxima vez sin tener que revisarlo.'),
                     font=fuente(11), text_color=TEXTO_SUAVE).pack(side="left", padx=8)
        self.lbl_contexto = ctk.CTkLabel(t, text=_('Selecciona una fila para ver dónde aparece el dato.'), font=fuente(12),
                                         fg_color=("#f8fafc", "#273244"), corner_radius=8, anchor="w", justify="left",
                                         wraplength=980, text_color=TEXTO)
        self.lbl_contexto.pack(fill="x", padx=16, pady=(0, 6), ipady=8, ipadx=8)
        ctk.CTkLabel(t, text=_('Haz clic en una fila para marcarla o desmarcarla (o usa la barra espaciadora). Lo desmarcado se deja tal cual en el documento. Ctrl/Mayús + clic o clic derecho: varias filas y más opciones.'),
                     font=fuente(11), text_color=TEXTO_SUAVE).pack(anchor="w", padx=16, pady=(0, 12))

        pie = ctk.CTkFrame(self.p2, fg_color="transparent")
        pie.pack(fill="x", pady=(12, 0))
        boton_secundario(pie, text=_('←  Volver'), height=46, width=120, font=fuente(14), command=self.volver).pack(side="left")
        boton_secundario(pie, text=_('👁  Vista previa antes / después'), height=46, width=250, font=fuente(14),
                         command=self.vista_previa_revision).pack(side="left", padx=10)
        self.btn_guardar = ctk.CTkButton(pie, text=_('Guardar documentos anonimizados  ✓'), height=46, font=fuente(15, "bold"),
                                         fg_color=VERDE, hover_color=("#15803d", "#16a34a"), command=self.guardar)
        self.btn_guardar.pack(side="right")

    def _estilo_tabla(self):
        """Colores de la tabla de revisión según el tema claro u oscuro."""
        oscuro = ctk.get_appearance_mode() == "Dark"
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        fondo, texto, cab, sel = ("#1f2937", "#e5e7eb", "#374151", "#1e3a8a") if oscuro else ("#ffffff", "#111827", "#f1f5f9", "#dbeafe")
        st.configure("Rev.Treeview", background=fondo, fieldbackground=fondo, foreground=texto, rowheight=30,
                     font=(plataforma.familia_letra(), 10), borderwidth=0)
        st.configure("Rev.Treeview.Heading", background=cab, foreground=texto, font=(plataforma.familia_letra(), 10, "bold"),
                     relief="flat", padding=6)
        st.map("Rev.Treeview", background=[("selected", sel)], foreground=[("selected", texto)])
        self.tabla.tag_configure("par", background="#243040" if oscuro else "#f8fafc")
        self.tabla.tag_configure("off", foreground="#9ca3af")

    # ================================================================ paso 3
    def _paso3(self):
        """Paso 3: resultado, aviso de la comprobación final y botones para copiar, comparar y abrir."""
        self.p3 = ctk.CTkFrame(self.contenedor, fg_color="transparent")
        t = Tarjeta(self.p3)
        t.pack(fill="both", expand=True)
        ctk.CTkLabel(t, text="✓", font=fuente(56, "bold"), text_color=VERDE).pack(pady=(22, 0))
        ctk.CTkLabel(t, text=_('Documentos anonimizados'), font=fuente(20, "bold")).pack()
        self.lbl_fin = ctk.CTkLabel(t, text="", font=fuente(13), text_color=TEXTO_SUAVE, justify="center")
        self.lbl_fin.pack(pady=(4, 10))
        self.lista_fin = ctk.CTkScrollableFrame(t, fg_color="transparent", height=170)
        self.lista_fin.pack(fill="both", expand=True, padx=60)
        self.marco_comprob = ctk.CTkFrame(t, corner_radius=8, fg_color="transparent")
        self.aviso_clave = ctk.CTkLabel(t, text="", font=fuente(12), corner_radius=8, fg_color=("#fef3c7", "#422006"),
                                        text_color=("#92400e", "#fcd34d"), justify="left", wraplength=820)
        self.lbl_avisos = ctk.CTkLabel(t, text="", font=fuente(12), text_color=("#b45309", "#fbbf24"), justify="left",
                                       wraplength=820)
        bots = ctk.CTkFrame(t, fg_color="transparent")
        # botones y avisos abajo, empaquetados antes que la lista: si falta sitio, se encoge la lista
        bots.pack(side="bottom", pady=(10, 22), before=self.lista_fin._parent_frame)
        self.lbl_avisos.pack(side="bottom", padx=60, pady=(8, 0), before=self.lista_fin._parent_frame)
        ctk.CTkButton(bots, text=_('📋  Copiar texto para la IA'), height=42, width=230, font=fuente(14, "bold"), fg_color=VERDE,
                      hover_color=("#15803d", "#16a34a"), command=self.copiar_para_ia).pack(side="left", padx=6)
        boton_secundario(bots, text=_('👁  Comparar'), height=42, width=130, font=fuente(14),
                         command=lambda: self.ventana_previa(self.pares_finales)).pack(side="left", padx=6)
        boton_secundario(bots, text=_('Ver informe'), height=42, width=130, font=fuente(14),
                         command=lambda: getattr(self, "informe", None) and abrir(self.informe)).pack(side="left", padx=6)
        ctk.CTkButton(bots, text=_('Abrir carpeta'), height=42, width=150, font=fuente(14, "bold"), fg_color=PRIMARIO,
                      hover_color=PRIMARIO_HOVER, command=lambda: self.salidas and abrir(self.salidas[0].parent)).pack(side="left", padx=6)
        boton_secundario(bots, text=_('Anonimizar otros archivos'), height=42, width=210, font=fuente(14),
                         command=self.nuevo).pack(side="left", padx=6)

    # ================================================================ vista previa antes / después
    def vista_previa_revision(self):
        """Genera (con las marcas actuales de la revisión) una copia temporal para comparar."""
        if not self.an or not self.archivos:
            return
        self._aplicar_marcas()
        self.ventana_previa([(r, None) for r in self.archivos])

    ZOOMS = (0.5, 0.67, 0.8, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0)

    def ventana_previa(self, pares):
        if not pares:
            return
        v = ctk.CTkToplevel(self.root)
        v.title(_('Vista previa: antes y después'))
        # Ventana grande y maximizable (sin transient, que en Windows quita el botón de maximizar).
        sw, sh = v.winfo_screenwidth(), v.winfo_screenheight()
        v.geometry(f"{int(sw * 0.94)}x{int(sh * 0.88)}+{int(sw * 0.03)}+{int(sh * 0.03)}")
        v.minsize(800, 520)
        v.after(150, lambda: v.winfo_exists() and _maximizar(v))
        v.after(200, v.lift)
        v.focus_set()
        self.previa = {"ventana": v, "pares": list(pares), "pagina": 0, "imgs": [], "zoom": 1.0, "modo": None}
        barra = ctk.CTkFrame(v, fg_color="transparent")
        barra.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(barra, text=_('Archivo:'), font=fuente(13, "bold")).pack(side="left")
        nombres = [o.name for o, _s in pares]
        self.previa["menu"] = ctk.CTkOptionMenu(barra, values=nombres, width=360, height=34, dynamic_resizing=False,
                                                font=fuente(13), command=lambda n: self._cargar_previa(nombres.index(n)))
        self.previa["menu"].pack(side="left", padx=8)
        # Zoom
        ctk.CTkLabel(barra, text=_('Zoom:'), font=fuente(13, "bold")).pack(side="left", padx=(18, 4))
        ctk.CTkButton(barra, text="−", width=38, height=34, font=fuente(16, "bold"),
                      command=lambda: self._zoom_previa(-1)).pack(side="left")
        self.previa["lbl_zoom"] = ctk.CTkLabel(barra, text="100 %", width=64, font=fuente(13))
        self.previa["lbl_zoom"].pack(side="left", padx=4)
        ctk.CTkButton(barra, text="+", width=38, height=34, font=fuente(16, "bold"),
                      command=lambda: self._zoom_previa(1)).pack(side="left")
        boton_secundario(barra, text=_('Ajustar al ancho'), width=130, height=34, font=fuente(13),
                         command=lambda: self._zoom_previa(0)).pack(side="left", padx=8)
        # Páginas
        ctk.CTkButton(barra, text="▶", width=38, height=34, command=lambda: self._pagina_previa(1)).pack(side="right")
        self.previa["lbl_pag"] = ctk.CTkLabel(barra, text="", font=fuente(13))
        self.previa["lbl_pag"].pack(side="right", padx=8)
        ctk.CTkButton(barra, text="◀", width=38, height=34, command=lambda: self._pagina_previa(-1)).pack(side="right")
        cuerpo = ctk.CTkFrame(v, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        cuerpo.grid_columnconfigure((0, 1), weight=1, uniform="p")
        cuerpo.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(cuerpo, text=_('ANTES  ·  original'), font=fuente(14, "bold"), text_color=("#b91c1c", "#f87171")
                     ).grid(row=0, column=0, sticky="w", pady=(0, 4))
        ctk.CTkLabel(cuerpo, text=_('DESPUÉS  ·  anonimizado'), font=fuente(14, "bold"), text_color=VERDE
                     ).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 4))
        self.previa["izq"] = ctk.CTkFrame(cuerpo, fg_color=TARJETA, corner_radius=10, border_width=1, border_color=BORDE)
        self.previa["der"] = ctk.CTkFrame(cuerpo, fg_color=TARJETA, corner_radius=10, border_width=1, border_color=BORDE)
        self.previa["izq"].grid(row=1, column=0, sticky="nsew")
        self.previa["der"].grid(row=1, column=1, sticky="nsew", padx=(10, 0))
        self.previa["nota"] = ctk.CTkLabel(v, text="", font=fuente(12), text_color=TEXTO_SUAVE, anchor="w")
        self.previa["nota"].pack(fill="x", padx=16, pady=(0, 10))
        v.bind("<Left>", lambda e: self._pagina_previa(-1))
        v.bind("<Right>", lambda e: self._pagina_previa(1))
        v.bind("<Prior>", lambda e: self._pagina_previa(-1))
        v.bind("<Next>", lambda e: self._pagina_previa(1))
        for tecla in (f"<{TECLA_ATAJO}-plus>", f"<{TECLA_ATAJO}-equal>", f"<{TECLA_ATAJO}-KP_Add>"):
            v.bind(tecla, lambda e: self._zoom_previa(1))
        for tecla in (f"<{TECLA_ATAJO}-minus>", f"<{TECLA_ATAJO}-KP_Subtract>"):
            v.bind(tecla, lambda e: self._zoom_previa(-1))
        v.bind(f"<{TECLA_ATAJO}-0>", lambda e: self._zoom_previa(0))
        v.bind("<Escape>", lambda e: v.destroy())
        self._cargar_previa(0)

    def _zoom_previa(self, paso):
        """paso: +1 / -1 para acercar o alejar, 0 para volver a «ajustar al ancho» (100 %)."""
        pv = getattr(self, "previa", None)
        if not pv or not pv["ventana"].winfo_exists():
            return
        z = pv["zoom"]
        if paso == 0:
            z = 1.0
        elif paso > 0:
            z = next((n for n in self.ZOOMS if n > z + 1e-6), self.ZOOMS[-1])
        else:
            z = next((n for n in reversed(self.ZOOMS) if n < z - 1e-6), self.ZOOMS[0])
        pv["zoom"] = z
        pv["lbl_zoom"].configure(text=f"{round(z * 100)} %")
        if pv["modo"] == "pdf":
            self._dibujar_pdf()
        elif pv["modo"] == "texto":
            for c in pv.get("cajas", {}).values():
                c.configure(font=fuente(max(8, round(14 * z))))

    def _rueda_previa(self, e, horizontal=False):
        pv = getattr(self, "previa", None)
        if not pv or pv["modo"] != "pdf":
            return
        if getattr(e, "num", None) == 4:
            pasos = -1
        elif getattr(e, "num", None) == 5:
            pasos = 1
        else:
            pasos = -1 if e.delta > 0 else 1
        if e.state & MASCARA_ATAJO:  # Ctrl (⌘ en macOS) + rueda = zoom
            self._zoom_previa(-pasos)
            return "break"
        for c in pv.get("lienzos", ()):
            (c.xview_scroll if horizontal or e.state & 0x0001 else c.yview_scroll)(pasos * 3, "units")
        return "break"

    def _cargar_previa(self, indice):
        pv = self.previa
        pv["indice"], pv["pagina"], pv["modo"] = indice, 0, None
        original, anon = pv["pares"][indice]
        pv["menu"].set(original.name)
        for lado in ("izq", "der"):
            for w in pv[lado].winfo_children():
                w.destroy()
        ctk.CTkLabel(pv["der"], text=_('Generando vista previa…'), font=fuente(14), text_color=TEXTO_SUAVE).pack(expand=True)
        if anon is not None and Path(anon).exists():
            self._mostrar_previa(indice, original, anon)
            return

        if self.temporal is None:  # así también se borra al cerrar
            self.temporal = Path(tempfile.mkdtemp(prefix=PREFIJO_TEMPORAL))
        temporal = self.temporal

        def trabajo():
            try:
                an = copy.copy(self.an)
                an.estadisticas, an.ocurrencias, an.archivos_de, an.avisos_info = {}, {}, {}, []
                destino = temporal / "previa" / str(indice)
                salida, _avisos = anonimizar_archivo(original, destino, an)
                self.cola.put(("previa", (indice, original, salida)))
            except Exception as e:
                registrar_error()
                self.cola.put(("previa", (indice, original, e)))
        threading.Thread(target=trabajo, daemon=True).start()

    def _mostrar_previa(self, indice, original, anon):
        """Muestra en la ventana de vista previa el archivo ya procesado (o el error)."""
        pv = getattr(self, "previa", None)
        if not pv or not pv["ventana"].winfo_exists() or pv.get("indice") != indice:
            return
        if isinstance(anon, Exception):
            for w in pv["der"].winfo_children():
                w.destroy()
            ctk.CTkLabel(pv["der"], text=_('No se pudo generar la vista previa:\n{0}').format(anon), font=fuente(13)).pack(expand=True)
            return
        pv["pares"][indice] = (original, anon)
        pv["actual"] = (Path(original), Path(anon))
        if Path(original).suffix.lower() == ".pdf":
            import fitz
            with fitz.open(original) as d:
                pv["n_paginas"] = len(d)
            pv["nota"].configure(text=_('Las zonas grises son los datos eliminados. Rueda del ratón: desplazar las dos páginas a la vez. Ctrl + rueda o Ctrl +/−: zoom. ◀ ▶ o las flechas: cambiar de página.'))
            self._preparar_lienzos()
            self._dibujar_pdf()
        else:
            pv["n_paginas"] = 1
            pv["lbl_pag"].configure(text="")
            pv["nota"].configure(text=_('Vista como texto: en rojo los datos originales y en verde su sustitución. Ctrl +/− para cambiar el tamaño de la letra. Las imágenes tapadas se ven al abrir el archivo.'))
            self._dibujar_texto()

    def _preparar_lienzos(self):
        """Dos lienzos con barras de desplazamiento sincronizadas (antes y después a la vez)."""
        pv = self.previa
        oscuro = ctk.get_appearance_mode() == "Dark"
        lienzos, barras_v, barras_h = [], [], []
        for lado in ("izq", "der"):
            marco = pv[lado]
            for w in marco.winfo_children():
                w.destroy()
            marco.grid_rowconfigure(0, weight=1)
            marco.grid_columnconfigure(0, weight=1)
            c = tk.Canvas(marco, highlightthickness=0, bd=0, bg="#374151" if oscuro else "#e2e8f0")
            c.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=(6, 0))
            bv = ctk.CTkScrollbar(marco, orientation="vertical")
            bv.grid(row=0, column=1, sticky="ns", pady=(6, 0))
            bh = ctk.CTkScrollbar(marco, orientation="horizontal")
            bh.grid(row=1, column=0, sticky="ew", padx=(6, 0), pady=(0, 4))
            lienzos.append(c), barras_v.append(bv), barras_h.append(bh)

        def yview(*a):
            for c in lienzos:
                c.yview(*a)

        def xview(*a):
            for c in lienzos:
                c.xview(*a)

        for c, bv, bh in zip(lienzos, barras_v, barras_h):
            bv.configure(command=yview)
            bh.configure(command=xview)
            c.configure(yscrollcommand=lambda *a: [b.set(*a) for b in barras_v],
                        xscrollcommand=lambda *a: [b.set(*a) for b in barras_h])
            c.bind("<MouseWheel>", self._rueda_previa)
            c.bind("<Shift-MouseWheel>", lambda e: self._rueda_previa(e, horizontal=True))
            c.bind(f"<{TECLA_ATAJO}-MouseWheel>", self._rueda_previa)
            c.bind("<Button-4>", self._rueda_previa)
            c.bind("<Button-5>", self._rueda_previa)
            c.bind("<Configure>", self._redimensionar_previa)
        pv["lienzos"], pv["modo"], pv["ancho_dibujado"] = lienzos, "pdf", None

    def _redimensionar_previa(self, _e=None):
        pv = getattr(self, "previa", None)
        if not pv or pv["modo"] != "pdf":
            return
        if pv.get("tarea_redim"):
            pv["ventana"].after_cancel(pv["tarea_redim"])
        pv["tarea_redim"] = pv["ventana"].after(150, self._dibujar_pdf_si_cambia)

    def _dibujar_pdf_si_cambia(self):
        pv = self.previa
        pv["tarea_redim"] = None
        if pv["modo"] == "pdf" and pv["lienzos"][0].winfo_width() != pv.get("ancho_dibujado"):
            self._dibujar_pdf(conservar_posicion=True)

    def _pagina_previa(self, delta):
        pv = getattr(self, "previa", None)
        if not pv or "actual" not in pv or pv.get("n_paginas", 1) <= 1:
            return
        nueva = max(0, min(pv["n_paginas"] - 1, pv["pagina"] + delta))
        if nueva != pv["pagina"]:
            pv["pagina"] = nueva
            self._dibujar_pdf()

    def _dibujar_pdf(self, conservar_posicion=False):
        """Dibuja la página actual del original y del anonimizado, una al lado de otra."""
        import fitz
        from PIL import Image, ImageTk
        pv = self.previa
        pv["lbl_pag"].configure(text=_('Página {0} de {1}').format(pv['pagina'] + 1, pv['n_paginas']))
        pv["ventana"].update_idletasks()
        lienzos = pv["lienzos"]
        pos = lienzos[0].yview()[0] if conservar_posicion else 0.0
        ancho = max(200, lienzos[0].winfo_width())
        pv["ancho_dibujado"] = ancho
        imgs = []
        for c, ruta in zip(lienzos, pv["actual"]):
            c.delete("all")
            try:
                with fitz.open(ruta) as d:
                    if pv["pagina"] >= len(d):
                        continue
                    p = d[pv["pagina"]]
                    # 100 % = la página ocupa todo el ancho del panel (en píxeles reales: nítido en pantallas 4K).
                    escala = (ancho - 16) / p.rect.width * pv["zoom"]
                    escala = min(escala, 8000 / max(p.rect.width, p.rect.height))
                    pix = p.get_pixmap(matrix=fitz.Matrix(escala, escala), alpha=False)
                    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                foto = ImageTk.PhotoImage(img, master=c)
                imgs.append(foto)
                x = max(8, (ancho - pix.width) // 2)
                c.create_image(x, 8, image=foto, anchor="nw")
                c.configure(scrollregion=(0, 0, max(ancho, pix.width + 16), pix.height + 16))
            except Exception as e:
                c.create_text(ancho // 2, 40, text=_('No se puede mostrar: {0}').format(e), width=ancho - 20)
        pv["imgs"] = imgs
        for c in lienzos:
            c.yview_moveto(pos)
            if not conservar_posicion:
                c.xview_moveto(0)

    def _dibujar_texto(self):
        """Vista previa como texto para formatos que no son PDF, con los datos resaltados."""
        pv = self.previa
        pv["modo"], pv["lienzos"] = "texto", []
        original, anon = pv["actual"]
        try:
            t_orig, t_anon = extraer_texto(original), extraer_texto(anon)
        except Exception as e:
            t_orig, t_anon = _("No se puede mostrar: {0}").format(e), ""
        cajas = {}
        for lado, texto in (("izq", t_orig), ("der", t_anon)):
            for w in pv[lado].winfo_children():
                w.destroy()
            caja = ctk.CTkTextbox(pv[lado], font=fuente(max(8, round(14 * pv["zoom"]))), wrap="word", fg_color="transparent")
            caja.pack(fill="both", expand=True, padx=6, pady=6)
            caja.insert("1.0", texto[:200000])
            cajas[lado] = caja
        pv["cajas"] = cajas
        cajas["izq"].tag_config("dato", background="#fecaca", foreground="#7f1d1d")
        cajas["der"].tag_config("dato", background="#bbf7d0", foreground="#14532d")

        def marcar(caja, texto, valores):
            bajo = texto[:200000].lower()
            for val in sorted(valores, key=len, reverse=True)[:400]:
                if len(val) < 2:
                    continue
                ini = bajo.find(val.lower())
                while ini >= 0:
                    caja.tag_add("dato", f"1.0+{ini}c", f"1.0+{ini + len(val)}c")
                    ini = bajo.find(val.lower(), ini + len(val))

        for m in re.finditer(r"\[[A-Z_]+_\d+\]|█{3,}", t_anon[:200000]):
            cajas["der"].tag_add("dato", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        sin_imagen = [e for e in self.an.originales if self.an.tipo_de.get(e) != "IMAGEN"]
        marcar(cajas["izq"], t_orig, {self.an.originales[e] for e in sin_imagen})
        if self.an.modo == "seudonimo":
            marcar(cajas["der"], t_anon, {self.an.sustitucion(e) for e in sin_imagen})
        for c in cajas.values():
            c.configure(state="disabled")

    # ================================================================ texto rápido
    def _pestana_texto(self):
        """Pestaña «Texto rápido»: anonimizar texto pegado sin crear archivos."""
        t = Tarjeta(self.tab_texto)
        t.pack(fill="both", expand=True)
        ctk.CTkLabel(t, text=_('Anonimiza un texto y pégalo directamente en el chat de la IA'), font=fuente(16, "bold")
                     ).pack(anchor="w", padx=16, pady=(14, 0))
        ctk.CTkLabel(t, text=_('Ideal para correos, mensajes o fragmentos. Usa los mismos ajustes que la pestaña Documentos. Atajo: Ctrl+Intro.'), font=fuente(12), text_color=TEXTO_SUAVE).pack(anchor="w", padx=16, pady=(0, 10))
        cuerpo = ctk.CTkFrame(t, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        cuerpo.grid_columnconfigure((0, 2), weight=1)
        cuerpo.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(cuerpo, text=_('Texto original'), font=fuente(12, "bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(cuerpo, text=_('Texto anonimizado (listo para la IA)'), font=fuente(12, "bold")).grid(row=0, column=2, sticky="w")
        self.txt_rapido_in = ctk.CTkTextbox(cuerpo, font=fuente(12), border_width=1, border_color=BORDE, wrap="word")
        self.txt_rapido_in.grid(row=1, column=0, sticky="nsew")
        medio = ctk.CTkFrame(cuerpo, fg_color="transparent")
        medio.grid(row=1, column=1, padx=10)
        ctk.CTkButton(medio, text=_('Anonimizar  →'), height=42, width=150, font=fuente(14, "bold"),
                      command=self.anonimizar_texto_rapido).pack(pady=4)
        boton_secundario(medio, text=_('Pegar'), width=150, command=lambda: self._pegar_en(self.txt_rapido_in)).pack(pady=4)
        ctk.CTkButton(medio, text=_('📋  Copiar resultado'), width=150, fg_color=VERDE, hover_color=("#15803d", "#16a34a"),
                      command=lambda: self._copiar_de(self.txt_rapido_out)).pack(pady=4)
        boton_secundario(medio, text=_('Borrar'), width=150, command=lambda: (self.txt_rapido_in.delete("1.0", "end"),
                                                                           self.txt_rapido_out.delete("1.0", "end"))).pack(pady=4)
        self.txt_rapido_out = ctk.CTkTextbox(cuerpo, font=fuente(12), border_width=1, border_color=BORDE, wrap="word",
                                             fg_color=("#eff6ff", "#172554"))
        self.txt_rapido_out.grid(row=1, column=2, sticky="nsew")
        self.lbl_rapido = ctk.CTkLabel(cuerpo, text="", font=fuente(12), text_color=TEXTO_SUAVE, anchor="w")
        self.lbl_rapido.grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))

    def anonimizar_texto_rapido(self):
        """Anonimiza el texto de la pestaña «Texto rápido» y guarda su clave para poder restaurarlo."""
        texto = self.txt_rapido_in.get("1.0", "end-1c")
        if not texto.strip():
            return
        self._guardar_preferencias()
        activas = {k for k, v in self.vars.items() if v.get()}
        ia = self.ia if (self.var_ia.get() and self.ia is not None and self.ia.disponible) else None
        an = self._nuevo_anonimizador()
        resultado, hs = an.anonimizar_texto(texto)
        self.txt_rapido_out.delete("1.0", "end")
        self.txt_rapido_out.insert("1.0", resultado)
        msg = _("{0} datos ocultados.").format(len(hs))
        if an.reversible() and an.correspondencias_usadas():
            clave = guardar_clave(an.correspondencias_clave(), [_("Texto rápido: ") + " ".join(texto.split())[:40] + "…"])
            if clave:
                self._registrar_clave(clave)
                msg += _(" Cuando la IA responda, usa la pestaña «Restaurar» para recuperar los datos reales.")
        self.lbl_rapido.configure(text=msg)

    def _pegar_en(self, caja):
        try:
            caja.insert("end", self.root.clipboard_get())
        except tk.TclError:
            pass

    def _copiar_de(self, caja):
        self.root.clipboard_clear()
        self.root.clipboard_append(caja.get("1.0", "end-1c"))
        self.estado(_('Copiado al portapapeles. Pégalo en la IA con Ctrl+V.'))

    # ================================================================ bienvenida
    def bienvenida(self):
        v = ctk.CTkToplevel(self.root)
        v.title(_('Cómo funciona'))
        self.root.update_idletasks()
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - 560) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - 470) // 3)
        v.geometry(f"560x560+{x}+{y}")
        v.resizable(False, False)
        v.transient(self.root)
        v.after(50, v.grab_set)
        ctk.CTkLabel(v, text=_('Bienvenido al Anonimizador'), font=fuente(20, "bold")).pack(pady=(22, 2))
        ctk.CTkLabel(v, text=_('Todo se hace en tu PC. Ningún documento sale de tu equipo.'), font=fuente(12),
                     text_color=TEXTO_SUAVE).pack(pady=(0, 14))
        pasos = [
            ("1", _("Arrastra tus documentos"),
             _("PDF, Word, Excel, CSV o TXT. También carpetas enteras, o usa clic derecho "
               "> Enviar a > Anonimizador en el Explorador.") if plataforma.WINDOWS else
             _("PDF, Word, Excel, CSV o TXT. También carpetas enteras.")),
            ("2", _("Revisa lo detectado"), _("Verás cada nombre, DNI, teléfono… y dónde aparece. Desmarca lo que no "
                                            "quieras ocultar o añade lo que falte.")),
            ("3", _("Guarda y súbelo a la IA"), _("Sube los archivos «_anonimizado» o pulsa «Copiar texto para la IA» y pégalo en el chat.")),
            ("4", _("Recupera los datos reales"), _("Pega la respuesta de la IA en «Restaurar» y verás otra vez los nombres reales.")),
        ]
        for num, tit, desc in pasos:
            f = ctk.CTkFrame(v, fg_color="transparent")
            f.pack(fill="x", padx=28, pady=6)
            ctk.CTkLabel(f, text=num, width=34, height=34, corner_radius=17, fg_color=PRIMARIO, text_color="white",
                         font=fuente(14, "bold")).pack(side="left", anchor="n")
            tx = ctk.CTkFrame(f, fg_color="transparent")
            tx.pack(side="left", fill="x", expand=True, padx=12)
            ctk.CTkLabel(tx, text=tit, font=fuente(13, "bold"), anchor="w").pack(fill="x")
            ctk.CTkLabel(tx, text=desc, font=fuente(12), text_color=TEXTO_SUAVE, anchor="w", justify="left",
                         wraplength=430).pack(fill="x")

        ctk.CTkLabel(v, text=_('Es una ayuda, no una garantía: revisa siempre el resultado antes de compartirlo. Software libre (AGPL-3.0), sin garantía. Más en «Acerca de».'),
                     font=fuente(11), text_color=TEXTO_SUAVE, wraplength=500, justify="center").pack(pady=(8, 0))
        var_act = tk.BooleanVar(value=self.cfg.get("buscar_actualizaciones", True) is not False)
        if not actualizaciones.desactivada_por_entorno():
            ctk.CTkCheckBox(v, text=_('Avisarme al arrancar si hay una versión nueva (solo consulta GitHub; no envía datos)'),
                            variable=var_act, font=fuente(11)).pack(pady=(10, 0))

        def cerrar():
            primera = not self.cfg.get("bienvenida_vista")
            self.cfg["bienvenida_vista"] = True
            if not actualizaciones.desactivada_por_entorno():
                self.cfg["buscar_actualizaciones"] = var_act.get()
            guardar_config(self.cfg)
            v.destroy()
            if primera and self.cfg.get("buscar_actualizaciones"):
                self._buscar_actualizaciones()
        ctk.CTkButton(v, text=_('Empezar'), height=40, width=160, font=fuente(14, "bold"), command=cerrar).pack(pady=16)
        v.protocol("WM_DELETE_WINDOW", cerrar)

    # ================================================================ restaurar
    def _pestana_restaurar(self):
        """Pestaña «Restaurar»: devolver los datos reales a la respuesta de la IA o a un archivo."""
        t = Tarjeta(self.tab_rest)
        t.pack(fill="both", expand=True)
        ctk.CTkLabel(t, text=_('Devuelve los datos reales a la respuesta de la IA'), font=fuente(16, "bold")).pack(anchor="w", padx=16, pady=(14, 0))
        ctk.CTkLabel(t, text=_('Pega la respuesta que contiene etiquetas como [PERSONA_1] o [DNI_2] (o los seudónimos inventados) y pulsa Restaurar, o restaura directamente un archivo (Word, Excel, PDF, TXT) que te haya devuelto la IA.'),
                     font=fuente(12), text_color=TEXTO_SUAVE, wraplength=980, justify="left").pack(anchor="w", padx=16)
        fila = ctk.CTkFrame(t, fg_color="transparent")
        fila.pack(fill="x", padx=16, pady=10)
        ctk.CTkLabel(fila, text=_('Usar la clave de:'), font=fuente(12)).pack(side="left")
        self.var_clave_rest = tk.StringVar(value=self.cfg.get("ultima_clave", ""))
        self.menu_claves = ctk.CTkOptionMenu(fila, values=[_("(no hay claves todavía)")], width=520, font=fuente(12),
                                             dynamic_resizing=False, command=self._elegir_clave_menu)
        self.menu_claves.pack(side="left", padx=8)
        boton_secundario(fila, text=_('Otra clave…'), width=100, command=self.elegir_clave).pack(side="left")
        ctk.CTkButton(fila, text=_('📄  Restaurar un archivo…'), width=190, command=self.restaurar_archivos).pack(side="right")
        self._refrescar_claves()

        cuerpo = ctk.CTkFrame(t, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        cuerpo.grid_columnconfigure((0, 2), weight=1)
        cuerpo.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(cuerpo, text=_('Respuesta de la IA'), font=fuente(12, "bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(cuerpo, text=_('Con los datos reales'), font=fuente(12, "bold")).grid(row=0, column=2, sticky="w")
        self.txt_in = ctk.CTkTextbox(cuerpo, font=fuente(12), border_width=1, border_color=BORDE, wrap="word")
        self.txt_in.grid(row=1, column=0, sticky="nsew")
        medio = ctk.CTkFrame(cuerpo, fg_color="transparent")
        medio.grid(row=1, column=1, padx=10)
        ctk.CTkButton(medio, text=_('Restaurar  →'), height=42, width=130, font=fuente(14, "bold"), command=self.restaurar).pack(pady=4)
        boton_secundario(medio, text=_('Pegar'), width=130, command=self.pegar).pack(pady=4)
        boton_secundario(medio, text=_('Copiar resultado'), width=130, command=self.copiar).pack(pady=4)
        self.txt_out = ctk.CTkTextbox(cuerpo, font=fuente(12), border_width=1, border_color=BORDE, wrap="word",
                                      fg_color=("#f0fdf4", "#052e16"))
        self.txt_out.grid(row=1, column=2, sticky="nsew")

    # ================================================================ acciones paso 1
    def _soltar(self, evento):
        """Recibe los archivos soltados sobre la zona de arrastre."""
        self.agregar(self.root.tk.splitlist(evento.data))

    def elegir_archivos(self):
        """Abre el diálogo para elegir documentos."""
        rutas = filedialog.askopenfilenames(
            title=_("Elige los documentos"),
            filetypes=[(_("Documentos"), " ".join("*" + e for e in FORMATOS)), (_("Todos los archivos"), "*.*")])
        self.agregar(rutas)

    def agregar(self, rutas):
        """Añade archivos (o todo lo admitido dentro de carpetas) a la lista, sin repetirlos."""
        ignorados = 0
        for r in rutas:
            p = Path(r)
            if p.is_dir():
                self.agregar([str(x) for x in sorted(p.rglob("*")) if x.suffix.lower() in FORMATOS and "Anonimizados" not in x.parts])
                continue
            if p.suffix.lower() not in FORMATOS:
                ignorados += 1
                continue
            if p.stem.endswith("_anonimizado") or p.name.startswith("~$") or p in self.archivos:
                continue
            self.archivos.append(p)
            self._fila_archivo(p)
        self._actualizar_num()
        if ignorados:
            self.estado(_('Se han ignorado {0} archivo(s) con formato no admitido.').format(ignorados))

    def quitar(self, ruta, fila):
        """Quita un archivo de la lista."""
        if ruta in self.archivos:
            self.archivos.remove(ruta)
        fila.destroy()
        self._actualizar_num()

    def vaciar(self):
        """Vacía la lista de archivos."""
        self.archivos.clear()
        for w in self.lista.winfo_children():
            w.destroy()
        self._actualizar_num()

    def elegir_salida(self):
        """Elige la carpeta de destino (vacía = carpeta «Anonimizados» junto a cada archivo)."""
        r = filedialog.askdirectory(title=_("Carpeta donde guardar los documentos anonimizados"))
        self.carpeta_salida = r or ""
        self._actualizar_salida()

    @staticmethod
    def _lista(caja):
        bruto = caja.get("1.0", "end").replace("\n", ",")
        return [x.strip() for x in bruto.split(",") if x.strip()]

    def _lista_nunca(self):
        return self._lista(self.txt_excl)

    def _anadir_a_lista(self, caja, valores):
        """Añade valores (sin repetir) a una de mis listas y la guarda."""
        actuales = self._lista(caja)
        bajos = {a.lower() for a in actuales}
        nuevos = [v for v in valores if v.strip() and v.strip().lower() not in bajos]
        if not nuevos:
            return 0
        texto = caja.get("1.0", "end").strip()
        caja.delete("1.0", "end")
        caja.insert("1.0", "\n".join(([texto] if texto else []) + nuevos))
        self._guardar_preferencias()
        return len(nuevos)

    def _quitar_de_lista(self, caja, valores):
        quitar = {v.strip().lower() for v in valores}
        restantes = [x for x in self._lista(caja) if x.lower() not in quitar]
        caja.delete("1.0", "end")
        caja.insert("1.0", "\n".join(restantes))

    def _personalizadas(self):
        bruto = self.txt_pers.get("1.0", "end").replace("\n", ",")
        return [x.strip() for x in bruto.split(",") if x.strip()]

    def _guardar_preferencias(self):
        """Guarda en config.json los ajustes de la ventana."""
        self.cfg.update({
            "categorias": {k: v.get() for k, v in self.vars.items()},
            "personalizadas": self.txt_pers.get("1.0", "end").strip(),
            "excluidas": self.txt_excl.get("1.0", "end").strip(),
            "usar_ia": self.var_ia.get(),
            "modo": MODOS.get(self.modo.get(), "etiqueta"),
            "carpeta_salida": self.carpeta_salida,
            "perfil": next((k for k, v in PERFIL_ETQ.items() if v == self.perfil.get()), "Personalizado"),
            "imagenes": self._modo_img(),
            "ocr": self.var_ocr.get(),
            "informe": self.var_informe.get(),
            "limpiar": self.var_limpiar.get(),
            "comprobar": self.var_comprobar.get(),
        })
        guardar_config(self.cfg)

    def _modo_img(self):
        """Modo de imágenes elegido como valor interno («auto», «todas» o «no»)."""
        return next((k for k, v in IMAGENES.items() if v == self.img_modo.get()), "auto")

    def aplicar_perfil(self, nombre):
        """Marca las categorías del perfil elegido (General, Sanitario, Legal o RR. HH.)."""
        nombre = next((k for k, v in PERFIL_ETQ.items() if v == nombre), nombre)
        if nombre in PERFILES:
            for k, v in self.vars.items():
                v.set(k in PERFILES[nombre])

    def _nuevo_anonimizador(self):
        """Crea un Anonimizador con los ajustes actuales de la ventana."""
        activas = {k for k, v in self.vars.items() if v.get()}
        ia = self.ia if (self.var_ia.get() and self.ia is not None and self.ia.disponible) else None
        an = Anonimizador(activas, self._personalizadas(), self._lista_nunca(), modo=self.cfg["modo"], ia=ia)
        an.opciones = {"ocr": self.var_ocr.get(), "imagenes": self._modo_img(), "capa_ocr": True,
                      "limpiar": self.var_limpiar.get()}
        return an

    def _ocupado(self, si):
        """Desactiva los botones principales mientras se trabaja en segundo plano."""
        for b in (self.btn_analizar, self.btn_guardar):
            b.configure(state="disabled" if si else "normal")

    def analizar(self, conservar_marcas=False):
        """Empieza la primera pasada (análisis) en segundo plano. Con conservar_marcas se mantienen
        las filas que el usuario ya había desmarcado.
        """
        if not self.archivos:
            self.elegir_archivos()
            if not self.archivos:
                return
        self._guardar_preferencias()
        activas = {k for k, v in self.vars.items() if v.get()}
        if not activas:
            messagebox.showwarning(APP, _('Marca al menos un tipo de dato para ocultar.'))
            return
        anteriores = set(self.an.excluidas_claves) if (conservar_marcas and self.an) else set()
        cache = self.an.cache_imagenes if (conservar_marcas and self.an) else {}
        self.an = self._nuevo_anonimizador()
        self.an.cache_imagenes = cache
        self._limpiar_temporal()
        self.temporal = Path(tempfile.mkdtemp(prefix=PREFIJO_TEMPORAL))
        self._ocupado(True)
        threading.Thread(target=self._trabajo, args=("analisis", list(self.archivos), anteriores), daemon=True).start()

    # ================================================================ trabajo en segundo plano
    def _trabajo(self, fase, archivos, extra=None):
        """Procesa los archivos en un hilo aparte. fase es «analisis» (a una carpeta temporal, para la
        revisión) o «guardar» (a la carpeta de destino, con clave, comprobación final e informe).
        El resultado se envía a la ventana por self.cola.
        """
        an = self.an
        an.reiniciar_estadisticas()
        an.avisos_info = []
        salidas, avisos, originales = [], [], []
        for n, ruta in enumerate(archivos):
            plantilla = _("Analizando {0}  ({1} de {2})") if fase == "analisis" else _("Guardando {0}  ({1} de {2})")
            self.cola.put(("estado", (plantilla.format(ruta.name, n + 1, len(archivos)), n / len(archivos))))
            try:
                if fase == "analisis":
                    destino = self.temporal / str(n)
                elif self.carpeta_salida:
                    destino = Path(self.carpeta_salida)
                else:
                    destino = ruta.parent / "Anonimizados"
                salida, av = anonimizar_archivo(ruta, destino, an)
                salidas.append(salida)
                originales.append(ruta)
                avisos += [f"{ruta.name}: {a}" for a in av]
            except PermissionError:
                avisos.append(ruta.name + _(": no se puede escribir. ¿Está abierto en otro programa?"))
            except Exception as e:
                registrar_error()
                avisos.append(ruta.name + _(": error al procesarlo ({0}).").format(e))
        clave = None
        usadas = an.correspondencias_usadas()
        if fase == "guardar" and salidas and an.reversible() and usadas:
            clave = guardar_clave(an.correspondencias_clave(), [a.name for a in archivos])
        self.sospechas = []
        if fase == "guardar" and salidas and self.cfg.get("comprobar", True):
            self.cola.put(("estado", (_("Comprobación final: buscando datos que sigan a la vista…"), 0.97)))
            try:
                self.sospechas = comprobar(salidas, an)
                an.avisos_info.append(resumen_comprobacion(self.sospechas))
            except Exception:
                registrar_error()
        anterior = getattr(self, "informe", None)
        if fase == "guardar" and anterior and Path(anterior).exists() and getattr(self, "_reguardando", False):
            try:
                Path(anterior).unlink()  # al volver a guardar, el informe anterior queda desfasado
            except Exception:
                pass
        self.informe = None
        if fase == "guardar" and salidas and self.cfg.get("informe", True):
            try:
                ruta_inf = salidas[0].parent / f"INFORME_anonimizacion_{datetime.now():%Y%m%d_%H%M%S}.pdf"
                self.informe = generar_informe(ruta_inf, an, originales, salidas, avisos,
                                               {"perfil": self.cfg.get("perfil", "General")})
            except Exception as e:
                registrar_error()
                avisos.append(_("No se pudo crear el informe ({0}).").format(e))
        if fase == "analisis" and extra:
            an.excluidas_claves |= extra
        if fase == "guardar":
            self.pares_finales = list(zip(originales, salidas))
        self.cola.put((fase, (salidas, avisos, clave)))

    def _revisar_cola(self):
        """Recoge los mensajes de los hilos de trabajo y actualiza la ventana. Se repite cada 120 ms."""
        try:
            while True:
                tipo, dato = self.cola.get_nowait()
                if tipo == "estado":
                    self.estado(*dato)
                elif tipo == "ia":
                    self.ia = dato
                    if dato.disponible:
                        self.sw_ia.configure(state="normal")
                        self.lbl_ia.configure(text=_('●  IA local de nombres activa'))
                    else:
                        self.var_ia.set(False)
                        self.lbl_ia.configure(text=_('IA local de nombres no instalada'))
                elif tipo == "analisis":
                    self._fin_analisis(*dato)
                elif tipo == "previa":
                    self._mostrar_previa(*dato)
                elif tipo == "guardar":
                    self._fin_guardar(*dato)
                elif tipo == "actualizacion":
                    self._resultado_actualizacion(*dato)
        except queue.Empty:
            pass
        self.root.after(120, self._revisar_cola)

    # ================================================================ revisión
    def _fin_analisis(self, salidas, avisos, _clave):
        """Al terminar el análisis, llena la tabla de revisión y pasa al paso 2."""
        self._ocupado(False)
        self.estado(_('Análisis terminado'))
        self.avisos_analisis = avisos
        if not salidas:
            messagebox.showerror(APP, _('No se ha podido procesar ningún archivo:\n\n') + "\n".join(avisos))
            return
        excluidas = {self.an.tabla[c] for c in self.an.excluidas_claves if c in self.an.tabla}
        self.marcados = {e: e not in excluidas for e in self.an.ocurrencias}
        tipos = sorted({nombre_categoria(self.an.tipo_de[e]) for e in self.an.ocurrencias})
        self.filtro_tipo.configure(values=[TODOS_TIPOS] + tipos)
        self.filtro_tipo.set(TODOS_TIPOS)
        self._estilo_tabla()
        self._rellenar_tabla()
        self.mostrar(2)

    def _rellenar_tabla(self):
        """Rellena la tabla de revisión aplicando la búsqueda y el filtro por tipo."""
        self.tabla.delete(*self.tabla.get_children())
        buscar = self.ent_buscar.get().strip().lower()
        filtro = self.filtro_tipo.get()
        orden = sorted(self.an.ocurrencias, key=lambda e: (list(CATEGORIAS).index(self.an.tipo_de[e]),
                                                           int(e.rsplit("_", 1)[1].rstrip("]"))))
        i = 0
        for etq in orden:
            tipo = nombre_categoria(self.an.tipo_de[etq])
            orig = self.an.descripcion.get(etq) or self.an.originales[etq]
            if filtro != TODOS_TIPOS and tipo != filtro:
                continue
            if buscar and buscar not in orig.lower() and buscar not in etq.lower():
                continue
            ok = self.marcados.get(etq, True)
            sust = self.an.sustitucion(etq)
            tags = ([] if ok else ["off"]) + (["par"] if i % 2 else [])
            self.tabla.insert("", "end", iid=etq, values=("☑" if ok else "☐", tipo, orig, sust, self.an.ocurrencias[etq],
                                                          ", ".join(sorted(self.an.archivos_de.get(etq, [])))), tags=tags)
            i += 1
        total = len(self.an.ocurrencias)
        if not total:
            self.lbl_resumen.configure(text=_('No se ha detectado ningún dato personal. Puedes añadir datos a mano o guardar igualmente.'))
            return
        marcados = sum(1 for e in self.an.ocurrencias if self.marcados.get(e, True))
        n_arch = len(self.archivos)
        self.lbl_resumen.configure(text=_('Se han encontrado {0} datos distintos en {1} archivo{2}. Se ocultarán {3}. Desmarca lo que no sea un dato personal.').format(total, n_arch, 's' if n_arch != 1 else '', marcados))

    def _alternar(self, etq):
        """Marca o desmarca un dato de la tabla."""
        self.marcados[etq] = not self.marcados.get(etq, True)
        self._rellenar_tabla()
        if self.tabla.exists(etq):
            self.tabla.selection_set(etq)
            self.tabla.see(etq)

    def _clic_tabla(self, evento):
        """Un clic en una fila la marca o desmarca (salvo con Ctrl o Mayús, que seleccionan)."""
        if self.tabla.identify_region(evento.x, evento.y) != "cell":
            return
        if evento.state & MASCARA_SELECCION:   # Ctrl (⌘ en macOS) o Mayús: seleccionar varias filas sin cambiar marcas
            return
        fila = self.tabla.identify_row(evento.y)
        if fila:
            self._alternar(fila)
            return "break"

    def _espacio_tabla(self, _evento):
        """La barra espaciadora marca o desmarca la fila seleccionada."""
        sel = self.tabla.selection()
        if sel:
            self._alternar(sel[0])

    def _menu_tabla(self, evento):
        """Menú del clic derecho en la tabla de revisión."""
        fila = self.tabla.identify_row(evento.y)
        if not fila:
            return
        if fila not in self.tabla.selection():
            self.tabla.selection_set(fila)
        menu = tk.Menu(self.root, tearoff=0)
        n = len(self.tabla.selection())
        extra = _(" ({0} filas)").format(n) if n > 1 else ""
        menu.add_command(label=_("No ocultar nunca{0}: recordar").format(extra), command=lambda: self._recordar_seleccion(False))
        menu.add_command(label=_("Ocultar siempre{0}: recordar").format(extra), command=lambda: self._recordar_seleccion(True))
        menu.add_separator()
        menu.add_command(label=_("Marcar"), command=lambda: self._marcar_seleccion(True))
        menu.add_command(label=_("Desmarcar"), command=lambda: self._marcar_seleccion(False))
        try:
            menu.tk_popup(evento.x_root, evento.y_root)
        finally:
            menu.grab_release()
        return "break"

    def _marcar_seleccion(self, valor):
        """Marca o desmarca todas las filas seleccionadas."""
        sel = self.tabla.selection()
        for etq in sel:
            self.marcados[etq] = valor
        self._rellenar_tabla()
        self.tabla.selection_set([e for e in sel if self.tabla.exists(e)])

    def _recordar_seleccion(self, ocultar):
        """Añade los datos seleccionados a «Ocultar siempre» u «No ocultar nunca»."""
        sel = list(self.tabla.selection())
        if not sel:
            self.estado(_('Selecciona antes una o varias filas de la tabla.'))
            return
        valores = [self.an.originales[e] for e in sel if self.an.tipo_de.get(e) != "IMAGEN"]
        if ocultar:
            self._quitar_de_lista(self.txt_excl, valores)
            n = self._anadir_a_lista(self.txt_pers, valores)
            if "PERSONALIZADO" in self.vars:
                self.vars["PERSONALIZADO"].set(True)
            self._guardar_preferencias()
            self.estado(_('{0} dato(s) añadidos a «Ocultar siempre».').format(n))
        else:
            self._quitar_de_lista(self.txt_pers, valores)
            n = self._anadir_a_lista(self.txt_excl, valores)
            self._guardar_preferencias()
            self.estado(_('{0} dato(s) añadidos a «No ocultar nunca».').format(n))
        self._marcar_seleccion(ocultar)
        self.an.excluidas = self._lista_nunca()
        self.an.personalizadas = self._personalizadas()

    def _marcar_todo(self, valor):
        """Marca o desmarca todas las filas visibles."""
        for etq in self.tabla.get_children():
            self.marcados[etq] = valor
        self._rellenar_tabla()

    def _aplicar_marcas(self):
        """Pasa las marcas de la tabla al Anonimizador (los desmarcados se excluyen)."""
        for etq, ok in self.marcados.items():
            (self.an.incluir if ok else self.an.excluir)(etq)

    def anadir_dato(self):
        """Añade a mano un dato que la detección no encontró y vuelve a analizar."""
        dato = self.ent_anadir.get().strip()
        if len(dato) < 2:
            return
        actual = self.txt_pers.get("1.0", "end").strip()
        self.txt_pers.delete("1.0", "end")
        self.txt_pers.insert("1.0", (actual + "\n" if actual else "") + dato)
        self.ent_anadir.delete(0, "end")
        self._aplicar_marcas()
        self.analizar(conservar_marcas=True)

    def volver(self):
        """Vuelve al paso 1."""
        self.mostrar(1)
        self.estado(_('Listo'))

    def guardar(self):
        """Empieza la segunda pasada (guardar) con lo que quedó marcado."""
        self._reguardando = False
        self._aplicar_marcas()
        self._ocupado(True)
        threading.Thread(target=self._trabajo, args=("guardar", list(self.archivos)), daemon=True).start()

    def _fin_guardar(self, salidas, avisos, clave):
        """Al terminar de guardar, muestra el resultado, la comprobación final y la clave."""
        self._ocupado(False)
        self._limpiar_temporal()
        self.estado(_('Documentos guardados'))
        self.salidas, self.clave = salidas, clave
        for w in self.lista_fin.winfo_children():
            w.destroy()
        for s in salidas:
            self._fila_archivo(s, self.lista_fin, boton=False)
        total = sum(self.an.estadisticas.values())
        self.lbl_fin.configure(text=_('{0} archivo(s) listos para subir a la IA  ·  {1} datos ocultados\nGuardados en: {2}').format(len(salidas), total, salidas[0].parent if salidas else '-'))
        if clave:
            self._registrar_clave(clave)
            self.aviso_clave.configure(text=_('🔑  La tabla de correspondencias se ha guardado de forma privada en tu PC (fuera de la carpeta de documentos, para que no la subas por error). Cuando la IA te responda, ve a la pestaña «Restaurar» para recuperar los datos reales.'))
            self.aviso_clave.pack(side="bottom", padx=60, pady=(10, 0), fill="x", ipady=8, ipadx=10,
                                  before=self.lista_fin._parent_frame)
        else:
            self.aviso_clave.pack_forget()
        self._mostrar_comprobacion()
        todos = list(dict.fromkeys(self.avisos_analisis + avisos))
        self.lbl_avisos.configure(text="".join("⚠  " + a + "\n" for a in todos) +
                                  _('Revisa los documentos antes de subirlos: ninguna detección automática es perfecta.'))
        self.mostrar(3)

    # ================================================================ comprobación final
    def _mostrar_comprobacion(self):
        """Muestra el resultado de la comprobación final y, si algo sigue a la vista, la lista para ocultarlo."""
        m = self.marco_comprob
        for w in m.winfo_children():
            w.destroy()
        if not self.cfg.get("comprobar", True):
            m.pack_forget()
            return
        m.pack(side="bottom", padx=60, pady=(10, 0), fill="x", before=self.lista_fin._parent_frame)
        sosp = getattr(self, "sospechas", [])
        if not sosp:
            m.configure(fg_color=("#dcfce7", "#052e16"))
            ctk.CTkLabel(m, text=_('✓  Comprobación final: no queda nada con pinta de dato personal en los archivos guardados (texto, comentarios, propiedades, enlaces ni partes ocultas).'), font=fuente(12, "bold"),
                         text_color=("#166534", "#86efac"), wraplength=800, justify="left", anchor="w"
                         ).pack(fill="x", padx=12, pady=8)
            return
        m.configure(fg_color=("#fef3c7", "#422006"))
        ambar = ("#92400e", "#fcd34d")
        titulo = _("⚠  La comprobación final ha encontrado {0} posible(s) dato(s) personal(es) que siguen a la vista. "
                   "Desmarca los que no lo sean y pulsa el botón para ocultarlos también.").format(len(sosp))
        if getattr(self, "_reguardando", False):
            titulo += "\n" + _("Si alguno sigue apareciendo tras volver a guardar, está en una parte que el programa no puede "
                               "modificar: revísalo a mano antes de subir el archivo.")
        ctk.CTkLabel(m, text=titulo, font=fuente(12, "bold"), text_color=ambar, wraplength=800, justify="left",
                     anchor="w").pack(fill="x", padx=12, pady=(8, 4))
        lista = ctk.CTkScrollableFrame(m, fg_color="transparent", height=min(100, 46 * len(sosp)))
        lista.pack(fill="x", padx=8)
        self.vars_sosp = []
        for s_ in sosp[:60]:
            v = tk.BooleanVar(value=True)
            self.vars_sosp.append(v)
            fila = ctk.CTkFrame(lista, fg_color="transparent")
            fila.pack(fill="x", pady=1)
            ctk.CTkCheckBox(fila, text=f"{s_.tipo_legible}: {s_.texto}   ·   {s_.archivo} ({s_.donde})", variable=v,
                            font=fuente(12)).pack(anchor="w")
            ctk.CTkLabel(fila, text=s_.contexto, font=fuente(11), text_color=TEXTO_SUAVE, wraplength=760, justify="left",
                         anchor="w").pack(fill="x", padx=28)
        ctk.CTkButton(m, text=_('Ocultar también y volver a guardar'), height=36, font=fuente(13, "bold"),
                      fg_color=PRIMARIO, hover_color=PRIMARIO_HOVER, command=self.ocultar_sospechas
                      ).pack(anchor="w", padx=12, pady=(6, 10))

    def ocultar_sospechas(self):
        """Oculta también lo que encontró la comprobación final y vuelve a guardar."""
        sosp = getattr(self, "sospechas", [])[:len(getattr(self, "vars_sosp", []))]
        elegidos = [s_ for s_, v in zip(sosp, self.vars_sosp) if v.get()]
        if not elegidos or not self.an:
            return
        for s_ in elegidos:
            self.an.forzados[s_.texto] = s_.tipo if s_.tipo in CATEGORIAS else "PERSONALIZADO"
        # lo que queda en sitios ocultos (cambios sin aceptar, comentarios...) solo se va limpiando el archivo
        self.an.opciones["limpiar"] = True
        self._reguardando = True
        self._ocupado(True)
        threading.Thread(target=self._trabajo, args=("guardar", list(self.archivos)), daemon=True).start()

    def copiar_para_ia(self):
        """Copia al portapapeles el texto de los documentos anonimizados, listo para pegar en la IA."""
        partes = []
        for s_ in self.salidas:
            try:
                partes.append(f"===== {s_.name} =====\n{extraer_texto(s_)}")
            except Exception:
                registrar_error()
        texto = "\n\n".join(partes)
        self.root.clipboard_clear()
        self.root.clipboard_append(texto)
        self.estado(_("Copiado al portapapeles ({0} caracteres). Pégalo en el chat de la IA con Ctrl+V.").format(
            f"{len(texto):,}".replace(",", "." if i18n.actual() == "es" else ",")))

    def _accion_principal(self):
        """Ctrl+Intro: ejecuta la acción principal de la pestaña o el paso visible."""
        pestana = self.tabs.get()
        if pestana == _("  Texto rápido  "):
            self.anonimizar_texto_rapido()
        elif pestana == _("  Restaurar respuesta de la IA  "):
            self.restaurar()
        elif self.p2.winfo_ismapped():
            self.guardar()
        elif self.p1.winfo_ismapped():
            self.analizar()

    def _mostrar_contexto(self, _evento=None):
        """Muestra debajo de la tabla la frase donde aparece el dato seleccionado."""
        sel = self.tabla.selection()
        if not sel or not self.an:
            return
        ctx = self.an.contexto_de(sel[0]) or _("(sin contexto)")
        self.lbl_contexto.configure(text=_('Dónde aparece:  {0}').format(ctx))

    def nuevo(self):
        """Empieza de nuevo con otros archivos."""
        self.vaciar()
        self.an = None
        self.mostrar(1)
        self.estado(_('Listo'))

    # ================================================================ restaurar
    # ---- claves
    def _registrar_clave(self, clave):
        """Recuerda la última clave creada y la elige en la pestaña «Restaurar»."""
        self.cfg["ultima_clave"] = str(clave)
        guardar_config(self.cfg)
        self.var_clave_rest.set(str(clave))
        self._refrescar_claves()

    def _refrescar_claves(self):
        """Lista las claves guardadas (las 30 más recientes) en el menú de «Restaurar»."""
        self.mapa_claves = {}
        for ruta in sorted(CLAVES.glob("*.json"), reverse=True)[:30] if CLAVES.exists() else []:
            try:
                datos = json.loads(ruta.read_text(encoding="utf-8"))
                fecha = datetime.fromisoformat(datos.get("creado", "")).strftime("%d/%m/%Y %H:%M")
                arch = datos.get("archivos", [])
                desc = ", ".join(Path(a).name for a in arch[:2]) + (_(" y {0} más").format(len(arch) - 2) if len(arch) > 2 else "")
                self.mapa_claves[f"{fecha}  ·  {desc}"] = str(ruta)
            except Exception:
                continue
        actual = self.var_clave_rest.get()
        if actual and actual not in self.mapa_claves.values() and Path(actual).exists():
            self.mapa_claves[_("Archivo:") + " " + Path(actual).name] = actual
        valores = list(self.mapa_claves) or [_("(no hay claves todavía)")]
        self.menu_claves.configure(values=valores)
        elegido = next((k for k, v in self.mapa_claves.items() if v == actual), valores[0])
        self.menu_claves.set(elegido)
        if elegido in self.mapa_claves:
            self.var_clave_rest.set(self.mapa_claves[elegido])

    def _elegir_clave_menu(self, valor):
        """Elige una clave del menú de «Restaurar»."""
        if valor in self.mapa_claves:
            self.var_clave_rest.set(self.mapa_claves[valor])

    def elegir_clave(self):
        """Elige un archivo de clave guardado en otro sitio."""
        r = filedialog.askopenfilename(title=_("Elige el archivo de clave"), filetypes=[(_("Clave"), "*.json")])
        if r:
            self.var_clave_rest.set(r)
            self._refrescar_claves()

    def _originales(self):
        """Lee la clave elegida: {texto del documento anonimizado: dato real}. None si no se puede."""
        try:
            datos = json.loads(Path(self.var_clave_rest.get()).read_text(encoding="utf-8"))
            return datos.get("correspondencias", datos)
        except Exception:
            messagebox.showerror(APP, _('No hay ninguna clave elegida o no se puede leer. Anonimiza primero un documento o un texto, o elige la clave con «Otra clave…».'))
            return None

    def restaurar_archivos(self):
        """Restaura archivos devueltos por la IA (Word, Excel, PDF...) con la clave elegida."""
        originales = self._originales()
        if originales is None:
            return
        rutas = filedialog.askopenfilenames(title=_("Elige el archivo que te ha devuelto la IA"),
                                            filetypes=[(_("Documentos"), " ".join("*" + e for e in FORMATOS))])
        hechos, total = [], 0
        for r in rutas:
            try:
                rest = Restaurador(originales)
                salida, _avisos = anonimizar_archivo(Path(r), Path(r).parent, rest, sufijo="_restaurado")
                hechos.append(salida)
                total += sum(rest.estadisticas.values())
            except Exception as e:
                registrar_error()
                messagebox.showerror(APP, _('No se ha podido restaurar {0}:\n{1}').format(Path(r).name, e))
        if hechos:
            self.estado(_('{0} archivo(s) restaurado(s) · {1} datos recuperados').format(len(hechos), total))
            if messagebox.askyesno(APP, _('Listo: {0} datos recuperados.\n\nSe ha guardado como\n').format(total)
                                        + "\n".join(h.name for h in hechos) + _('\n\n¿Quieres abrirlo ahora?')):
                abrir(hechos[0])

    def restaurar(self):
        """Restaura el texto pegado en la pestaña «Restaurar»."""
        originales = self._originales()
        if originales is None:
            return
        texto = restaurar_texto(self.txt_in.get("1.0", "end-1c"), originales)
        self.txt_out.delete("1.0", "end")
        self.txt_out.insert("1.0", texto)

    def pegar(self):
        """Pega el portapapeles en el cuadro de la respuesta de la IA."""
        try:
            self.txt_in.insert("end", self.root.clipboard_get())
        except tk.TclError:
            pass

    def copiar(self):
        """Copia el texto restaurado al portapapeles."""
        self.root.clipboard_clear()
        self.root.clipboard_append(self.txt_out.get("1.0", "end-1c"))
        self.estado(_('Resultado copiado al portapapeles'))

    # ================================================================ varios
    def cambiar_tema(self, valor):
        """Cambia entre tema del sistema, claro u oscuro y lo guarda."""
        modo = next((k for k, v in TEMAS.items() if v == valor), "System")
        ctk.set_appearance_mode(modo)
        self.cfg["tema"] = modo
        guardar_config(self.cfg)
        self._estilo_tabla()

    def cambiar_idioma(self, valor):
        """Guarda el idioma elegido y ofrece reiniciar el programa para aplicarlo."""
        codigo = next((k for k, v in i18n.IDIOMAS.items() if v == valor), "es")
        if codigo == i18n.actual():
            return
        self.cfg["idioma"] = codigo
        self._guardar_preferencias()
        if messagebox.askyesno(APP, i18n.texto_reinicio(codigo)):
            self.cerrar()
            reiniciar()

    def acerca_de(self):
        """Ventana «Acerca de»: versión, privacidad, licencia y ajuste de búsqueda de versiones."""
        v = ctk.CTkToplevel(self.root)
        v.title(_('Acerca de {0}').format(APP))
        self.root.update_idletasks()
        v.geometry(f"620x600+{self.root.winfo_rootx() + 80}+{self.root.winfo_rooty() + 40}")
        v.transient(self.root)
        v.after(50, v.grab_set)
        ctk.CTkLabel(v, text=_('Anonimizador de documentos  ·  versión {0}{1}').format(__version__, '  (portable)' if PORTABLE else ''),
                     font=fuente(16, "bold")).pack(anchor="w", padx=22, pady=(18, 8))
        texto = _(
            "Elimina datos personales de PDF (también escaneados), Word, Excel, PowerPoint, OpenDocument, correos, "
            "CSV y TXT antes de subirlos a herramientas de IA.\n\n"
            "Privacidad: todos los documentos se procesan en este equipo y nunca se envían a ningún sitio. "
            "La única conexión es la comprobación de versiones nuevas, si está activada: lee la página pública de "
            "versiones de GitHub y no envía documentos, textos ni datos personales.\n\n"
            "Aviso: es una herramienta de ayuda. La detección automática puede dejar datos sin ocultar; "
            "revisa siempre el resultado antes de compartirlo. No es asesoramiento jurídico y no garantiza el "
            "cumplimiento del RGPD.\n\n"
            "Software libre bajo licencia GNU AGPL-3.0 o posterior, SIN NINGUNA GARANTÍA. "
            "Puedes redistribuirlo y modificarlo según esa licencia.\n"
            "Código fuente: {0}\n\n"
            "Configuración y registro de errores en:\n{1}").format(REPO, DATOS)
        caja = ctk.CTkTextbox(v, font=fuente(12), wrap="word", height=330, fg_color="transparent")
        caja.pack(fill="both", expand=True, padx=16)
        caja.insert("1.0", texto)
        caja.configure(state="disabled")
        fila = ctk.CTkFrame(v, fg_color="transparent")
        fila.pack(fill="x", padx=22, pady=(8, 4))
        if actualizaciones.desactivada_por_entorno():
            ctk.CTkLabel(fila, text=_('La comprobación de versiones nuevas está desactivada en este equipo.'),
                         font=fuente(12), text_color=TEXTO_SUAVE).pack(anchor="w")
        else:
            var = tk.BooleanVar(value=bool(self.cfg.get("buscar_actualizaciones")))

            def cambiar():
                self.cfg["buscar_actualizaciones"] = var.get()
                guardar_config(self.cfg)
            ctk.CTkSwitch(fila, text=_('Buscar versiones nuevas al arrancar'), variable=var, command=cambiar,
                          font=fuente(12)).pack(side="left")
            boton_secundario(fila, text=_('Buscar ahora'), width=120,
                             command=lambda: self._buscar_actualizaciones(manual=True)).pack(side="right")
        ctk.CTkButton(v, text=_('Cerrar'), width=120, command=v.destroy).pack(pady=(8, 16))

    # ================================================================ actualizaciones
    def _arranque_actualizaciones(self):
        """Al arrancar: si el usuario lo tiene activado, comprueba en segundo plano si hay versión nueva.
        A quien ya usaba el programa (sin preferencia guardada) se le pregunta una sola vez."""
        if actualizaciones.desactivada_por_entorno() or not self.cfg.get("bienvenida_vista"):
            return   # la bienvenida pregunta y lanza la comprobación al cerrarla
        pref = self.cfg.get("buscar_actualizaciones")
        if pref is None:
            pref = messagebox.askyesno(APP, _('¿Quieres que el programa te avise al arrancar cuando haya una versión nueva?\n\nSolo consulta la página pública de versiones en GitHub. No envía documentos, textos ni datos personales. Puedes cambiarlo en «Acerca de».'))
            self.cfg["buscar_actualizaciones"] = bool(pref)
            guardar_config(self.cfg)
        if pref:
            self._buscar_actualizaciones()

    def _buscar_actualizaciones(self, manual=False):
        omitir = None if manual else self.cfg.get("omitir_version")

        def trabajo():
            info = actualizaciones.ultima_version()
            nueva = info if info and actualizaciones.es_mas_nueva(info["version"]) and info["version"] != omitir else None
            self.cola.put(("actualizacion", (nueva, manual, info is not None)))
        threading.Thread(target=trabajo, daemon=True).start()

    def _resultado_actualizacion(self, info, manual, conectado):
        if not info:
            if manual:
                messagebox.showinfo(APP, _('Tienes la última versión ({0}).').format(__version__) if conectado else
                                    _('No se ha podido comprobar. Revisa la conexión a Internet e inténtalo más tarde.'))
            return
        v = ctk.CTkToplevel(self.root)
        v.title(_('Versión nueva disponible'))
        self.root.update_idletasks()
        v.geometry(f"540x210+{self.root.winfo_rootx() + 120}+{self.root.winfo_rooty() + 80}")
        v.resizable(False, False)
        v.transient(self.root)
        v.after(50, v.lift)
        ctk.CTkLabel(v, text=_('Hay una versión nueva: {0}').format(info['version']), font=fuente(18, "bold")).pack(pady=(22, 4))
        if PORTABLE:
            archivo, consejo = (_(' (archivo «Portable» .zip).'),
                                _('Para conservar ajustes y claves, copia la carpeta «datos» a la versión nueva.'))
        elif plataforma.MAC:
            archivo, consejo = (_(' (archivo «Mac» .dmg).'),
                                _('Arrástrala a Aplicaciones para sustituir la anterior: tus ajustes y claves se conservan.'))
        elif plataforma.LINUX:
            archivo, consejo = (_(' (archivo «Linux» .AppImage o .tar.gz).'),
                                _('Tus ajustes y claves se conservan: se guardan aparte del programa.'))
        else:
            archivo, consejo = _(' (archivo «Setup» .exe).'), _('Instálala encima: tus ajustes y claves se conservan.')
        ctk.CTkLabel(v, text=_('Tienes la {0}. Descárgala desde la página oficial del proyecto en GitHub').format(__version__)
                             + archivo, font=fuente(12), text_color=TEXTO_SUAVE, wraplength=480).pack(padx=20)
        ctk.CTkLabel(v, text=consejo, font=fuente(12), text_color=TEXTO_SUAVE, wraplength=480).pack(padx=20, pady=(6, 0))
        fila = ctk.CTkFrame(v, fg_color="transparent")
        fila.pack(pady=20)

        def descargar():
            import webbrowser
            webbrowser.open(info["url"])
            v.destroy()

        def omitir():
            self.cfg["omitir_version"] = info["version"]
            guardar_config(self.cfg)
            v.destroy()
        ctk.CTkButton(fila, text=_('Descargar'), width=130, height=38, font=fuente(13, "bold"), command=descargar
                      ).pack(side="left", padx=6)
        boton_secundario(fila, text=_('Más tarde'), width=110, height=38, command=v.destroy).pack(side="left", padx=6)
        boton_secundario(fila, text=_('Omitir esta versión'), width=150, height=38, command=omitir).pack(side="left", padx=6)

    def _limpiar_temporal(self):
        if self.temporal and self.temporal.exists():
            shutil.rmtree(self.temporal, ignore_errors=True)
        self.temporal = None

    def cerrar(self):
        """Guarda los ajustes, borra la carpeta temporal y cierra la ventana."""
        try:
            self._guardar_preferencias()
        except Exception:
            pass
        self._limpiar_temporal()
        self.root.destroy()

    def ejecutar(self):
        """Bucle principal de la ventana."""
        self.root.mainloop()


def prueba_ventana(resultado, segundos=8):
    """Abre la ventana, espera unos segundos y la cierra, anotando en «resultado» lo que se ha cargado.

    Sirve para comprobar, al compilar en macOS y Linux, que el programa empaquetado llega a mostrar la
    interfaz (Tk, CustomTkinter y arrastrar y soltar), cosa que la autoprueba no mira porque no abre ventanas."""
    app = App()
    estado = {"ok": False}

    def cerrar():
        try:
            app.root.update()
            lineas = [f"Anonimizador {__version__} - ventana abierta",
                      f"Sistema: {sys.platform}", f"Tk: {app.root.tk.call('info', 'patchlevel')}",
                      f"Letra: {plataforma.familia_letra()}", f"Arrastrar y soltar (tkdnd): {getattr(app.root, 'TkdndVersion', None) or 'no disponible'}",
                      f"Tamaño: {app.root.winfo_width()}x{app.root.winfo_height()}"]
            Path(resultado).write_text("\n".join(lineas) + "\n", encoding="utf-8")
            estado["ok"] = app.root.winfo_width() > 100
        finally:
            app.root.destroy()

    app.root.after(segundos * 1000, cerrar)
    app.ejecutar()
    return 0 if estado["ok"] else 1


def main():
    """Punto de entrada. Opciones: --autotest [carpeta] (prueba completa), --prueba-ventana archivo (abre y
    cierra la ventana), --version, o rutas de archivos que se añaden a la lista al abrir (así funciona
    «Enviar a > Anonimizador» en Windows).
    """
    if "--autotest" in sys.argv:
        from .autotest import ejecutar
        i = sys.argv.index("--autotest")
        sys.exit(ejecutar(sys.argv[i + 1] if len(sys.argv) > i + 1 else None))
    if "--prueba-ventana" in sys.argv:
        i = sys.argv.index("--prueba-ventana")
        destino = sys.argv[i + 1] if len(sys.argv) > i + 1 else "prueba_ventana.txt"
        sys.exit(prueba_ventana(destino))
    if "--version" in sys.argv:
        print(__version__)
        return
    try:
        app = App()
        rutas = [a for a in sys.argv[1:] if Path(a).exists()]
        if rutas:
            app.root.after(300, lambda: app.agregar(rutas))
        app.ejecutar()
    except Exception:
        registrar_error()
        raise


if __name__ == "__main__":
    main()
