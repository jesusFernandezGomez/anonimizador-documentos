# Licencias de componentes de terceros

El instalador incluye estos componentes de código abierto, cada uno con su propia licencia:

El texto completo de cada licencia, con sus avisos de copyright, va en la carpeta `licencias` del programa instalado y de la versión portable (la genera `instalador/recoger_licencias.py` al compilar, leyendo los metadatos de cada paquete).

| Componente | Uso | Licencia |
|---|---|---|
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF) / MuPDF | PDF, OCR | AGPL-3.0 (o licencia comercial de Artifex) |
| [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) y [tessdata_best](https://github.com/tesseract-ocr/tessdata_best) (spa, eng) | OCR | Apache-2.0 |
| Modelo [RoBERTa-BNE CAPITEL NER «plus»](https://huggingface.co/PlanTL-GOB-ES/roberta-base-bne-capitel-ner-plus) (PlanTL-GOB-ES / BSC), [conversión ONNX cuantizada](https://huggingface.co/SantiMB/roberta-base-bne-capitel-ner-plus-ONNX) | IA local de nombres | Apache-2.0 |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) | Ejecuta la IA de nombres | MIT |
| [Hugging Face tokenizers](https://github.com/huggingface/tokenizers) | Ejecuta la IA de nombres | Apache-2.0 |
| [extract-msg](https://github.com/TeamMsgExtractor/msg-extractor) | Correos de Outlook (.msg) | GPL-3.0 |
| RTFDE | Correos de Outlook | LGPL-3.0 |
| [OpenCV](https://github.com/opencv/opencv-python) (opencv-python-headless) | Detección de caras | Apache-2.0 |
| [python-docx](https://github.com/python-openxml/python-docx), [python-pptx](https://github.com/scanny/python-pptx), [openpyxl](https://foss.heptapod.net/openpyxl/openpyxl) | Word, PowerPoint, Excel | MIT |
| [lxml](https://github.com/lxml/lxml) | XML | BSD-3-Clause |
| [NumPy](https://github.com/numpy/numpy) | Cálculo | BSD-3-Clause y otras permisivas |
| [Pillow](https://github.com/python-pillow/Pillow) | Imágenes | MIT-CMU |
| [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) | Interfaz | MIT |
| [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) | Arrastrar y soltar | MIT |
| olefile, compressed-rtf, beautifulsoup4, tzlocal, ebcdic, red-black-tree-mod | Dependencias de extract-msg | BSD / MIT |
| [Python](https://www.python.org/) | Intérprete | PSF License |
| [PyInstaller](https://github.com/pyinstaller/pyinstaller) (bootloader) | Empaquetado | GPL-2.0 con excepción que permite distribuir el resultado |
| [Inno Setup](https://jrsoftware.org/isinfo.php) | Instalador | Licencia de Inno Setup |

Varios de estos componentes son copyleft: PyMuPDF (AGPL-3.0) y extract-msg (GPL-3.0). Por eso el programa completo se distribuye bajo **AGPL-3.0-or-later**, que es
compatible con todos ellos. El código fuente completo está en este repositorio.
