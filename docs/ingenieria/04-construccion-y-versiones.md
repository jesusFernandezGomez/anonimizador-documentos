# 4. Construcción, integración continua y versiones

## 4.1 Gestión de la configuración

| Elemento | Dónde |
|---|---|
| Código fuente, pruebas, documentación, datos de OCR (`tessdata/`) | Repositorio Git, rama `main`. |
| Modelo de nombres (125 MB) | No se versiona. `instalador/descargar_modelo.py` lo baja de una revisión fija de Hugging Face y verifica la huella SHA-256 de cada archivo. |
| Dependencias | `requirements.txt`. PyMuPDF fijado (`==1.26.7`); el resto con versión mínima. |
| Notas de cada versión | `.github/notas/v<versión>.md`. |
| Versiones publicadas | GitHub Releases, con etiqueta `v<versión>`. |

Las carpetas de resultados (`Anonimizados/`, `Restaurados/`), las claves (`clave_*.json`), los registros, el modelo y
`build/` y `dist/` están en `.gitignore`, para que nunca se suba por error un documento o una clave.

## 4.2 Numeración de versiones

Criterio, basado en [versionado semántico](https://semver.org/lang/es/) adaptado a una aplicación de escritorio:

- **MAYOR** (4.x): cambios que rompen la compatibilidad de las claves de restauración o de la configuración.
- **MENOR** (4.7): funciones nuevas visibles para el usuario.
- **PARCHE** (4.7.1): arreglos, documentación y cambios internos sin funciones nuevas.

El número aparece en `anonimizador/__init__.py`, `instalador/Anonimizador.iss`, `CREAR_INSTALADOR.bat`,
`LEEME.txt`, los README, la plantilla de fallos y la descripción del flujo. La aplicación lo lee de
`anonimizador.__version__` y el aviso de versiones nuevas compara con la etiqueta publicada más reciente.

## 4.3 Proceso de compilación

```mermaid
flowchart TD
    A[Instalar dependencias<br/>y descargar el modelo] --> B[Pruebas automáticas<br/>pytest]
    B --> C[Informe de precisión<br/>medir.py]
    C --> D[Metadatos de Windows<br/>version_info.py]
    D --> E[PyInstaller<br/>carpeta dist/Anonimizador]
    E --> F[Licencias de los componentes<br/>recoger_licencias.py]
    F --> G[Autoprueba del ejecutable<br/>--autotest]
    G --> H[Instalador<br/>Inno Setup]
    G --> I[Versión portable<br/>zip]
    H & I --> J[Huellas SHA-256]
    J --> K[Versión en GitHub<br/>notas + informe + archivos]
```

Cada paso detiene la compilación si falla. Los mismos pasos, salvo la publicación, están en
`CREAR_INSTALADOR.bat` para compilar a mano en un PC con Windows.

En macOS y Linux los pasos de empaquetado los hace `instalador/empaquetar_mac_linux.sh`: PyInstaller en modo
carpeta (`Anonimizador.app` en macOS), licencias, autoprueba, prueba de la ventana (`--prueba-ventana`: abre la
interfaz, comprueba Tk, la letra y el arrastrar y soltar, y la cierra) y el paquete final:

| Sistema | Paquete | Notas |
|---|---|---|
| macOS chip Apple (`macos-15`) | `Anonimizador_Mac_arm64_<v>.dmg` | Firma *ad hoc* (`codesign -s -`), sin certificado de Apple ni notarización: el usuario lo permite una vez en *Privacidad y seguridad*. La versión mínima de macOS se calcula a partir de las bibliotecas incluidas. |
| macOS Intel (`macos-15-intel`) | `Anonimizador_Mac_x86_64_<v>.dmg` | onnxruntime ya no publica versiones para Intel desde la 1.23, así que pip instala la 1.23.x. |
| Linux x86_64 (`ubuntu-22.04`) | `Anonimizador_Linux_x86_64_<v>.AppImage` y `.tar.gz` | Se compila en Ubuntu 22.04 para que funcione con glibc 2.35 o posterior. El `.tar.gz` lleva `instalar.sh` (menú de aplicaciones, solo el usuario actual). |

Lo que depende del sistema está en `anonimizador/plataforma.py`: carpeta de datos (`%APPDATA%`,
`~/Library/Application Support`, `$XDG_DATA_HOME`), letra de la interfaz, tecla de los atajos (⌘ en macOS) e
idioma del sistema en macOS (`AppleLanguages`, porque los programas abiertos desde el Finder no reciben `LANG`).

Opciones relevantes de PyInstaller: modo carpeta (no un único `.exe`, que se descomprimiría en la temporal en
cada arranque), sin consola, recopilación completa de `onnxruntime`, `tokenizers`, `customtkinter`,
`tkinterdnd2`, `pptx` y `extract_msg`, y exclusión de spaCy, PyTorch, TensorFlow, matplotlib y pytest para no
inflar el tamaño.

## 4.4 Integración continua (GitHub Actions)

| Flujo | Disparador | Qué hace |
|---|---|---|
| `instalador.yml` | A mano (*workflow_dispatch*) con la etiqueta de versión, o al publicar una versión | Compila en `windows-latest`, `macos-15`, `macos-15-intel` y `ubuntu-22.04` a la vez, ejecuta pruebas, informe y autoprueba, y publica instalador, portable, `.dmg`, `.AppImage`, `.tar.gz`, huellas e informe. Los paquetes de Mac y Linux se adjuntan al final, cuando la versión ya existe. Con la etiqueta `prueba` compila sin publicar y deja paquetes y capturas en los artefactos. |
| `seguridad.yml` | Cada lunes, al cambiar `requirements.txt` o a mano | `pip-audit` sobre las dependencias que van dentro del programa. Si encuentra una vulnerabilidad, falla y GitHub avisa por correo. |

La firma de código con SignPath está preparada en el flujo pero desactivada: solo se activa si existe la variable
`SIGNPATH_ORGANIZATION_ID`. La solicitud a SignPath Foundation fue rechazada, por lo que los ejecutables se
publican sin firmar, con su huella SHA-256 para comprobarlos.

## 4.5 Publicar una versión

1. Subir el número de versión en los archivos de 4.2.
2. Escribir las novedades en `LEEME.txt` y en `.github/notas/v<versión>.md` (formato: descarga, aviso de
   SmartScreen, novedades de esta y de las versiones anteriores).
3. Confirmar los cambios en `main` y lanzar el flujo «Crear instaladores (Windows, Mac y Linux)» con la
   etiqueta `v<versión>`.
4. Comprobar en la página de la versión que están los archivos: `Setup .exe`, `Portable .zip`, los dos `.dmg`
   de Mac, el `.AppImage` y el `.tar.gz` de Linux, la huella `.sha256` de cada uno e `informe_precision.md`.

Las versiones se publican como estables y la más reciente se marca como *latest*, que es la que consulta el aviso
de versiones nuevas.

## 4.6 Historial

| Versión | Contenido principal |
|---|---|
| 4.2.0 – 4.2.1 | Primera versión estable pública; limpieza de datos ocultos, comprobación final; licencia AGPL y aviso legal. |
| 4.3.0 – 4.3.1 | Seudónimos realistas, versión portable, README con capturas; vista previa más grande. |
| 4.4.0 | Aviso opcional de versiones nuevas. |
| 4.5.0 | Listas recordadas, correos .msg reales, menos falsos nombres. |
| 4.6.0 | Modelo de nombres RoBERTa-BNE (ONNX) e informe de precisión público. |
| 4.7.0 | PDF con el formato intacto, interfaz en inglés. |
| 4.7.1 | Código documentado, sin copias temporales olvidadas, licencias completas, revisión semanal de dependencias. |
