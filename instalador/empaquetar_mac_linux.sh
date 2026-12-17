#!/usr/bin/env bash
# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Crea el programa para macOS o Linux con PyInstaller y lo empaqueta para descargar:
#   macOS:  dist/Anonimizador_Mac_<arquitectura>_X.Y.Z.dmg   (dentro, Anonimizador.app)
#   Linux:  dist/Anonimizador_Linux_x86_64_X.Y.Z.AppImage    (un solo archivo, doble clic)
#           dist/Anonimizador_Linux_x86_64_X.Y.Z.tar.gz      (carpeta con el programa e instalar.sh)
#
# Necesita las dependencias ya instaladas (pip install -r requirements.txt) y el modelo de nombres
# descargado (python instalador/descargar_modelo.py). Uso, desde la carpeta del proyecto:
#   bash instalador/empaquetar_mac_linux.sh
# Lo usa la compilación automática de GitHub (.github/workflows/instalador.yml) y sirve igual en un Mac
# o un PC con Linux.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python}"
VER="$("$PY" -c 'import anonimizador; print(anonimizador.__version__)')"
SISTEMA="$(uname -s)"
ARQ="$(uname -m)"   # arm64 (Apple Silicon), x86_64 (Intel / PC)

echo "== Anonimizador $VER para $SISTEMA $ARQ"

ARGS=(--noconfirm --clean --windowed --name Anonimizador
      --add-data "icono.ico:." --add-data "icono.png:." --add-data "tessdata:tessdata"
      --collect-all pptx --collect-all extract_msg --collect-data cv2
      --collect-all customtkinter --collect-all tkinterdnd2 --hidden-import PIL._tkinter_finder
      --add-data "modelo_nombres:modelo_nombres" --collect-all onnxruntime --collect-all tokenizers
      --exclude-module spacy --exclude-module thinc --exclude-module torch --exclude-module tensorflow
      --exclude-module matplotlib --exclude-module pytest --exclude-module skimage)

if [ "$SISTEMA" = "Darwin" ]; then
  # PyInstaller convierte el PNG en el icono .icns de macOS (usa Pillow)
  ARGS+=(--icon icono.png --osx-bundle-identifier io.github.jesusfernandezgomez.anonimizador)
fi

"$PY" -m PyInstaller "${ARGS[@]}" Anonimizador.pyw

if [ "$SISTEMA" = "Darwin" ]; then
  APPDIR="dist/Anonimizador.app"
  PROGRAMA="$APPDIR/Contents/MacOS/Anonimizador"
  LICENCIAS="$APPDIR/Contents/Resources/licencias"
else
  APPDIR="dist/Anonimizador"
  PROGRAMA="$APPDIR/Anonimizador"
  LICENCIAS="$APPDIR/licencias"
fi

echo "== Licencias de los componentes incluidos"
"$PY" instalador/recoger_licencias.py "$LICENCIAS"
N="$(find "$LICENCIAS" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')"
echo "$N componentes"
[ "$N" -ge 20 ] || { echo "Faltan licencias"; exit 1; }

if [ "$SISTEMA" = "Darwin" ]; then
  echo "== Datos del paquete .app (versión, nombre, pantallas Retina, modo oscuro)"
  PLIST="$APPDIR/Contents/Info.plist"
  plutil -replace CFBundleShortVersionString -string "$VER" "$PLIST"
  plutil -replace CFBundleVersion -string "$VER" "$PLIST"
  plutil -replace CFBundleDisplayName -string "Anonimizador" "$PLIST"
  plutil -replace NSHighResolutionCapable -bool true "$PLIST"
  # Versión mínima de macOS: la más alta que exige alguna de las bibliotecas incluidas
  MINIMA="$(find "$APPDIR" -type f \( -name "*.so" -o -name "*.dylib" -o -perm -u+x \) -exec otool -l {} \; 2>/dev/null \
            | awk '/LC_BUILD_VERSION/{f=1} f&&/minos/{print $2; f=0}' | sort -V | tail -1)"
  MINIMA="${MINIMA:-11.0}"
  echo "macOS mínimo: $MINIMA"
  plutil -replace LSMinimumSystemVersion -string "$MINIMA" "$PLIST"
  plutil -replace NSHumanReadableCopyright -string "AGPL-3.0-or-later · jesusFernandezGomez y colaboradores" "$PLIST"
  # Firma «ad hoc» (sin certificado de Apple): obligatoria para que el Mac con chip Apple lo ejecute.
  # No sustituye a la firma de un desarrollador identificado: la primera vez hay que permitir abrirlo.
  codesign --force --deep --sign - "$APPDIR"
  codesign --verify --deep --strict "$APPDIR"
fi

echo "== Autoprueba del programa empaquetado"
AUTOTEST="${RUNNER_TEMP:-${TMPDIR:-/tmp}}/anonimizador_autotest"
if ! "$PROGRAMA" --autotest "$AUTOTEST"; then
  cat "$AUTOTEST/autotest_resultado.txt" || true
  echo "La autoprueba ha fallado"; exit 1
fi
cat "$AUTOTEST/autotest_resultado.txt"

echo "== Prueba de la ventana"
VENTANA="${RUNNER_TEMP:-${TMPDIR:-/tmp}}/anonimizador_ventana.txt"
if [ "$SISTEMA" = "Darwin" ] || [ -n "${DISPLAY:-}" ]; then
  "$PROGRAMA" --prueba-ventana "$VENTANA"
  cat "$VENTANA"
elif command -v xvfb-run >/dev/null; then
  xvfb-run -a -s "-screen 0 1280x900x24" "$PROGRAMA" --prueba-ventana "$VENTANA"
  cat "$VENTANA"
else
  echo "(sin pantalla ni xvfb-run: no se prueba la ventana)"
fi

mkdir -p dist
if [ "$SISTEMA" = "Darwin" ]; then
  echo "== Imagen de disco .dmg"
  NOMBRE="Anonimizador_Mac_${ARQ}_${VER}"
  RAIZ_DMG="dist/dmg"
  rm -rf "$RAIZ_DMG"; mkdir -p "$RAIZ_DMG"
  cp -R "$APPDIR" "$RAIZ_DMG/"
  ln -s /Applications "$RAIZ_DMG/Aplicaciones"
  cp instalador/LEEME_mac.txt "$RAIZ_DMG/LEEME - Cómo abrirlo la primera vez.txt"
  cp LICENSE "$RAIZ_DMG/LICENSE.txt"
  cp instalador/CONDICIONES.txt "$RAIZ_DMG/AVISO_LEGAL.txt"
  rm -f "dist/$NOMBRE.dmg"
  hdiutil create -volname "Anonimizador $VER" -srcfolder "$RAIZ_DMG" -ov -format UDZO "dist/$NOMBRE.dmg"
  ls -la "dist/$NOMBRE.dmg"
else
  NOMBRE="Anonimizador_Linux_${ARQ}_${VER}"

  echo "== Carpeta comprimida .tar.gz"
  CARPETA="dist/linux/$NOMBRE"
  rm -rf "dist/linux"; mkdir -p "$CARPETA"
  cp -R "$APPDIR"/. "$CARPETA/"
  cp icono.png "$CARPETA/icono.png"
  cp instalador/linux/instalar.sh "$CARPETA/instalar.sh"
  cp instalador/linux/LEEME_linux.txt "$CARPETA/LEEME.txt"
  cp LICENSE "$CARPETA/LICENSE.txt"
  cp instalador/CONDICIONES.txt "$CARPETA/AVISO_LEGAL.txt"
  cp LICENCIAS_TERCEROS.md "$CARPETA/LICENCIAS_TERCEROS.txt"
  chmod +x "$CARPETA/instalar.sh" "$CARPETA/Anonimizador"
  tar -C dist/linux -czf "dist/$NOMBRE.tar.gz" "$NOMBRE"
  ls -la "dist/$NOMBRE.tar.gz"

  echo "== AppImage"
  APPIMG="dist/AppDir"
  rm -rf "$APPIMG"; mkdir -p "$APPIMG/usr/lib"
  cp -R "$APPDIR" "$APPIMG/usr/lib/anonimizador"
  cp instalador/linux/AppRun "$APPIMG/AppRun"; chmod +x "$APPIMG/AppRun"
  cp instalador/linux/anonimizador.desktop "$APPIMG/anonimizador.desktop"
  sed -i "s/^X-AppImage-Version=.*/X-AppImage-Version=$VER/" "$APPIMG/anonimizador.desktop"
  cp icono.png "$APPIMG/anonimizador.png"
  ln -s anonimizador.png "$APPIMG/.DirIcon"
  HERRAMIENTA="${APPIMAGETOOL:-}"
  if [ -z "$HERRAMIENTA" ]; then
    HERRAMIENTA="dist/appimagetool"
    curl -fsSL -o "$HERRAMIENTA" \
      "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-${ARQ}.AppImage"
    chmod +x "$HERRAMIENTA"
  fi
  ARCH="$ARQ" APPIMAGE_EXTRACT_AND_RUN=1 "$HERRAMIENTA" --no-appstream "$APPIMG" "dist/$NOMBRE.AppImage"
  chmod +x "dist/$NOMBRE.AppImage"
  echo "== Autoprueba del AppImage"
  APPIMAGE_EXTRACT_AND_RUN=1 "dist/$NOMBRE.AppImage" --autotest "$AUTOTEST-appimage" >/dev/null
  tail -1 "$AUTOTEST-appimage/autotest_resultado.txt"
  ls -la "dist/$NOMBRE.AppImage"
fi
echo "== Listo"
