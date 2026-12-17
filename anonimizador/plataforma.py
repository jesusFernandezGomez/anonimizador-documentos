# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Diferencias entre Windows, macOS y Linux, reunidas en un solo sitio.

El resto del programa es igual en los tres sistemas; aquí solo se decide dónde se guardan los ajustes,
qué letra usa la interfaz, qué tecla hace de «Ctrl» y cómo se averigua el idioma del sistema en macOS."""
import os
import subprocess
import sys
from pathlib import Path

WINDOWS = sys.platform.startswith("win")
MAC = sys.platform == "darwin"
LINUX = not WINDOWS and not MAC

APP = "Anonimizador"

# En macOS los atajos se hacen con la tecla Comando (⌘) en vez de Ctrl.
TECLA_ATAJO = "Command" if MAC else "Control"
NOMBRE_ATAJO = "⌘" if MAC else "Ctrl"
# Bits de «event.state» de Tk: Mayús = 0x1, Ctrl = 0x4; en macOS la tecla Comando es 0x8.
MASCARA_ATAJO = 0x0004 | (0x0008 if MAC else 0)
MASCARA_SELECCION = 0x0001 | MASCARA_ATAJO


def carpeta_datos_sistema(entorno=None, casa=None, plataforma=None):
    """Carpeta de ajustes, tablas de correspondencias y registro de errores de este usuario.

    Windows: %APPDATA%\\Anonimizador · macOS: ~/Library/Application Support/Anonimizador ·
    Linux: $XDG_DATA_HOME/Anonimizador (normalmente ~/.local/share/Anonimizador)."""
    entorno = os.environ if entorno is None else entorno
    casa = Path.home() if casa is None else Path(casa)
    plataforma = sys.platform if plataforma is None else plataforma
    if plataforma.startswith("win"):
        return Path(entorno.get("APPDATA") or casa) / APP
    if plataforma == "darwin":
        return casa / "Library" / "Application Support" / APP
    xdg = entorno.get("XDG_DATA_HOME", "").strip()
    # La especificación XDG solo admite rutas absolutas (en Linux, las que empiezan por «/»)
    return (Path(xdg) if xdg.startswith("/") else casa / ".local" / "share") / APP


def carpeta_portable():
    """La carpeta «datos» junto al programa si es la versión portable (hay un «portable.txt» al lado), o None.

    En macOS no hay versión portable: el programa vive dentro de un paquete .app que no debe modificarse."""
    if not getattr(sys, "frozen", False) or MAC:
        return None
    junto = Path(sys.executable).resolve().parent
    return junto / "datos" if (junto / "portable.txt").exists() else None


_FAMILIAS_LINUX = ("Ubuntu", "Cantarell", "Noto Sans", "DejaVu Sans", "Liberation Sans")
_familia = None


def familia_letra():
    """Nombre de la letra de la interfaz: Segoe UI en Windows, la del sistema en macOS y en Linux la primera
    disponible de una lista de letras habituales (si no hay ninguna, la que Tk use por defecto)."""
    global _familia
    if _familia is None:
        if WINDOWS:
            _familia = "Segoe UI"
        elif MAC:
            _familia = "Helvetica Neue"
        else:
            try:
                import tkinter.font as tkfont
                instaladas = set(tkfont.families())  # necesita la ventana ya creada
                _familia = next((f for f in _FAMILIAS_LINUX if f in instaladas), "TkDefaultFont")
            except Exception:
                return "TkDefaultFont"  # sin ventana todavía: no se recuerda, se vuelve a intentar luego
    return _familia


def idioma_mac():
    """Primer idioma preferido en Ajustes del Sistema de macOS («es-ES», «en-GB»...), o "" si no se sabe.

    Los programas que se abren desde el Finder no reciben la variable LANG, así que se pregunta al sistema."""
    if not MAC:
        return ""
    try:
        salida = subprocess.run(["defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True,
                                timeout=3).stdout
        for linea in salida.splitlines():
            linea = linea.strip().strip(",").strip('"')
            if linea and linea not in ("(", ")"):
                return linea
    except Exception:
        pass
    return ""


def texto_atajos(texto):
    """Cambia «Ctrl» por «⌘» en los textos de ayuda cuando el programa se usa en macOS."""
    return texto.replace("Ctrl", NOMBRE_ATAJO) if MAC else texto
