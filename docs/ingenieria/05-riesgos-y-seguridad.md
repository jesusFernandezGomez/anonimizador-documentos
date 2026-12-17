# 5. Riesgos, privacidad y modelo de amenazas

## 5.1 Activos a proteger

| Activo | Dónde está | Sensibilidad |
|---|---|---|
| Documentos originales | Carpetas del usuario | Alta: contienen los datos personales. |
| Claves de restauración (`claves/*.json`) | `%APPDATA%\Anonimizador` o `datos` de la portable | Alta: relacionan cada dato real con su sustitución. |
| Documentos anonimizados | Carpeta de destino | Baja si la anonimización es correcta; es lo que se sube a la IA. |
| Configuración y listas | `config.json` | Media: «Ocultar siempre» puede contener nombres. |
| Informe PDF | Junto a los anonimizados | Baja: muestra los datos enmascarados, nunca completos. |

## 5.2 Amenazas y medidas

| ID | Amenaza | Medidas | Riesgo que queda |
|---|---|---|---|
| A-01 | La detección no encuentra un dato (falso negativo). | Varias capas de detección (patrones con validación, contexto, listas, modelo de IA); revisión obligatoria antes de guardar; comprobación final sobre los archivos guardados; listas «Ocultar siempre»; avisos al usuario de que debe revisar. Cobertura medida en cada versión. | Medio. Ninguna detección automática es completa; el usuario es responsable de la revisión final. |
| A-02 | Datos en partes ocultas (control de cambios, comentarios, hojas ocultas, metadatos, textos alternativos, enlaces, adjuntos). | `limpieza.py` elimina o anonimiza esas partes; la comprobación final las vuelve a leer. | Bajo. Partes que el programa no sabe leer: lo avisa la comprobación cuando las detecta. |
| A-03 | En un PDF, el dato queda debajo de un recuadro y se puede copiar. | Redacción real de PyMuPDF: se borran el texto y los píxeles; después se escribe la sustitución. Comprobado en `test_pdf_formato`. | Bajo. |
| A-04 | Datos dentro de imágenes (DNI escaneado, firma, foto). | OCR local, detección de caras y firmas; modo «Todas» para tapar todas las imágenes. | Medio: el OCR puede fallar con imágenes de mala calidad. |
| A-05 | Reidentificación por el contexto (cargo único, hechos concretos, combinación de datos indirectos). | Fuera del alcance de la detección automática; el aviso legal y la ayuda piden revisar. Listas del usuario para ocultar términos propios. | Alto en documentos muy específicos. Se documenta como limitación. |
| A-06 | Las claves de restauración caen en malas manos. | Se guardan en el perfil del usuario, fuera de la carpeta de los documentos, para no subirlas por error; el modo «Tachado» no crea clave. | Medio: no se cifran. Quien accede al perfil del usuario accede a ellas. |
| A-07 | Copias de originales o resultados parciales en carpetas temporales. | La carpeta temporal del programa se borra al volver a analizar y al cerrar, y las viejas al arrancar; un fallo a mitad borra lo escrito. Ver `test_temporales.py`. | Bajo: si el PC se apaga de golpe, quedan hasta el siguiente arranque. |
| A-08 | Envío de datos por red. | El procesado no usa la red. La única conexión es opcional y solo lee la página pública de versiones de GitHub. | Muy bajo. |
| A-09 | Un seudónimo coincide con una persona real. | Seudónimos que no pueden ser de nadie cuando es posible: correos en `example.com`, IP de documentación, tarjetas de pruebas, IBAN con banco inexistente; nunca se repite un dato real del lote. | Bajo para nombres comunes (son nombres inventados que pueden existir, sin relación con la persona). |
| A-10 | Dependencia con una vulnerabilidad (por ejemplo, un PDF manipulado que explota la librería). | Revisión semanal con pip-audit, alertas de Dependabot, PyMuPDF actualizado dentro de la rama 1.26. | Medio: depende de que se publiquen versiones nuevas cuando haya avisos. |
| A-11 | Modelo de IA o instalador manipulados. | Modelo descargado de una revisión fija y verificado con SHA-256; compilación en GitHub Actions desde el código público; huella SHA-256 publicada de cada archivo. | Medio: los ejecutables no están firmados con certificado. |
| A-12 | Registro de errores con datos. | El registro guarda trazas técnicas; nunca se escriben contenidos de documentos a propósito. | Bajo: un mensaje de error puede incluir un nombre de archivo. |

## 5.3 Privacidad desde el diseño

- **Minimización:** el programa no recoge ni envía datos; no hay telemetría.
- **Procesamiento local:** todo se ejecuta en el equipo del usuario, incluida la IA de nombres.
- **Transparencia:** código abierto (AGPL), informe de precisión público y documentación de las limitaciones.
- **Control del usuario:** revisión antes de guardar, listas, modo irreversible (tachado) y aviso de versiones
  desactivable.
- **Trazabilidad:** informe PDF con huellas SHA-256 de originales y resultados para el registro de actividades.

## 5.4 Riesgos del proyecto

| Riesgo | Medida |
|---|---|
| Cambios incompatibles en PyMuPDF 2.x | Versión fijada; `test_pdf_formato` detecta el desplazamiento del texto. |
| El modelo deja de estar disponible en Hugging Face | Revisión fija y huellas en `descargar_modelo.py`; el programa funciona con reglas si falta. |
| Un solo mantenedor | Documentación de ingeniería, guía de contribución y pruebas automáticas. |
| SmartScreen avisa al instalar (sin firma) | Explicado en las notas de cada versión; huellas SHA-256. |
| macOS no abre el programa la primera vez (sin certificado de Apple ni notarización) | Firma *ad hoc*; pasos de «Abrir igualmente» en el README, en las notas de la versión y en un LEEME dentro del `.dmg`. |

## 5.5 Notificación de vulnerabilidades

Según [SECURITY.md](../../SECURITY.md): por el canal privado de GitHub («Report a vulnerability») y siempre con
ejemplos inventados.
