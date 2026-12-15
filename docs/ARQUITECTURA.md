# Cómo está hecho el Anonimizador

Esta guía explica cómo funciona el programa por dentro: qué hace cada módulo, cómo se detectan los datos
y cómo se sustituyen en cada formato sin estropear el documento. Para instalar el entorno, ejecutar las
pruebas y compilar el instalador, consulta [CONTRIBUTING.md](../CONTRIBUTING.md).

*English summary: a local, offline document anonymizer. `detectores.py` finds personal data (regular
expressions with checksum validation, name lists and a local RoBERTa NER model run through ONNX Runtime);
`Anonimizador` keeps a consistent mapping from each value to its label or pseudonym; `procesadores.py`
rewrites each file format in place, preserving its layout; `comprobacion.py` re-scans the saved files;
`app.py` is the customtkinter GUI.*

## Principios

- **Todo en local.** Ningún documento ni texto sale del equipo. La única conexión opcional es la comprobación
  de versiones nuevas (`actualizaciones.py`), que solo lee la página pública de versiones de GitHub.
- **Mismo dato, misma sustitución.** Si «Ana Ruiz» aparece en tres archivos, en los tres es `[PERSONA_1]`
  (o el mismo seudónimo). Así la IA entiende quién es quién y la respuesta se puede restaurar.
- **Borrar de verdad.** En un PDF no se pone un recuadro encima: se elimina el texto y los píxeles de debajo.
  En Office se eliminan también comentarios, control de cambios, propiedades y otras partes ocultas.
- **El usuario decide.** Antes de guardar se revisa todo lo detectado; lo desmarcado se deja tal cual.

## Módulos

| Archivo | Qué hace |
|---|---|
| `anonimizador/app.py` | Interfaz (customtkinter): pestañas Documentos, Texto rápido y Restaurar; trabajo en segundo plano. |
| `anonimizador/detectores.py` | Detección de datos (`detectar`), `Anonimizador` (tabla de correspondencias) y `Restaurador`. |
| `anonimizador/ner_onnx.py` | Ejecuta el modelo RoBERTa-BNE de nombres con ONNX Runtime, sin PyTorch. |
| `anonimizador/nombres.py` | Listas de nombres, apellidos y tratamientos frecuentes. |
| `anonimizador/seudonimos.py` | Seudónimos realistas y válidos (DNI con letra correcta, IBAN con control...) que no son de nadie. |
| `anonimizador/procesadores.py` | Un procesador por formato: PDF, Word, Excel, PowerPoint, OpenDocument, correo, CSV y texto. |
| `anonimizador/limpieza.py` | Elimina datos ocultos: control de cambios, comentarios, texto y hojas ocultas, enlaces... |
| `anonimizador/imagenes.py` | Imágenes: OCR local (Tesseract), caras (OpenCV) y firmas; genera la imagen que sustituye a la original. |
| `anonimizador/comprobacion.py` | Comprobación final: vuelve a leer los archivos guardados por si algo se ha escapado. |
| `anonimizador/informe.py` | Informe de anonimización en PDF (para el registro de actividades del RGPD). |
| `anonimizador/actualizaciones.py` | Aviso opcional de versiones nuevas. |
| `anonimizador/i18n.py` | Textos de la interfaz en español e inglés. |
| `anonimizador/autotest.py` | `Anonimizador.exe --autotest`: prueba completa del programa ya instalado. |

## El recorrido de un documento

```
archivos ──► 1. análisis ──► 2. revisión ──► 3. guardado ──► comprobación final ──► clave + informe
            (carpeta temporal)  (tabla)      (carpeta destino)
```

1. **Análisis.** `App.analizar` crea un `Anonimizador` con los ajustes de la ventana y, en un hilo aparte
   (`App._trabajo`, fase `analisis`), procesa cada archivo hacia una carpeta temporal. Así se llenan la
   tabla de correspondencias y los contadores que se muestran en la revisión.
2. **Revisión.** La tabla muestra cada dato distinto, su tipo, su sustitución, cuántas veces aparece y en
   qué archivos. Lo desmarcado pasa a `Anonimizador.excluidas_claves` (con `excluir`). Las listas
   «Ocultar siempre» y «No ocultar nunca» se guardan en la configuración y se aplican en los siguientes usos.
3. **Guardado.** Fase `guardar`: se vuelven a procesar los originales con el mismo `Anonimizador`, que ya
   tiene las etiquetas asignadas y las exclusiones, y se escriben en la carpeta de destino con el sufijo
   `_anonimizado`.
4. **Comprobación final** (`comprobacion.comprobar`): se leen otra vez los archivos guardados, incluidas las
   partes que no se ven (comentarios, propiedades, enlaces, textos alternativos), buscando datos detectables
   o valores originales que sigan apareciendo tal cual. Si encuentra algo, el usuario puede ocultarlo y
   volver a guardar (`Anonimizador.forzados`).
5. **Clave e informe.** En los modos reversibles se guarda la tabla de correspondencias en la carpeta de datos
   del usuario (`%APPDATA%\Anonimizador\claves`), fuera de la carpeta de los documentos para que no se suba
   por error. El informe PDF resume qué se ocultó, sin mostrar los datos completos.

La interfaz de tkinter solo se puede tocar desde el hilo principal. Por eso los hilos de trabajo no cambian
la ventana: dejan mensajes en `App.cola` (`("estado", ...)`, `("analisis", ...)`, `("guardar", ...)`...) y
`App._revisar_cola` los recoge cada 120 ms.

La carpeta temporal se borra al volver a analizar y al cerrar el programa; al arrancar se borran también las
que hayan quedado de sesiones que se cerraron de golpe (`limpiar_temporales_antiguos`). Si un archivo falla a
mitad de proceso, `anonimizar_archivo` borra lo que hubiera escrito, porque podría contener datos sin ocultar.

## Detección (`detectores.detectar`)

Para cada texto (un párrafo, una página, una celda) se juntan los hallazgos de varias fuentes y luego se
resuelven los solapamientos:

1. **Datos con formato fijo**: expresiones regulares de `PATRONES` (correo, IBAN, tarjeta, NSS, DNI/NIE, CIF,
   teléfonos, IP, matrícula, direcciones, códigos postales, fechas, documentos extranjeros...). Los que tienen
   dígito de control se validan (`_valida_dni`, `_valida_iban`, `_valida_luhn`, `_valida_nss`), así un número
   cualquiera de 8 cifras con letra no se toma por un DNI.
2. **Datos por contexto**: `PATRONES_CONTEXTO` busca valores detrás de una etiqueta («Nº de historia clínica»,
   «fecha de nacimiento», «pasaporte», «colegiado», «expediente»...).
3. **Nombres de personas**, en dos capas:
   - reglas (`_detecta_nombres`): tratamientos («D.», «Sra.»), etiquetas y secuencias de nombres y apellidos
     de las listas de `nombres.py`;
   - IA local (`DetectorNombresTransformer`): el modelo RoBERTa-BNE propone personas y `_valorar` descarta las
     que no tienen forma de nombre. Después `_recortar_persona` quita palabras pegadas que no son del nombre y
     `no_es_persona` filtra lugares, fiestas, calles, hospitales o empresas con nombre de persona.
4. **Listas del usuario**: «Ocultar siempre» (tipo `PERSONALIZADO`) y los datos forzados tras la comprobación
   final; «No ocultar nunca» quita cualquier hallazgo con ese texto.
5. **Solapamientos**: gana lo forzado, luego lo personalizado y los datos con validación, y a igualdad el
   hallazgo más largo.

Las cifras de acierto de esta detección se miden en cada versión con textos inventados; ver
[PRECISION.md](PRECISION.md) y `tests/precision/`.

### El modelo de nombres

`ner_onnx.NerOnnx` carga `modelo_nombres/` (RoBERTa-BNE CAPITEL NER «plus», Apache-2.0, conversión ONNX
cuantizada de unos 125 MB). El modelo no se guarda en el repositorio: `instalador/descargar_modelo.py` lo
descarga de una revisión fija de Hugging Face y comprueba la huella SHA-256 de cada archivo. El texto se procesa
línea a línea (para no mezclar celdas de una tabla) y en ventanas de 510 tokens. Si el modelo no está, el
programa usa spaCy si está instalado y, si no, solo las reglas.

## Sustitución (`Anonimizador.etiqueta`)

`Anonimizador._clave` normaliza cada dato (sin tildes, en minúsculas y, en números, sin espacios ni guiones),
de modo que «612 34 56 78» y «612345678» son el mismo teléfono. La primera vez que aparece un dato recibe una
etiqueta `[TIPO_n]`; según el modo, en el documento se escribe:

| Modo | Se escribe | Reversible |
|---|---|---|
| `etiqueta` | `[PERSONA_1]`, `[DNI_1]`... | Sí, con la clave |
| `seudonimo` | «Lucía Romero Vidal», un DNI inventado con letra válida... (`seudonimos.py`) | Sí, con la clave |
| `tachado` | `████████` | No |

Los seudónimos nunca coinciden con un dato real del lote, no se repiten y, cuando es posible, no pueden ser de
nadie: correos en `example.com`, IP de documentación, tarjetas de pruebas, IBAN con un código de banco
inexistente.

**Restaurar** es la operación inversa: `Restaurador` tiene la misma interfaz que `Anonimizador`, pero busca
etiquetas y seudónimos de la clave y pone el dato real. Por eso los mismos procesadores sirven para restaurar
un Word o un Excel devuelto por la IA.

## Cada formato (`procesadores.py`)

Todos los procesadores reciben `(ruta_entrada, ruta_salida, anonimizador, avisos)` y están registrados en
`PROCESADORES`. `anonimizar_archivo` elige el que toca.

- **PDF** (`anonimizar_pdf`, con PyMuPDF 1.26): se extrae el texto de cada página (con OCR si es escaneada),
  se detectan los datos y se buscan sus rectángulos solo en palabras completas (`_limite_de_palabra`). Cada
  zona se marca como *redacción*, que elimina el texto y los píxeles de debajo pero no las líneas ni los
  fondos de las tablas (`PDF_REDACT_LINE_ART_NONE`). Después se escribe la sustitución con la fuente, el
  tamaño, el color y la línea base del texto original (`_estilo_original`, `_marcar`), reduciendo la letra si
  no cabe. Las páginas leídas con OCR reciben una capa de texto invisible para que la IA pueda leerlas.
  PyMuPDF 2.x desplaza el texto al aplicar las redacciones; por eso la versión está fijada.
- **Word, PowerPoint, OpenDocument**: se trabaja sobre el XML. Un mismo dato puede estar repartido en varios
  trozos con formato distinto (`<w:t>`), así que `_reemplazar_en_huecos` junta el texto del párrafo, detecta y
  reparte la sustitución entre los trozos sin perder el formato. Se revisan encabezados, pies, notas,
  comentarios, notas del orador, propiedades e imágenes.
- **Excel** (openpyxl): se anonimiza el contenido de cada celda y, si el encabezado de la columna indica un
  dato personal («Nombre», «DNI», «Teléfono»...), la columna entera (`_tipo_por_cabecera`). Las fórmulas no se
  tocan y en `.xlsm` se conservan las macros.
- **Correo** (`.eml`, y `.msg` de Outlook convertido a `.eml`): cabeceras de remitente y destinatarios, asunto,
  cuerpo en texto y HTML, y los adjuntos de formatos admitidos, que se anonimizan con su procesador.
- **CSV y texto**: se detecta la codificación y, en CSV, el separador y las columnas personales.

Las imágenes (fotos con caras, firmas, documentos escaneados con datos) se analizan en `imagenes.py`. En PDF se
tapan con una redacción; en Word, PowerPoint y OpenDocument se sustituyen por una imagen del mismo tamaño con el
texto «IMAGEN n OCULTA».

## Interfaz y textos

Los textos se escriben en español en el código y se pasan por `_()` (`i18n.py`). Para añadir o cambiar un
texto, añade su traducción al diccionario `EN`; `tests/test_i18n.py` falla si alguno no la tiene. No uses `_`
como nombre de variable en `app.py`, porque taparía la función de traducción (también lo comprueba una prueba).

## Datos del usuario

Se guardan en `%APPDATA%\Anonimizador` (en la versión portable, en la subcarpeta `datos`):

- `config.json`: ajustes y listas «Ocultar siempre» / «No ocultar nunca»;
- `claves/`: tablas de correspondencias para restaurar (contienen los datos reales);
- `anonimizador.log`: registro de errores técnicos (trazas de Python), para diagnosticar fallos.
