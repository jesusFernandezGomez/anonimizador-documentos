# Cómo colaborar

Gracias por querer mejorar el Anonimizador. Esta guía explica cómo preparar el entorno, ejecutar las pruebas y
compilar el instalador. Para entender cómo funciona el código por dentro, empieza por
[docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) y la [documentación de ingeniería](docs/ingenieria/README.md).

*English summary: install Python 3.12, `pip install -r requirements.txt`, download the name model with
`python instalador/descargar_modelo.py`, run `python -m pytest -q tests`, and start the app with
`python Anonimizador.pyw`. Never commit real documents or personal data; use made-up examples only.*

## Regla de oro: nunca datos reales

Es una herramienta de privacidad. **No subas nunca documentos, capturas ni textos con datos personales reales**:
ni en el código, ni en las pruebas, ni en un aviso de fallo. Usa siempre datos inventados (como los de
`tests/precision/corpus.py`). Si encuentras un caso en que el programa deja datos a la vista, avisa en privado
como explica [SECURITY.md](SECURITY.md).

## Preparar el entorno

Hace falta **Python 3.12** (también vale 3.11) con tkinter. En Windows:

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python instalador\descargar_modelo.py
```

En Linux o macOS es igual, con `python3.12 -m venv .venv` y `source .venv/bin/activate` (en Linux puede hacer
falta el paquete `python3-tk`).

`descargar_modelo.py` baja el modelo de nombres (unos 125 MB) a `modelo_nombres/`, de una revisión fija y
comprobando la huella de cada archivo. Esa carpeta no se sube al repositorio. Sin el modelo el programa funciona
igual, pero detecta los nombres solo con reglas. Los datos del OCR (`tessdata/`) sí están en el repositorio.

## Abrir el programa

```bat
python Anonimizador.pyw
```

Variables de entorno útiles mientras desarrollas:

| Variable | Para qué |
|---|---|
| `ANONIMIZADOR_IDIOMA=en` | Abrir la interfaz en inglés (o `es`) sin tocar la configuración. |
| `ANONIMIZADOR_SIN_ACTUALIZACIONES=1` | No buscar versiones nuevas. |
| `ANONIMIZADOR_MODELO=ruta` | Usar el modelo de nombres de otra carpeta. |
| `APPDATA=carpeta` | Usar otra carpeta de configuración y claves (para no mezclar pruebas con tus datos). |

## Pruebas

```bat
python -m pytest -q tests
```

- Las pruebas crean sus propios documentos inventados; no necesitan archivos externos.
- Si cambias la detección, ejecuta también el informe de precisión y compara con el de la versión anterior:

  ```bat
  python tests\precision\medir.py
  python tests\precision\medir.py --comparar   :: compara las alternativas de detector de nombres
  ```

  El informe que se publica con cada versión ([docs/PRECISION.md](docs/PRECISION.md)) sale de aquí.
- `python -m anonimizador.app --autotest` hace la prueba completa del programa (la misma que se ejecuta con el
  `.exe` ya empaquetado).
- Si añades un texto a la interfaz, pásalo por `_()` y añade su traducción a `anonimizador/i18n.py`;
  `tests/test_i18n.py` comprueba que no falte ninguna.

## Compilar el instalador

En Windows, doble clic en `CREAR_INSTALADOR.bat`. Instala lo necesario en `.venv`, descarga el modelo, ejecuta
las pruebas, empaqueta con PyInstaller, hace la autoprueba del programa empaquetado, copia las licencias de
todos los componentes (`instalador/recoger_licencias.py`) y crea `dist\Anonimizador_Setup_<versión>.exe` con
Inno Setup.

En macOS o Linux, `bash instalador/empaquetar_mac_linux.sh` hace lo mismo y crea un `.dmg` (Mac) o un
`.AppImage` y un `.tar.gz` (Linux). Los códigos que solo cambian según el sistema (carpeta de datos, letra,
atajos ⌘, idioma de macOS) están en `anonimizador/plataforma.py`.

Las versiones publicadas las compila GitHub Actions (`.github/workflows/instalador.yml`) en Windows, macOS
(chip Apple e Intel) y Linux a la vez: mismo proceso, más la versión portable (zip), las huellas `.sha256` y el
informe de precisión. El paquete de Mac se firma «ad hoc» (sin certificado de Apple), así que el usuario tiene
que permitirlo la primera vez en *Privacidad y seguridad*. Con «prueba» como versión, los paquetes y una captura
de la ventana en cada sistema quedan en los artefactos de la ejecución, sin publicar nada. Se lanza a mano desde
la pestaña *Actions* indicando la versión (por ejemplo `v4.8.0`), y las notas de la versión se toman de
`.github/notas/<versión>.md`.

Para publicar una versión nueva:

1. Cambia el número de versión en `anonimizador/__init__.py`, `instalador/Anonimizador.iss`,
   `CREAR_INSTALADOR.bat`, `LEEME.txt`, los README y `.github/ISSUE_TEMPLATE/fallo.yml`.
2. Añade las novedades a `LEEME.txt` y crea `.github/notas/v<versión>.md`.
3. Lanza el flujo «instalador» con esa versión.

## Estilo del código

- Nombres, comentarios y textos en español, como el resto del proyecto.
- Cada archivo empieza con la cabecera de copyright y `SPDX-License-Identifier: AGPL-3.0-or-later`.
- Las funciones con lógica no evidente llevan una docstring que explica qué hace y por qué.
- Nada debe conectarse a Internet al procesar documentos.
- `PyMuPDF` está fijado en 1.26.x: la 2.x desplaza el texto al aplicar las redacciones en PDF.

## Seguridad de las dependencias

El flujo `.github/workflows/seguridad.yml` revisa cada lunes, con `pip-audit`, si alguna librería que va dentro
del programa tiene una vulnerabilidad conocida. Si encuentra alguna, falla y GitHub avisa por correo.
Se exceptúa temporalmente CVE-2026-137940 de Pillow: no hay versión corregida y el programa no usa la API
`ImageMath` afectada. Cuando se publique una corrección, actualiza el requisito de Pillow y elimina la excepción.

## Licencia

Al contribuir aceptas que tu aportación se publique bajo la licencia del proyecto,
[GNU AGPL-3.0 o posterior](LICENSE). Si añades una dependencia, comprueba que su licencia sea compatible y
añádela a [LICENCIAS_TERCEROS.md](LICENCIAS_TERCEROS.md).
