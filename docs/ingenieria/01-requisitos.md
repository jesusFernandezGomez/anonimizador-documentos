# 1. Especificación de requisitos

Versión del documento: 4.7.1 · Estructura inspirada en IEEE 830 / ISO/IEC/IEEE 29148, simplificada.

## 1.1 Propósito y alcance

El Anonimizador es una aplicación de escritorio para Windows, macOS y Linux que elimina o sustituye los datos personales de
documentos antes de subirlos a herramientas de inteligencia artificial (chats, asistentes, traductores). Todo el
procesamiento se hace en el equipo del usuario, sin conexión.

Queda **fuera del alcance**: garantizar el cumplimiento legal (RGPD) por sí sola, anonimizar audio o vídeo,
procesar documentos en servidores, y la anonimización estadística de bases de datos (k-anonimato, privacidad
diferencial).

## 1.2 Usuarios

| Perfil | Necesidad principal |
|---|---|
| Profesional sin conocimientos técnicos (administración, RR. HH., sanidad, despachos) | Subir un documento a la IA sin exponer datos de terceros, en pocos clics. |
| Usuario diario | No revisar cada vez los mismos falsos positivos ni olvidarse de los mismos datos. |
| Responsable de protección de datos | Dejar constancia de qué se ocultó (informe) y poder revisar el resultado. |
| Desarrollador o auditor | Entender, comprobar y ampliar el programa (código abierto, AGPL). |

## 1.3 Casos de uso

| ID | Caso de uso | Actor | Flujo principal |
|---|---|---|---|
| CU-01 | Anonimizar documentos | Usuario | Añadir archivos o carpetas → elegir qué ocultar y cómo → analizar → revisar → guardar → subir a la IA. |
| CU-02 | Revisar lo detectado | Usuario | Ver cada dato con su contexto; desmarcar falsos positivos; añadir lo que falte; ver antes/después. |
| CU-03 | Recordar decisiones | Usuario | Enviar datos a «Ocultar siempre» o «No ocultar nunca»; se aplican en los siguientes usos. |
| CU-04 | Anonimizar texto suelto | Usuario | Pegar texto en «Texto rápido» → anonimizar → copiar al chat. |
| CU-05 | Restaurar la respuesta de la IA | Usuario | Pegar la respuesta (o abrir el archivo devuelto) → elegir la clave → recuperar los datos reales. |
| CU-06 | Obtener un informe | Responsable | Generar el PDF con fecha, ajustes, archivos (con huella SHA-256) y datos ocultados por tipo. |
| CU-07 | Actualizar el programa | Usuario | Al arrancar, si lo permitió, se le avisa de una versión estable nueva. |
| CU-08 | Comprobar la instalación | Usuario / soporte | `Anonimizador.exe --autotest` genera ejemplos, los procesa y comprueba el resultado. |

## 1.4 Requisitos funcionales

| ID | Requisito | Prioridad |
|---|---|---|
| RF-01 | Admitir PDF (también escaneado), DOCX, XLSX/XLSM, PPTX, ODT/ODS/ODP, EML, MSG, CSV, TXT y MD. | Alta |
| RF-02 | Detectar nombres, DNI/NIE, CIF, correos, teléfonos, IBAN, tarjetas, NSS, direcciones, códigos postales, matrículas, IP, fechas de nacimiento, pasaportes y documentos extranjeros. | Alta |
| RF-03 | Detectar datos de sector (sanitario, legal, RR. HH.) y ofrecer perfiles que los activan. | Media |
| RF-04 | Detectar en español, catalán, gallego, euskera e inglés. | Media |
| RF-05 | Sustituir con tres modos: etiquetas `[PERSONA_1]`, seudónimos realistas o tachado. | Alta |
| RF-06 | Asignar la misma sustitución al mismo dato en todos los archivos de una tanda. | Alta |
| RF-07 | Mostrar antes de guardar todo lo detectado, con su contexto, y permitir desmarcar y añadir datos. | Alta |
| RF-08 | Recordar entre usos las listas «Ocultar siempre» y «No ocultar nunca». | Media |
| RF-09 | Conservar el formato del documento: tipografía, tablas, estilos, fórmulas y macros. | Alta |
| RF-10 | Eliminar datos ocultos: control de cambios, comentarios, texto, hojas y filas ocultas, propiedades, anotaciones, formularios, adjuntos. | Alta |
| RF-11 | Leer PDF escaneados e imágenes con OCR local y tapar caras, firmas e imágenes con datos. | Media |
| RF-12 | Hacer una comprobación final de los archivos guardados y permitir ocultar lo que se haya escapado. | Alta |
| RF-13 | Guardar la tabla de correspondencias fuera de la carpeta de los documentos y restaurar texto y archivos con ella. | Alta |
| RF-14 | Generar un informe PDF de la anonimización. | Media |
| RF-15 | Vista previa antes/después. | Media |
| RF-16 | Interfaz en español e inglés. | Media |
| RF-17 | Aviso opcional de versiones nuevas. | Baja |
| RF-18 | Versión portable que guarda sus datos junto al programa. | Baja |

## 1.5 Requisitos no funcionales

| ID | Categoría | Requisito | Cómo se verifica |
|---|---|---|---|
| RNF-01 | Privacidad | Ningún documento ni texto sale del equipo. La única conexión, opcional y desactivable, lee la página pública de versiones de GitHub. | Revisión de código (`actualizaciones.py` es el único módulo de red); variable `ANONIMIZADOR_SIN_ACTUALIZACIONES`. |
| RNF-02 | Privacidad | No dejar copias de originales ni resultados parciales en carpetas temporales. | `tests/test_temporales.py`; prueba manual descrita en [03-pruebas.md](03-pruebas.md). |
| RNF-03 | Eficacia | Cobertura de datos ≥ 95 % y precisión ≥ 95 % en el corpus de prueba de nombres. | `tests/test_nombres_precision.py`; informe de precisión en cada versión. |
| RNF-04 | Rendimiento | Un documento de unas 6.000 letras se analiza en pocos segundos en un PC normal (modelo de nombres ≈ 1 s). | `tests/precision/medir.py --comparar` mide los tiempos. |
| RNF-05 | Tamaño | Instalador por debajo de 200 MB. | Tamaño del recurso en cada versión (4.7.1: 188 MB). |
| RNF-06 | Usabilidad | Uso sin formación: arrastrar, revisar, guardar. Ayuda de bienvenida en 4 pasos. | Revisión de la interfaz. |
| RNF-07 | Portabilidad | Windows 10/11 de 64 bits, macOS 14+ (chip Apple) o 13+ (Intel) y Linux de 64 bits con glibc 2.35+, sin permisos de administrador ni Python instalado. | Compilación en `windows-latest`, `macos-15`, `macos-15-intel` y `ubuntu-22.04`, con autoprueba del ejecutable y prueba de la ventana. |
| RNF-08 | Fiabilidad | Si un archivo falla, los demás se procesan y el fallo se explica; nunca se deja un archivo a medio anonimizar. | `test_fallo_no_deja_archivo_a_medio_hacer`. |
| RNF-09 | Mantenibilidad | Código documentado, pruebas automáticas y compilación reproducible. | [CONTRIBUTING.md](../../CONTRIBUTING.md); flujo de GitHub Actions. |
| RNF-10 | Licencias | Distribuir bajo AGPL-3.0-or-later con los textos de licencia de todos los componentes. | Carpeta `licencias` generada al compilar; [LICENCIAS_TERCEROS.md](../../LICENCIAS_TERCEROS.md). |
| RNF-11 | Seguridad | Vigilar vulnerabilidades conocidas en las dependencias. | Flujo semanal `seguridad.yml` (pip-audit) y alertas de Dependabot. |

## 1.6 Restricciones

- Python 3.11 o 3.12 con tkinter; empaquetado con PyInstaller (modo carpeta) e Inno Setup.
- PyMuPDF fijado en 1.26.x (la 2.x desplaza el texto al aplicar redacciones). PyMuPDF es AGPL, lo que obliga a
  que todo el programa sea AGPL.
- Las dependencias y el modelo de IA deben tener licencias compatibles con la AGPL.
- El modelo de nombres no se guarda en el repositorio (125 MB): se descarga de una revisión fija y se verifica.

## 1.7 Supuestos

- El usuario revisa el resultado antes de compartirlo: la detección automática nunca es perfecta.
- El equipo del usuario es de confianza: las claves de restauración se guardan en su perfil sin cifrar.
