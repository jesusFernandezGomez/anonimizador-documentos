#!/usr/bin/env bash
# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Instala el Anonimizador solo para tu usuario (no pide contraseña de administrador):
#   - copia el programa a ~/.local/lib/anonimizador
#   - lo añade al menú de aplicaciones y crea la orden «anonimizador» en ~/.local/bin
# Uso:   ./instalar.sh               (instalar o actualizar)
#        ./instalar.sh --desinstalar (quitar el programa; tus ajustes y claves se conservan)
set -euo pipefail
ORIGEN="$(cd "$(dirname "$0")" && pwd)"
DESTINO="$HOME/.local/lib/anonimizador"
MENU="${XDG_DATA_HOME:-$HOME/.local/share}/applications/anonimizador.desktop"
ICONO="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps/anonimizador.png"
ORDEN="$HOME/.local/bin/anonimizador"

if [ "${1:-}" = "--desinstalar" ]; then
  rm -f "$MENU" "$ICONO" "$ORDEN"; rm -rf "$DESTINO"
  command -v update-desktop-database >/dev/null && update-desktop-database -q "$(dirname "$MENU")" || true
  echo "Anonimizador desinstalado."
  echo "Tus ajustes y tablas de correspondencias siguen en ${XDG_DATA_HOME:-$HOME/.local/share}/Anonimizador"
  echo "(bórralas a mano si ya no las necesitas: contienen los datos reales que ocultaste)."
  exit 0
fi

[ -x "$ORIGEN/Anonimizador" ] || { echo "Ejecuta este archivo desde la carpeta descomprimida del Anonimizador."; exit 1; }
[ "$ORIGEN" != "$DESTINO" ] || { echo "Ya está instalado. Para actualizarlo, ejecuta instalar.sh desde la carpeta nueva."; exit 1; }
echo "Instalando el Anonimizador en $DESTINO ..."
rm -rf "$DESTINO"; mkdir -p "$DESTINO" "$(dirname "$MENU")" "$(dirname "$ICONO")" "$(dirname "$ORDEN")"
cp -R "$ORIGEN"/. "$DESTINO/"
cp "$ORIGEN/icono.png" "$ICONO"
ln -sf "$DESTINO/Anonimizador" "$ORDEN"
cat > "$MENU" <<FIN
[Desktop Entry]
Type=Application
Name=Anonimizador
Name[es]=Anonimizador de documentos
Comment=Anonymize documents before uploading them to an AI, offline
Comment[es]=Quita los datos personales de tus documentos antes de subirlos a la IA, sin conexión
Exec="$DESTINO/Anonimizador" %F
Icon=anonimizador
Terminal=false
Categories=Office;Utility;
StartupWMClass=Anonimizador
FIN
command -v update-desktop-database >/dev/null && update-desktop-database -q "$(dirname "$MENU")" || true
echo "Listo. Busca «Anonimizador» en el menú de aplicaciones (puede tardar unos segundos en aparecer)."
