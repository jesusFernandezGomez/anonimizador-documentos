# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Genera instalador/version_info.txt (metadatos de Windows del .exe: nombre de producto y versión).
Uso:  python instalador/version_info.py"""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
version = re.search(r'__version__\s*=\s*"([^"]+)"', (RAIZ / "anonimizador" / "__init__.py").read_text()).group(1)
partes = (version.split(".") + ["0", "0", "0"])[:4]
tupla = ", ".join(str(int(re.sub(r"\D", "", p) or 0)) for p in partes)
PRODUCTO = "Anonimizador de documentos"

texto = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers=({tupla}), prodvers=({tupla}), mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040a04b0', [
      StringStruct('CompanyName', 'Anonimizador de documentos (proyecto de software libre)'),
      StringStruct('FileDescription', '{PRODUCTO}'),
      StringStruct('FileVersion', '{version}'),
      StringStruct('InternalName', 'Anonimizador'),
      StringStruct('LegalCopyright', 'Copyright (C) 2026 jesusFernandezGomez y colaboradores. AGPL-3.0-or-later'),
      StringStruct('OriginalFilename', 'Anonimizador.exe'),
      StringStruct('ProductName', '{PRODUCTO}'),
      StringStruct('ProductVersion', '{version}')])]),
    VarFileInfo([VarStruct('Translation', [0x040a, 1200])])
  ]
)
"""
(RAIZ / "instalador" / "version_info.txt").write_text(texto, encoding="utf-8")
print(f"version_info.txt: {PRODUCTO} {version}")
