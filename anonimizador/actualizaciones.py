# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Comprobación opcional de versiones nuevas.

Es la única conexión a Internet del programa y solo se hace si el usuario la tiene activada.
Consulta la página pública de la última versión estable en GitHub (una petición de lectura):
no envía documentos, textos, claves ni datos personales; GitHub solo recibe la dirección IP y el
nombre del programa con su versión (cabecera User-Agent). Si no hay conexión, no hace nada.

Para desactivarla en todo un equipo u organización: variable de entorno ANONIMIZADOR_SIN_ACTUALIZACIONES=1."""
import json
import os
import re
import urllib.request

from . import __version__

API = "https://api.github.com/repos/jesusFernandezGomez/anonimizador-documentos/releases/latest"
DESCARGAS = "https://github.com/jesusFernandezGomez/anonimizador-documentos/releases/latest"


def desactivada_por_entorno():
    """True si un administrador desactivó la comprobación con la variable ANONIMIZADOR_SIN_ACTUALIZACIONES."""
    return os.environ.get("ANONIMIZADOR_SIN_ACTUALIZACIONES", "").strip().lower() in ("1", "si", "sí", "true", "yes")


def version_tupla(texto):
    """«v4.3.1» -> (4, 3, 1). Devuelve None si no parece una versión."""
    m = re.match(r"\s*v?(\d+(?:\.\d+)*)", str(texto or ""))
    if not m:
        return None
    t = tuple(int(x) for x in m.group(1).split("."))
    return t + (0,) * (3 - len(t)) if len(t) < 3 else t


def es_mas_nueva(remota, local=__version__):
    """True si la versión remota es posterior a la instalada."""
    r, l = version_tupla(remota), version_tupla(local)
    return bool(r and l and r > l)


def ultima_version(timeout=5):
    """Devuelve {"version": "4.4.0", "url": ..., "notas": ...} o None si no se pudo comprobar."""
    if desactivada_por_entorno():
        return None
    try:
        req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": f"Anonimizador-documentos/{__version__}"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            datos = json.loads(r.read(1_000_000).decode("utf-8"))
        if datos.get("draft") or datos.get("prerelease"):
            return None
        etiqueta = datos.get("tag_name", "")
        if not version_tupla(etiqueta):
            return None
        url = datos.get("html_url") or DESCARGAS
        if not url.startswith("https://github.com/jesusFernandezGomez/anonimizador-documentos/"):
            url = DESCARGAS
        return {"version": etiqueta.lstrip("vV"), "url": url, "notas": (datos.get("body") or "")[:4000]}
    except Exception:
        return None


def hay_actualizacion(omitir=None, timeout=5):
    """La información de la versión nueva si es más reciente que esta (y no es la que el usuario omitió)."""
    info = ultima_version(timeout)
    if info and es_mas_nueva(info["version"]) and info["version"] != (omitir or ""):
        return info
    return None
