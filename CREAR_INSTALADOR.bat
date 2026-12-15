@echo off
chcp 65001 >nul
title Creando el instalador del Anonimizador...
cd /d "%~dp0"
echo ============================================================
echo   Crea el instalador del Anonimizador (solo hace falta 1 vez)
echo   Usa Internet SOLO ahora, para descargar los componentes.
echo   El programa instalado funciona 100%% sin conexion.
echo ============================================================
echo.

set "PY="
where py >nul 2>nul && (py -3.12 -c "import tkinter" >nul 2>nul && set "PY=py -3.12")
if not defined PY (where py >nul 2>nul && (py -3.11 -c "import tkinter" >nul 2>nul && set "PY=py -3.11"))
if not defined PY (where python >nul 2>nul && (python -c "import sys,tkinter; sys.exit(0 if sys.version_info[:2] in ((3,11),(3,12)) else 1)" >nul 2>nul && set "PY=python"))
if not defined PY (
  echo No se ha encontrado Python 3.12. Instalandolo con winget...
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
  echo.
  echo Python instalado. CIERRA esta ventana y vuelve a hacer doble clic en CREAR_INSTALADOR.bat
  pause
  exit /b
)
echo [1/5] Usando %PY%

if not exist .venv (%PY% -m venv .venv || goto :error)
call .venv\Scripts\activate.bat
echo [2/5] Instalando componentes...
python -m pip install --upgrade pip >nul || goto :error
pip install -r requirements.txt || goto :error
pip install https://github.com/explosion/spacy-models/releases/download/es_core_news_md-3.8.0/es_core_news_md-3.8.0-py3-none-any.whl || goto :error
pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl || goto :error
pip install https://github.com/explosion/spacy-models/releases/download/ca_core_news_sm-3.8.0/ca_core_news_sm-3.8.0-py3-none-any.whl || goto :error

echo [3/5] Ejecutando las pruebas automaticas...
python -m pytest -q tests || goto :error

echo [4/5] Empaquetando el programa (tarda unos minutos)...
python instalador\version_info.py || goto :error
pyinstaller --noconfirm --clean --windowed --name Anonimizador --icon icono.ico --version-file instalador\version_info.txt ^
  --add-data "icono.ico;." --add-data "icono.png;." --add-data "tessdata;tessdata" ^
  --collect-all pptx --collect-all extract_msg --collect-data cv2 ^
  --collect-all customtkinter --collect-all tkinterdnd2 --hidden-import PIL._tkinter_finder ^
  --collect-all es_core_news_md --collect-all en_core_web_sm --collect-all ca_core_news_sm --collect-all spacy --collect-all thinc ^
  --collect-all srsly --collect-all blis --collect-all cymem --collect-all preshed --collect-all murmurhash ^
  --collect-all langcodes --collect-all language_data ^
  --exclude-module torch --exclude-module tensorflow --exclude-module matplotlib --exclude-module pytest --exclude-module skimage ^
  Anonimizador.pyw || goto :error

echo Comprobando el programa empaquetado...
start "" /wait "dist\Anonimizador\Anonimizador.exe" --autotest "%TEMP%\anonimizador_autotest"
if errorlevel 1 (type "%TEMP%\anonimizador_autotest\autotest_resultado.txt" & goto :error)
type "%TEMP%\anonimizador_autotest\autotest_resultado.txt"
echo.
echo [5/5] Creando el instalador...
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  winget install -e --id JRSoftware.InnoSetup --scope user --accept-package-agreements --accept-source-agreements
  set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
)
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" (
  "%ISCC%" /Q instalador\Anonimizador.iss || goto :error
  echo.
  echo ============================================================
  echo   LISTO. Instalador creado en la carpeta dist:
  echo   Anonimizador_Setup_4.3.1.exe  ^(doble clic para instalar^)
  echo ============================================================
) else (
  echo No se pudo instalar Inno Setup. El programa funciona igualmente desde:
  echo   %~dp0dist\Anonimizador\Anonimizador.exe
)
start "" "%~dp0dist"
pause
exit /b

:error
echo.
echo Ha habido un error. Copia el texto de esta ventana y pasaselo a Claude.
pause
exit /b 1
