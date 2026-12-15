# 6. Registro de decisiones de diseño

Cada decisión sigue el formato habitual de los ADR (*Architecture Decision Records*): contexto, decisión,
alternativas y consecuencias. Las decisiones no se borran: si una cambia, se marca como sustituida.

---

## ADR-01 · Procesamiento 100 % local

**Estado:** aceptada (4.2).

**Contexto:** el objetivo es evitar que los datos personales lleguen a servicios externos. Un servicio en la nube
para anonimizar sería, en sí mismo, un envío de datos.

**Decisión:** todo el procesado, incluidos el OCR y la IA de nombres, se ejecuta en el equipo del usuario.

**Alternativas:** API de detección en la nube (más precisa, pero contradice el propósito); servidor propio.

**Consecuencias:** el instalador es grande (modelo de IA, OCR); la precisión depende de modelos que caben en un PC.

---

## ADR-02 · Python con customtkinter y PyInstaller

**Estado:** aceptada (4.2).

**Contexto:** hacen falta librerías maduras para PDF, Office y OCR, y una interfaz de escritorio sencilla.

**Decisión:** Python 3.12, interfaz con customtkinter, empaquetado en modo carpeta con PyInstaller e instalador con
Inno Setup (sin permisos de administrador).

**Alternativas:** .NET (peores librerías libres para PDF y Office); Electron (más pesado, sin ventaja en el
procesado); un solo `.exe` de PyInstaller (se descomprime en la temporal en cada arranque: más lento y deja
archivos en la temporal).

**Consecuencias:** un ejecutable de unos 190 MB; tkinter obliga a hacer el trabajo pesado en hilos aparte.

---

## ADR-03 · PyMuPDF y licencia AGPL

**Estado:** aceptada (4.2.1).

**Contexto:** se necesita borrar de verdad el contenido de un PDF (redacción), no taparlo, y leer PDF escaneados.

**Decisión:** PyMuPDF, que permite redacciones reales y OCR con Tesseract. Como PyMuPDF es AGPL-3.0, el programa se
publica como AGPL-3.0-or-later.

**Alternativas:** pypdf o pdfplumber (no hacen redacción real); licencia comercial de Artifex (de pago).

**Consecuencias:** el código fuente tiene que estar disponible para quien reciba el programa (lo está en GitHub);
todas las dependencias deben ser compatibles con la AGPL.

---

## ADR-04 · Revisión obligatoria en dos pasadas

**Estado:** aceptada (4.2).

**Contexto:** la detección automática tiene falsos positivos y falsos negativos; el usuario debe poder corregirla
antes de que se escriba nada en su carpeta.

**Decisión:** una pasada de análisis hacia una carpeta temporal, la revisión, y una segunda pasada de guardado con
el mismo `Anonimizador` (que conserva etiquetas y exclusiones).

**Alternativas:** guardar directamente y revisar después (riesgo de subir un archivo sin revisar); revisar solo
sobre el texto extraído (la sustitución final podría no coincidir).

**Consecuencias:** cada archivo se procesa dos veces; a cambio, lo revisado es exactamente lo que se guarda.

---

## ADR-05 · Etiquetas reversibles y clave fuera de la carpeta de documentos

**Estado:** aceptada (4.2), ampliada con seudónimos (4.3).

**Contexto:** el usuario quiere que la IA entienda quién es quién y poder recuperar los datos en su respuesta.

**Decisión:** sustituciones coherentes (`[PERSONA_1]` o un seudónimo) y una tabla de correspondencias guardada en el
perfil del usuario, no junto a los documentos.

**Alternativas:** tachado siempre (la IA pierde el sentido del documento); guardar la clave junto al documento
(riesgo de subirla con él).

**Consecuencias:** las claves contienen datos reales sin cifrar (ver A-06 en [05-riesgos-y-seguridad.md](05-riesgos-y-seguridad.md)).

---

## ADR-06 · Modelo de nombres RoBERTa-BNE con ONNX Runtime

**Estado:** aceptada (4.6); sustituye al uso de spaCy como detector principal.

**Contexto:** spaCy encontraba el 93 % de los nombres y solo el 82 % de los poco comunes.

**Decisión:** RoBERTa-BNE CAPITEL NER «plus» (PlanTL-GOB-ES / BSC, Apache-2.0), en su conversión ONNX cuantizada,
ejecutado con ONNX Runtime y tokenizers, sin PyTorch. Se mantienen los filtros por reglas sobre sus resultados.

**Alternativas medidas** con el mismo corpus (345 nombres):

| Detector | Cobertura | Nombres poco comunes | Precisión | Tiempo |
|---|---:|---:|---:|---:|
| spaCy `es_core_news_md` + filtros | 93,0 % | 81,8 % | 98,1 % | 3,5 s |
| **RoBERTa-BNE ONNX + filtros** | **99,7 %** | **100 %** | 97,9 % | 9,6 s |
| Solo reglas | 80,9 % | – | 100 % | – |

**Consecuencias:** el instalador crece unos 17 MB y el análisis es algo más lento; el modelo no se versiona y se
descarga con huellas verificadas.

---

## ADR-07 · Reescritura del texto en PDF tras la redacción

**Estado:** aceptada (4.7).

**Contexto:** el texto de sustitución que pone PyMuPDF dentro de la redacción usaba otra letra, encogía y tapaba
con un recuadro gris; en tablas se borraban también líneas y cabeceras.

**Decisión:** redactar sin rellenar y sin tocar líneas ni fondos (`PDF_REDACT_LINE_ART_NONE`), y después escribir la
sustitución con la fuente, el tamaño, el color y la línea base del texto original. Solo se aceptan coincidencias de
palabras completas.

**Consecuencias:** el resultado se parece mucho más al original; las fuentes incrustadas no estándar se sustituyen
por la base 14 más parecida (sans, serif o mono).

---

## ADR-08 · Textos de la interfaz con una función `_()` y un diccionario

**Estado:** aceptada (4.7).

**Contexto:** hacía falta la interfaz en inglés sin añadir dependencias.

**Decisión:** los textos se escriben en español y se traducen con `_()` usando el diccionario `EN` de `i18n.py`; el
idioma se elige al arrancar y cambiarlo pide reiniciar.

**Alternativas:** gettext con archivos `.po`/`.mo` (más infraestructura para dos idiomas).

**Consecuencias:** una prueba comprueba que no falte ninguna traducción; añadir un tercer idioma supone añadir
otro diccionario.
