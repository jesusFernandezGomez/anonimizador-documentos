# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Copia los textos de licencia de todo lo que va dentro del programa a una carpeta «licencias».

Las licencias MIT, BSD y Apache obligan a distribuir su texto y el aviso de copyright junto con el programa;
la tabla de LICENCIAS_TERCEROS.md por sí sola no basta. Este script se ejecuta al compilar, con el mismo
Python que PyInstaller, y recoge:

- los archivos de licencia (LICENSE, COPYING, NOTICE, AUTHORS...) de cada paquete de requirements.txt y de
  todas sus dependencias, leídos de sus metadatos instalados;
- la licencia de Python y la de PyInstaller (su cargador va dentro del .exe);
- la licencia Apache-2.0 del modelo de nombres y de los datos de Tesseract, con sus avisos de atribución.

Uso:  python instalador/recoger_licencias.py dist/Anonimizador/licencias
"""
import re
import shutil
import sys
from importlib import metadata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NO_INCLUIDOS = {"pytest"}          # solo se usa para las pruebas
SIN_DEPENDENCIAS = {"pyinstaller"}  # va su cargador, no sus herramientas de compilación
PATRON_LICENCIA = re.compile(r"(licen[cs]e|copying|notice|authors|copyright)", re.IGNORECASE)


def _normalizar(nombre):
    return re.sub(r"[-_.]+", "-", nombre).lower()


def _paquetes_raiz():
    for linea in (RAIZ / "requirements.txt").read_text(encoding="utf-8").splitlines():
        linea = linea.split("#")[0].strip()
        if linea:
            yield _normalizar(re.split(r"[<>=!~;\[ ]", linea, maxsplit=1)[0])


def dependencias():
    """Paquetes de requirements.txt y todas sus dependencias instaladas (sin extras), sin los de pruebas."""
    pendientes, vistos = list(_paquetes_raiz()), {}
    while pendientes:
        nombre = pendientes.pop()
        if nombre in vistos or nombre in NO_INCLUIDOS:
            continue
        try:
            dist = metadata.distribution(nombre)
        except metadata.PackageNotFoundError:
            continue
        vistos[nombre] = dist
        for req in [] if nombre in SIN_DEPENDENCIAS else dist.requires or []:
            if "extra ==" in req:
                continue
            marcador = req.split(";", 1)[1] if ";" in req else ""
            if "sys_platform" in marcador or "platform_system" in marcador or "python_version" in marcador:
                try:
                    from packaging.markers import Marker
                    if not Marker(marcador).evaluate():
                        continue
                except Exception:
                    pass
            pendientes.append(_normalizar(re.split(r"[<>=!~;\[ (]", req.strip(), maxsplit=1)[0]))
    return vistos


def _archivos_licencia(dist):
    vistos = []
    for f in dist.files or []:
        ruta = Path(str(f))
        if not PATRON_LICENCIA.search(ruta.name):
            continue
        # los de los metadatos (.dist-info) y los que estén en la raíz del paquete
        if ".dist-info" in str(f) or (ruta.suffix.lower() in ("", ".txt", ".md", ".rst") and len(ruta.parts) <= 2):
            real = Path(dist.locate_file(f))
            if real.is_file() and real.stat().st_size < 2_000_000 and real not in vistos:
                vistos.append(real)
    return vistos


def main(destino):
    destino = Path(destino)
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    indice = ["LICENCIAS DE LOS COMPONENTES INCLUIDOS", "=" * 38, "",
              "Cada carpeta contiene el texto de licencia y los avisos de copyright de un componente.",
              "Resumen en LICENCIAS_TERCEROS.txt, en la carpeta del programa.", ""]
    sin_texto = []
    for nombre, dist in sorted(dependencias().items()):
        version = dist.version
        licencia = (dist.metadata.get("License-Expression") or dist.metadata.get("License") or "").strip()
        if len(licencia) > 60 or "\n" in licencia:
            licencia = ""
        if not licencia:
            clasif = [c.split("::")[-1].strip() for c in dist.metadata.get_all("Classifier") or [] if c.startswith("License ::")]
            licencia = ", ".join(clasif)
        carpeta = destino / f"{dist.metadata['Name']}-{version}"
        archivos = _archivos_licencia(dist)
        if archivos:
            carpeta.mkdir()
            for i, a in enumerate(archivos):
                nombre_dest = a.name if not (carpeta / a.name).exists() else f"{i}_{a.name}"
                shutil.copyfile(a, carpeta / nombre_dest)
        elif "apache" in licencia.lower():
            # algunos paquetes Apache-2.0 (p. ej. tokenizers) no traen el texto en sus metadatos
            carpeta.mkdir()
            shutil.copyfile(RAIZ / "instalador" / "licencias" / "Apache-2.0.txt", carpeta / "LICENSE.txt")
        else:
            sin_texto.append(dist.metadata["Name"])
        indice.append(f"- {dist.metadata['Name']} {version}: {licencia or 'ver su carpeta'}")

    # Python
    for candidato in (Path(sys.base_prefix) / "LICENSE.txt", Path(sys.base_prefix) / "LICENSE",
                      Path(sys.base_prefix) / "lib" / f"python{sys.version_info[0]}.{sys.version_info[1]}" / "LICENSE.txt"):
        if candidato.is_file():
            (destino / "Python").mkdir(exist_ok=True)
            shutil.copyfile(candidato, destino / "Python" / "LICENSE.txt")
            indice.append(f"- Python {sys.version.split()[0]}: PSF License")
            break

    # Modelo de nombres y datos de Tesseract: Apache-2.0
    apache = RAIZ / "instalador" / "licencias" / "Apache-2.0.txt"
    modelo = destino / "RoBERTa-BNE-capitel-ner-plus"
    modelo.mkdir()
    shutil.copyfile(apache, modelo / "LICENSE.txt")
    leeme = RAIZ / "modelo_nombres" / "LEEME.txt"
    if leeme.is_file():
        shutil.copyfile(leeme, modelo / "NOTICE.txt")
    indice.append("- Modelo RoBERTa-BNE CAPITEL NER plus (PlanTL-GOB-ES / BSC), conversión ONNX: Apache-2.0")
    tess = destino / "Tesseract-tessdata"
    tess.mkdir()
    shutil.copyfile(apache, tess / "LICENSE.txt")
    (tess / "NOTICE.txt").write_text(
        "Datos de idioma de Tesseract OCR (tessdata_best: spa, eng), https://github.com/tesseract-ocr/tessdata_best\n"
        "Copyright Google y colaboradores de Tesseract OCR. Licencia Apache-2.0 (texto en LICENSE.txt).\n"
        "El motor de OCR va incluido en PyMuPDF/MuPDF (AGPL-3.0).\n", encoding="utf-8")
    indice.append("- Tesseract OCR, datos tessdata_best (spa, eng): Apache-2.0")

    if sin_texto:
        indice += ["", "Sin archivo de licencia en sus metadatos (ver su página): " + ", ".join(sin_texto)]
    (destino / "LEEME.txt").write_text("\n".join(indice) + "\n", encoding="utf-8")
    print("\n".join(indice))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "dist/Anonimizador/licencias"))
