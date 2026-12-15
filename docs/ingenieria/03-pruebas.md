# 3. Plan de pruebas

## 3.1 Estrategia

| Nivel | Qué se prueba | Herramienta | Cuándo |
|---|---|---|---|
| Unitario | Expresiones regulares, validadores, filtros de nombres, seudónimos, normalización, traducciones. | pytest | En cada cambio y antes de compilar. |
| Integración por formato | Cada procesador con documentos generados al vuelo (PDF, Word, Excel, PowerPoint, ODT, correo...). | pytest + PyMuPDF/python-docx/openpyxl para leer el resultado | Igual. |
| Precisión | Cobertura y precisión de la detección sobre corpus inventados. | `tests/precision/medir.py` | En cada versión publicada (el informe va en las notas). |
| Sistema | El ejecutable empaquetado procesa ejemplos de todos los formatos y comprueba el resultado. | `Anonimizador.exe --autotest` | En cada compilación, en Windows. |
| Seguridad de dependencias | Vulnerabilidades conocidas en las librerías incluidas. | pip-audit (`seguridad.yml`) y Dependabot | Cada lunes y al cambiar `requirements.txt`. |
| Exploratorio | Interfaz en español e inglés, vista previa, documentos complejos. | Manual, con capturas en Xvfb | Antes de cada versión con cambios visibles. |

**Regla:** ninguna prueba usa documentos o datos personales reales. Todos los documentos se generan en la propia
prueba con datos inventados y se escriben en carpetas temporales de pytest (`tmp_path`).

## 3.2 Inventario de pruebas automáticas

58 funciones de prueba, 116 casos al contar las parametrizadas (versión 4.7.1).

| Archivo | Qué cubre |
|---|---|
| `test_detectores.py` | Detección de cada tipo, falsos positivos típicos, misma persona misma etiqueta, listas del usuario, exclusiones tras la revisión, tachado, restaurar. |
| `test_idiomas.py` | Detección en catalán, gallego, euskera e inglés, y detección del idioma. |
| `test_nombres_precision.py` | Precisión y cobertura de nombres ≥ 95 % con y sin IA, sobre `tests/datos/`. |
| `test_precision.py` | El corpus de precisión es reproducible y sus nombres raros no están en las listas internas. |
| `test_archivos.py` | PDF, Word con fragmentos partidos, columnas de Excel, restaurar Word, extraer texto. |
| `test_pdf_formato.py` | PDF complejo: se quitan los datos y se conservan tablas, sombreados, cabeceras y tipografías; casi ningún píxel cambia fuera de las zonas de datos. |
| `test_v4.py` | OCR de PDF escaneado, imágenes en Word y PDF, PowerPoint, ODT, correo con adjunto, perfiles. |
| `test_v42.py` | Limpieza de datos ocultos (Word, Excel, PDF, PowerPoint) y comprobación final. |
| `test_v43.py` | Seudónimos válidos, coherentes y reversibles; género y tratamientos. |
| `test_v45.py` | Correos de Outlook mal codificados, cabeceras, HTML partido, listas, formularios sin falsos nombres. |
| `test_actualizaciones.py` | Comparación de versiones, aviso, omitir versión, sin conexión. |
| `test_i18n.py` | Todo texto de la interfaz tiene traducción, marcadores iguales, menús sin ambigüedad. |
| `test_temporales.py` | Un fallo no deja archivos a medio hacer; se borran temporales viejos y solo los del programa. |

## 3.3 Matriz de trazabilidad

| Requisito | Pruebas |
|---|---|
| RF-01 Formatos | `test_archivos`, `test_v4` (pptx, odt, eml), `test_v45` (msg), `autotest` |
| RF-02 Tipos de dato | `test_detectores::test_detecta`, `test_precision`, informe de precisión |
| RF-03 Sectores y perfiles | `test_v4::test_perfiles` |
| RF-04 Idiomas | `test_idiomas` |
| RF-05 Modos | `test_detectores::test_tachado`, `test_v43` |
| RF-06 Coherencia | `test_detectores::test_misma_persona_misma_etiqueta`, `test_v43::test_texto_coherente_y_reversible` |
| RF-07 Revisión | `test_detectores::test_excluir_tras_revision_mantiene_numeracion`, `test_v4::test_imagen_desmarcada_no_se_tapa` |
| RF-08 Listas recordadas | `test_detectores::test_palabras_personalizadas_y_excepciones`, `test_v45::test_lista_nunca_ocultar_ignora_espacios` |
| RF-09 Formato intacto | `test_pdf_formato`, `test_archivos::test_docx_runs_partidos` |
| RF-10 Datos ocultos | `test_v42` |
| RF-11 OCR e imágenes | `test_v4::test_pdf_escaneado_con_ocr`, `test_imagen_en_pdf`, `test_imagenes_docx`, `test_ocr_tolerante` |
| RF-12 Comprobación final | `test_v42::test_comprobacion_detecta_y_forzados_lo_arreglan`, `test_eml_comprobacion_adjuntos` |
| RF-13 Restaurar | `test_detectores::test_restaurar`, `test_archivos::test_restaurar_docx`, `test_v43::test_restaurar_admite_etiquetas_y_seudonimos_a_la_vez`, `test_v45::test_eml_con_cabeceras_se_restaura` |
| RF-14 Informe | `autotest` («Informe PDF») |
| RF-16 Idioma de la interfaz | `test_i18n` |
| RF-17 Versiones nuevas | `test_actualizaciones` |
| RNF-02 Temporales | `test_temporales`, prueba manual 3.5 |
| RNF-03 Eficacia | `test_nombres_precision`, informe de precisión |
| RNF-08 Fiabilidad | `test_temporales::test_fallo_no_deja_archivo_a_medio_hacer` |

RF-15 (vista previa) y RF-18 (portable) se comprueban de forma manual y con la compilación.

## 3.4 Medición de precisión

`tests/precision/corpus.py` genera, con semilla fija, 180 textos inventados (12 plantillas × 15 repeticiones) con
datos de todos los tipos, nombres poco comunes que no están en las listas internas y distractores (empresas,
lugares, cargos, productos, fiestas). Se añaden los corpus escritos a mano de `tests/datos/`. `medir.py` cuenta, por
tipo:

- **cobertura** = datos encontrados / datos que había;
- **precisión** = datos correctos / datos marcados;
- falsas alarmas y datos sin ocultar, con su texto.

Se considera acierto un hallazgo del mismo tipo que se solapa con el dato esperado; un hallazgo que no se solapa
con ningún dato esperado de su tipo cuenta como falsa alarma. El resultado de 4.7.1: 645 datos, precisión 98,9 %, cobertura 99,8 %. Ver
[PRECISION.md](../PRECISION.md).

## 3.5 Prueba manual de archivos temporales

1. Vaciar la carpeta temporal o usar una nueva (`set TMP=...` y `set TEMP=...` antes de abrir el programa).
2. Analizar ejemplos de todos los formatos (`--autotest` los genera), guardar, abrir la vista previa y cerrar.
3. Comprobar que no queda ninguna carpeta `anonimizador_*` en la temporal.

Resultado en 4.7.1: no queda nada.

## 3.6 Criterios de aceptación de una versión

- Todas las pruebas automáticas pasan en Windows (las ejecutan el flujo de compilación y `CREAR_INSTALADOR.bat`).
- La autoprueba del ejecutable empaquetado da «TODO CORRECTO» (paso obligatorio del flujo de compilación).
- El informe de precisión no empeora respecto a la versión anterior sin una razón documentada.
- La carpeta `licencias` del paquete contiene al menos 20 componentes (lo comprueba el flujo).

## 3.7 Cómo informar de un fallo

Con la plantilla de GitHub (`.github/ISSUE_TEMPLATE/fallo.yml`) y siempre con un ejemplo inventado. Si el fallo deja
datos personales a la vista, en privado según [SECURITY.md](../../SECURITY.md).
