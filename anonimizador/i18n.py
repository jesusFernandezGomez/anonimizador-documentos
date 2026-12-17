"""Idioma de la interfaz (español / inglés).

Los textos se escriben en español en el código y se pasan por ``_()``. Si el idioma elegido es el inglés, ``_()``
devuelve la traducción de ``EN``; si falta alguna, se muestra el texto en español (nunca falla).

El idioma se guarda en la configuración («idioma»: "es" o "en"). Si no se ha elegido, se usa el del sistema:
español si el sistema (Windows, macOS o Linux) está en español, catalán, gallego o euskera, e inglés para cualquier otro idioma. La variable de
entorno ANONIMIZADOR_IDIOMA tiene prioridad (útil para pruebas).
"""
import locale
import os
import sys

from .plataforma import idioma_mac, texto_atajos

IDIOMAS = {"es": "Español", "en": "English"}
_actual = "es"

# Idiomas de Windows (LANGID primario) para los que se usa la interfaz en español
_LANGID_ES = {0x0A, 0x03, 0x56, 0x2D}  # español, catalán, gallego, euskera


def idioma_sistema() -> str:
    """«es» si Windows (o el entorno en Linux, o los ajustes de idioma de macOS) está en español, catalán, gallego o euskera; si no, «en»."""
    try:
        if sys.platform.startswith("win"):
            import ctypes
            lid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            return "es" if lid in _LANGID_ES else "en"
        loc = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG")
               or idioma_mac() or (locale.getlocale()[0] or ""))
        if not loc or loc.split(".")[0] in ("C", "POSIX"):
            return "es"
        return "es" if loc[:2].lower() in ("es", "ca", "gl", "eu") else "en"
    except Exception:
        return "es"


def establecer(idioma=None):
    """Fija el idioma: el de la variable de entorno, el guardado o el del sistema."""
    global _actual
    elegido = os.environ.get("ANONIMIZADOR_IDIOMA") or idioma or idioma_sistema()
    _actual = elegido if elegido in IDIOMAS else "es"
    return _actual


def actual() -> str:
    """Código del idioma de la interfaz en uso («es» o «en»)."""
    return _actual


def _(texto: str) -> str:
    """Traduce un texto de la interfaz al idioma actual. Si no hay traducción, devuelve el original.
    En macOS, los atajos «Ctrl» de los textos de ayuda se muestran como «⌘»."""
    if _actual == "en":
        texto = EN.get(texto, texto)
    return texto_atajos(texto)


def texto_reinicio(codigo: str) -> str:
    """Pregunta para reiniciar el programa, en el idioma recién elegido."""
    if codigo == "en":
        return "The interface will be shown in English after restarting the program.\n\nRestart now?"
    return "La interfaz se mostrará en español al reiniciar el programa.\n\n¿Reiniciar ahora?"


EN = {
    # --- valores de menús y botones
    "Todos los tipos": "All types",
    "Etiquetas": "Labels",
    "Seudónimos": "Pseudonyms",
    "Tachado": "Blackout",
    "Sistema": "System",
    "Claro": "Light",
    "Oscuro": "Dark",
    "Solo con datos": "Only with data",
    "Todas": "All",
    "No tocar": "Leave as is",
    "  Documentos  ": "  Documents  ",
    "  Texto rápido  ": "  Quick text  ",
    "  Restaurar respuesta de la IA  ": "  Restore the AI's answer  ",
    "General": "General",
    "Sanitario": "Healthcare",
    "Legal": "Legal",
    "RR. HH.": "HR",
    "Personalizado": "Custom",
    # --- categorías de datos
    "Nombres de personas": "People's names",
    "DNI / NIE": "Spanish ID (DNI / NIE)",
    "CIF de empresas": "Company tax ID (CIF)",
    "Correos electrónicos": "Email addresses",
    "Teléfonos": "Phone numbers",
    "Cuentas bancarias": "Bank accounts (IBAN)",
    "Tarjetas de crédito": "Credit cards",
    "Nº Seguridad Social": "Social Security no.",
    "Direcciones postales": "Postal addresses",
    "Códigos postales": "Postcodes",
    "Matrículas de coche": "Car number plates",
    "Direcciones IP": "IP addresses",
    "Fechas de nacimiento": "Dates of birth",
    "Pasaportes": "Passports",
    "Todas las fechas": "All dates",
    "Documentos extranjeros (SSN, NINO…)": "Foreign IDs (SSN, NINO…)",
    "Palabras de mi lista": "Words from my list",
    "Nº historia clínica / episodio": "Medical record / episode no.",
    "Tarjeta sanitaria (CIP/TSI)": "Health card (CIP/TSI)",
    "Nº de colegiado": "Professional licence no.",
    "Nº de procedimiento / expediente": "Case / file no.",
    "NIG judicial": "Court ID (NIG)",
    "Referencia catastral": "Land registry reference",
    "Nº de protocolo notarial": "Notarial record no.",
    "Nº de empleado": "Employee no.",
    "Salarios e importes de nómina": "Salaries and payroll amounts",
    "Código cuenta de cotización": "Employer contribution account",
    "Fotos, firmas e imágenes": "Photos, signatures and images",
    # --- ventana principal
    "{0} de documentos": "{0} – document anonymizer",
    "Anonimizador de documentos": "Document Anonymizer",
    "Prepara PDF, Word y Excel para subirlos a la IA sin datos personales  ·  100 % local: tus documentos no salen del PC":
        "Prepares PDF, Word and Excel files for AI tools without personal data  ·  100 % local: your documents never leave your PC",
    "Acerca de": "About",
    "?  Ayuda": "?  Help",
    "Listo": "Ready",
    "Cargando IA local de nombres…": "Loading local name AI…",
    "●  IA local de nombres activa": "●  Local name AI active",
    "IA local de nombres no instalada": "Local name AI not installed",
    "1. Elige los documentos": "1. Choose your documents",
    "2. Qué quieres ocultar": "2. What to hide",
    "Arrastra aquí archivos o carpetas": "Drop files or folders here",
    "Haz clic para elegir archivos": "Click to choose files",
    "o haz clic para buscarlos  ·  PDF, Word, Excel, PowerPoint, correos y más":
        "or click to browse  ·  PDF, Word, Excel, PowerPoint, emails and more",
    "Vaciar lista": "Clear list",
    "Guardar en:": "Save to:",
    "Cambiar…": "Change…",
    "Todavía no has añadido archivos": "No files added yet",
    "{0} archivo{1} en la lista": "{0} file{1} in the list",
    "carpeta «Anonimizados» junto a cada archivo": "“Anonimizados” folder next to each file",
    "Abrir": "Open",
    "Perfil:": "Profile:",
    "Datos de sector": "Sector-specific data",
    "IA local para nombres (más precisa)": "Local AI for names (more accurate)",
    "Cómo sustituir los datos": "How to replace the data",
    "Etiquetas: [PERSONA_1]. Seudónimos: datos inventados y realistas (Lucía Romero, un DNI falso…). Con ambos la IA entiende quién es quién y luego recuperas los datos reales. Tachado: ████, sin vuelta atrás.":
        "Labels: [PERSONA_1]. Pseudonyms: realistic made-up data (Lucía Romero, a fake ID number…). With both, the AI "
        "can tell who is who and you can restore the real data afterwards. Blackout: ████, cannot be undone.",
    "«Solo con datos» tapa las fotos con caras, las firmas y las imágenes con texto personal (p. ej. un DNI escaneado).":
        "“Only with data” covers photos with faces, signatures and images with personal text (e.g. a scanned ID card).",
    "Leer PDF escaneados con OCR local": "Read scanned PDFs with local OCR",
    "Eliminar datos ocultos (comentarios, cambios, hojas y texto ocultos)":
        "Remove hidden data (comments, tracked changes, hidden sheets and text)",
    "Comprobación final antes de dar por terminado": "Final check before finishing",
    "Crear informe de anonimización en PDF (RGPD)": "Create a PDF anonymization report (GDPR)",
    "Mis listas (se recuerdan entre usos). Una por línea o separadas por comas.":
        "My lists (remembered between uses). One per line or comma-separated.",
    "Ocultar siempre": "Always hide",
    "No ocultar nunca  (p. ej. Madrid, Banco Santander, tu empresa)":
        "Never hide  (e.g. Madrid, Banco Santander, your company)",
    "Analizar documentos  →": "Analyze documents  →",
    "Podrás revisar todo lo detectado antes de guardar.": "You can review everything detected before saving.",
    "Marca al menos un tipo de dato para ocultar.": "Select at least one type of data to hide.",
    "Se han ignorado {0} archivo(s) con formato no admitido.": "{0} file(s) in an unsupported format were skipped.",
    "Elige los documentos": "Choose the documents",
    "Documentos": "Documents",
    "Todos los archivos": "All files",
    "Carpeta donde guardar los documentos anonimizados": "Folder for the anonymized documents",
    # --- revisión
    "3. Revisa lo que se va a ocultar": "3. Review what will be hidden",
    "Análisis terminado": "Analysis finished",
    "Buscar…": "Search…",
    "Marcar todo": "Select all",
    "Desmarcar todo": "Deselect all",
    "¿Falta algo? Escribe el dato…": "Something missing? Type it here…",
    "+ Añadir": "+ Add",
    "Ocultar": "Hide",
    "Tipo": "Type",
    "Dato detectado": "Detected data",
    "Se sustituye por": "Replaced with",
    "Veces": "Times",
    "Archivo(s)": "File(s)",
    "Selecciona una fila para ver dónde aparece el dato.": "Select a row to see where the data appears.",
    "Dónde aparece:  {0}": "Where it appears:  {0}",
    "(sin contexto)": "(no context)",
    "Con lo seleccionado:": "With the selection:",
    "🚫  No ocultar nunca": "🚫  Never hide",
    "🔒  Ocultar siempre": "🔒  Always hide",
    "Se guarda en tus listas y se aplica la próxima vez sin tener que revisarlo.":
        "It is saved to your lists and applied next time without needing review.",
    "Haz clic en una fila para marcarla o desmarcarla (o usa la barra espaciadora). Lo desmarcado se deja tal cual en el documento. Ctrl/Mayús + clic o clic derecho: varias filas y más opciones.":
        "Click a row to select or deselect it (or press the space bar). Deselected items are left unchanged in the "
        "document. Ctrl/Shift + click or right-click: several rows and more options.",
    "←  Volver": "←  Back",
    "👁  Vista previa antes / después": "👁  Before / after preview",
    "Guardar documentos anonimizados  ✓": "Save anonymized documents  ✓",
    "Se han encontrado {0} datos distintos en {1} archivo{2}. Se ocultarán {3}. Desmarca lo que no sea un dato personal.":
        "Found {0} different items in {1} file{2}. {3} will be hidden. Deselect anything that is not personal data.",
    "No se ha podido procesar ningún archivo:\n\n": "No file could be processed:\n\n",
    "No se ha detectado ningún dato personal. Puedes añadir datos a mano o guardar igualmente.":
        "No personal data was detected. You can add items by hand or save anyway.",
    "Selecciona antes una o varias filas de la tabla.": "First select one or more rows in the table.",
    " ({0} filas)": " ({0} rows)",
    "No ocultar nunca{0}: recordar": "Never hide{0}: remember",
    "Ocultar siempre{0}: recordar": "Always hide{0}: remember",
    "Marcar": "Select",
    "Desmarcar": "Deselect",
    "{0} dato(s) añadidos a «Ocultar siempre».": "{0} item(s) added to “Always hide”.",
    "{0} dato(s) añadidos a «No ocultar nunca».": "{0} item(s) added to “Never hide”.",
    # --- guardado y resultado
    "Analizando {0}  ({1} de {2})": "Analyzing {0}  ({1} of {2})",
    "Guardando {0}  ({1} de {2})": "Saving {0}  ({1} of {2})",
    "Comprobación final: buscando datos que sigan a la vista…": "Final check: looking for data still visible…",
    ": no se puede escribir. ¿Está abierto en otro programa?": ": cannot be written. Is it open in another program?",
    ": error al procesarlo ({0}).": ": error while processing it ({0}).",
    "No se pudo crear el informe ({0}).": "The report could not be created ({0}).",
    "Documentos guardados": "Documents saved",
    "Documentos anonimizados": "Anonymized documents",
    "{0} archivo(s) listos para subir a la IA  ·  {1} datos ocultados\nGuardados en: {2}":
        "{0} file(s) ready to upload to the AI  ·  {1} items hidden\nSaved in: {2}",
    "🔑  La tabla de correspondencias se ha guardado de forma privada en tu PC (fuera de la carpeta de documentos, para que no la subas por error). Cuando la IA te responda, ve a la pestaña «Restaurar» para recuperar los datos reales.":
        "🔑  The mapping table has been saved privately on your PC (outside the documents folder, so you don't upload "
        "it by mistake). When the AI answers, go to the “Restore” tab to get the real data back.",
    "Revisa los documentos antes de subirlos: ninguna detección automática es perfecta.":
        "Check the documents before uploading them: no automatic detection is perfect.",
    "✓  Comprobación final: no queda nada con pinta de dato personal en los archivos guardados (texto, comentarios, propiedades, enlaces ni partes ocultas).":
        "✓  Final check: nothing that looks like personal data is left in the saved files (text, comments, "
        "properties, links or hidden parts).",
    "⚠  La comprobación final ha encontrado {0} posible(s) dato(s) personal(es) que siguen a la vista. Desmarca los que no lo sean y pulsa el botón para ocultarlos también.":
        "⚠  The final check found {0} possible personal data item(s) still visible. Deselect the ones that are not "
        "and press the button to hide them too.",
    "Si alguno sigue apareciendo tras volver a guardar, está en una parte que el programa no puede modificar: revísalo a mano antes de subir el archivo.":
        "If any still appears after saving again, it is in a part the program cannot change: check it by hand "
        "before uploading the file.",
    "Ocultar también y volver a guardar": "Hide these too and save again",
    "📋  Copiar texto para la IA": "📋  Copy text for the AI",
    "👁  Comparar": "👁  Compare",
    "Ver informe": "View report",
    "Abrir carpeta": "Open folder",
    "Anonimizar otros archivos": "Anonymize other files",
    "Copiado al portapapeles ({0} caracteres). Pégalo en el chat de la IA con Ctrl+V.":
        "Copied to the clipboard ({0} characters). Paste it into the AI chat with Ctrl+V.",
    # --- vista previa
    "Vista previa: antes y después": "Preview: before and after",
    "Archivo:": "File:",
    "Zoom:": "Zoom:",
    "Ajustar al ancho": "Fit to width",
    "ANTES  ·  original": "BEFORE  ·  original",
    "DESPUÉS  ·  anonimizado": "AFTER  ·  anonymized",
    "Generando vista previa…": "Generating preview…",
    "Página {0} de {1}": "Page {0} of {1}",
    "Las zonas grises son los datos eliminados. Rueda del ratón: desplazar las dos páginas a la vez. Ctrl + rueda o Ctrl +/−: zoom. ◀ ▶ o las flechas: cambiar de página.":
        "Grey areas are the removed data. Mouse wheel: scroll both pages together. Ctrl + wheel or Ctrl +/−: zoom. "
        "◀ ▶ or the arrow keys: change page.",
    "Vista como texto: en rojo los datos originales y en verde su sustitución. Ctrl +/− para cambiar el tamaño de la letra. Las imágenes tapadas se ven al abrir el archivo.":
        "Text view: original data in red and its replacement in green. Ctrl +/− to change the font size. Covered "
        "images are visible when you open the file.",
    "No se pudo generar la vista previa:\n{0}": "The preview could not be generated:\n{0}",
    "No se puede mostrar: {0}": "Cannot be shown: {0}",
    # --- texto rápido
    "Anonimiza un texto y pégalo directamente en el chat de la IA": "Anonymize a text and paste it straight into the AI chat",
    "Ideal para correos, mensajes o fragmentos. Usa los mismos ajustes que la pestaña Documentos. Atajo: Ctrl+Intro.":
        "Ideal for emails, messages or snippets. Uses the same settings as the Documents tab. Shortcut: Ctrl+Enter.",
    "Texto original": "Original text",
    "Texto anonimizado (listo para la IA)": "Anonymized text (ready for the AI)",
    "Anonimizar  →": "Anonymize  →",
    "Pegar": "Paste",
    "📋  Copiar resultado": "📋  Copy result",
    "Borrar": "Clear",
    "{0} datos ocultados.": "{0} items hidden.",
    "Texto rápido: ": "Quick text: ",
    " Cuando la IA responda, usa la pestaña «Restaurar» para recuperar los datos reales.":
        " When the AI answers, use the “Restore” tab to get the real data back.",
    "Copiado al portapapeles. Pégalo en la IA con Ctrl+V.": "Copied to the clipboard. Paste it into the AI with Ctrl+V.",
    # --- bienvenida
    "Bienvenido al Anonimizador": "Welcome to the Anonymizer",
    "Todo se hace en tu PC. Ningún documento sale de tu equipo.":
        "Everything happens on your PC. No document ever leaves your computer.",
    "Arrastra tus documentos": "Drop your documents",
    "PDF, Word, Excel, CSV o TXT. También carpetas enteras.": "PDF, Word, Excel, CSV or TXT. Whole folders too.",
    "PDF, Word, Excel, CSV o TXT. También carpetas enteras, o usa clic derecho > Enviar a > Anonimizador en el Explorador.":
        "PDF, Word, Excel, CSV or TXT. Whole folders too, or right-click > Send to > Anonimizador in File Explorer.",
    "Revisa lo detectado": "Review what was found",
    "Verás cada nombre, DNI, teléfono… y dónde aparece. Desmarca lo que no quieras ocultar o añade lo que falte.":
        "You will see each name, ID number, phone… and where it appears. Deselect what you don't want hidden or add "
        "anything missing.",
    "Guarda y súbelo a la IA": "Save and upload to the AI",
    "Sube los archivos «_anonimizado» o pulsa «Copiar texto para la IA» y pégalo en el chat.":
        "Upload the “_anonimizado” files, or press “Copy text for the AI” and paste it into the chat.",
    "Recupera los datos reales": "Get the real data back",
    "Pega la respuesta de la IA en «Restaurar» y verás otra vez los nombres reales.":
        "Paste the AI's answer into “Restore” and you will see the real names again.",
    "Es una ayuda, no una garantía: revisa siempre el resultado antes de compartirlo. Software libre (AGPL-3.0), sin garantía. Más en «Acerca de».":
        "It is an aid, not a guarantee: always check the result before sharing it. Free software (AGPL-3.0), "
        "with no warranty. More in “About”.",
    "Avisarme al arrancar si hay una versión nueva (solo consulta GitHub; no envía datos)":
        "Tell me at startup if there is a new version (only checks GitHub; sends no data)",
    "Empezar": "Get started",
    "Cómo funciona": "How it works",
    # --- restaurar
    "Devuelve los datos reales a la respuesta de la IA": "Put the real data back into the AI's answer",
    "Pega la respuesta que contiene etiquetas como [PERSONA_1] o [DNI_2] (o los seudónimos inventados) y pulsa Restaurar, o restaura directamente un archivo (Word, Excel, PDF, TXT) que te haya devuelto la IA.":
        "Paste the answer containing labels such as [PERSONA_1] or [DNI_2] (or the made-up pseudonyms) and press "
        "Restore, or directly restore a file (Word, Excel, PDF, TXT) the AI gave you back.",
    "Usar la clave de:": "Use the key from:",
    "(no hay claves todavía)": "(no keys yet)",
    " y {0} más": " and {0} more",
    "Otra clave…": "Other key…",
    "📄  Restaurar un archivo…": "📄  Restore a file…",
    "Respuesta de la IA": "AI's answer",
    "Con los datos reales": "With the real data",
    "Restaurar  →": "Restore  →",
    "Copiar resultado": "Copy result",
    "Resultado copiado al portapapeles": "Result copied to the clipboard",
    "Elige el archivo de clave": "Choose the key file",
    "Clave": "Key",
    "Elige el archivo que te ha devuelto la IA": "Choose the file the AI gave you back",
    "No hay ninguna clave elegida o no se puede leer. Anonimiza primero un documento o un texto, o elige la clave con «Otra clave…».":
        "No key is selected or it cannot be read. Anonymize a document or a text first, or choose the key with "
        "“Other key…”.",
    "{0} archivo(s) restaurado(s) · {1} datos recuperados": "{0} file(s) restored · {1} items recovered",
    "No se ha podido restaurar {0}:\n{1}": "{0} could not be restored:\n{1}",
    "Listo: {0} datos recuperados.\n\nSe ha guardado como\n": "Done: {0} items recovered.\n\nSaved as\n",
    "\n\n¿Quieres abrirlo ahora?": "\n\nDo you want to open it now?",
    # --- acerca de y actualizaciones
    "Acerca de {0}": "About {0}",
    "Anonimizador de documentos  ·  versión {0}{1}": "Document Anonymizer  ·  version {0}{1}",
    "Elimina datos personales de PDF (también escaneados), Word, Excel, PowerPoint, OpenDocument, correos, CSV y TXT antes de subirlos a herramientas de IA.\n\nPrivacidad: todos los documentos se procesan en este equipo y nunca se envían a ningún sitio. La única conexión es la comprobación de versiones nuevas, si está activada: lee la página pública de versiones de GitHub y no envía documentos, textos ni datos personales.\n\nAviso: es una herramienta de ayuda. La detección automática puede dejar datos sin ocultar; revisa siempre el resultado antes de compartirlo. No es asesoramiento jurídico y no garantiza el cumplimiento del RGPD.\n\nSoftware libre bajo licencia GNU AGPL-3.0 o posterior, SIN NINGUNA GARANTÍA. Puedes redistribuirlo y modificarlo según esa licencia.\nCódigo fuente: {0}\n\nConfiguración y registro de errores en:\n{1}":
        "Removes personal data from PDF (scanned ones too), Word, Excel, PowerPoint, OpenDocument, emails, CSV and "
        "TXT files before you upload them to AI tools.\n\n"
        "Privacy: all documents are processed on this computer and are never sent anywhere. The only connection "
        "is the check for new versions, if enabled: it reads the public GitHub releases page and sends no "
        "documents, text or personal data.\n\n"
        "Notice: this is an aid. Automatic detection can miss data; always check the result before sharing it. "
        "It is not legal advice and does not guarantee GDPR compliance.\n\n"
        "Free software under the GNU AGPL-3.0 or later, WITHOUT ANY WARRANTY. You may redistribute and modify it "
        "under that licence.\nSource code: {0}\n\nSettings and error log in:\n{1}",
    "La comprobación de versiones nuevas está desactivada en este equipo.":
        "Checking for new versions is disabled on this computer.",
    "Buscar versiones nuevas al arrancar": "Check for new versions at startup",
    "Buscar ahora": "Check now",
    "Cerrar": "Close",
    "¿Quieres que el programa te avise al arrancar cuando haya una versión nueva?\n\nSolo consulta la página pública de versiones en GitHub. No envía documentos, textos ni datos personales. Puedes cambiarlo en «Acerca de».":
        "Do you want the program to tell you at startup when a new version is available?\n\nIt only checks the "
        "public GitHub releases page. It sends no documents, text or personal data. You can change this in "
        "“About”.",
    "Tienes la última versión ({0}).": "You have the latest version ({0}).",
    "No se ha podido comprobar. Revisa la conexión a Internet e inténtalo más tarde.":
        "Could not check. Please check your Internet connection and try again later.",
    "Versión nueva disponible": "New version available",
    "Hay una versión nueva: {0}": "A new version is available: {0}",
    "Tienes la {0}. Descárgala desde la página oficial del proyecto en GitHub":
        "You have {0}. Download it from the project's official GitHub page",
    " (archivo «Portable» .zip).": " (“Portable” .zip file).",
    " (archivo «Setup» .exe).": " (“Setup” .exe file).",
    " (archivo «Mac» .dmg).": " (“Mac” .dmg file).",
    " (archivo «Linux» .AppImage o .tar.gz).": " (“Linux” .AppImage or .tar.gz file).",
    "Arrástrala a Aplicaciones para sustituir la anterior: tus ajustes y claves se conservan.":
        "Drag it to Applications to replace the old one: your settings and keys are kept.",
    "Tus ajustes y claves se conservan: se guardan aparte del programa.":
        "Your settings and keys are kept: they are stored separately from the program.",
    "Para conservar ajustes y claves, copia la carpeta «datos» a la versión nueva.":
        "To keep your settings and keys, copy the “datos” folder to the new version.",
    "Instálala encima: tus ajustes y claves se conservan.": "Install it over this one: your settings and keys are kept.",
    "Descargar": "Download",
    "Más tarde": "Later",
    "Omitir esta versión": "Skip this version",
}
