# Document Anonymizer

[![License: AGPL v3](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)

[Español](README.md) · **English**

[Download](../../releases/latest) · [Legal notice](AVISO_LEGAL.md#english-summary) · [Code signing policy](CODE_SIGNING_POLICY.md) · [Privacy](CODE_SIGNING_POLICY.md#privacy-policy--política-de-privacidad)

A Windows desktop app that anonymizes documents **locally: your documents never leave your PC**, so you can upload them to an AI tool without personal data. Afterwards it restores the real data in the AI's answer.

The user interface is available in English and Spanish (menu at the top right; the first time it follows the Windows language). Detection works for Spanish, Catalan, Galician, Basque and English text.

**Stable version:** 4.7.1

![Reviewing the detected data](docs/capturas/2_revisar.png)

## Quick guide
1. **Choose the documents** («Elige los documentos»). Drag them onto the window or click to browse. Tick the kinds of data to hide, or pick a profile (General, Healthcare, Legal, HR).
2. **Review what was found** («Revisa lo que se va a ocultar»). Click *Analizar documentos* and untick anything that is not personal data. If something is missing, type it and click *Añadir*. *Vista previa* shows a before/after preview.
3. **Save and upload to the AI.** Click *Guardar documentos anonimizados*. Files are saved to an «Anonimizados» folder, and a final check warns you if anything that looks like personal data is left.
4. **Restore the answer.** Paste the AI's answer into the *Restaurar respuesta de la IA* tab and click *Restaurar*: the real names and data come back.

| 1. Choose | 3. Done | 4. Restore |
|---|---|---|
| ![Choose documents](docs/capturas/1_elegir.png) | ![Anonymized documents](docs/capturas/3_listo.png) | ![Restore the AI answer](docs/capturas/4_restaurar.png) |

*Screenshots use made-up data.*

### Three ways to hide data
| Mode | Example | Use |
|---|---|---|
| **Labels** (Etiquetas) | `[PERSONA_1]`, `[DNI_1]` | Clearest and safest. Reversible. |
| **Pseudonyms** (Seudónimos) | *Ainhoa Carrasco Flores*, `72372769A` | Made-up but realistic data: the text reads naturally and AI tools work better with it. Reversible. |
| **Redaction** (Tachado) | `████` | Removes the data with no way to restore it. |

Pseudonyms are consistent (the same person always gets the same made-up name) and well-formed: DNI numbers with a correct letter, IBANs and card numbers with valid check digits, emails at `example.com` and documentation IP ranges. They never match a real value in the document.

## Features
- **Formats:** PDF (including scanned PDFs, with local OCR), Word, Excel, PowerPoint, LibreOffice (.odt/.ods/.odp), email (.eml/.msg), TXT, CSV and Markdown.
- **Detects:** names, Spanish DNI/NIE, phone numbers, emails, IBANs, cards, social security numbers, addresses, birth dates and more, plus UK/US identifiers (NINO, SSN). Uses a local Spanish name-recognition model (RoBERTa-BNE) that runs offline. See the [accuracy report](docs/PRECISION.md) (in Spanish).
- **Sector profiles:** General, Healthcare, Legal and HR.
- **Images:** covers photos with faces, signatures and images containing data.
- **Review:** check everything before saving, with a before/after preview.
- **Hidden data cleanup:** tracked changes, comments, hidden text, hidden sheets and rows, annotations, forms, attachments and metadata.
- **Final check:** warns you on save if anything that looks like personal data is left.
- **Report:** creates a PDF anonymization report (GDPR).
- **New-version notice** (optional): on start-up it tells you when a new stable version is available.
- **Restore:** the mapping table is stored on your PC, outside the documents folder, and is used to restore labels or pseudonyms in the AI's answer.

## Install
Two options are available in the latest [release](../../releases/latest):

- **Installer:** download `Anonimizador_Setup_X.Y.Z.exe` and double-click it. No Python or anything else needed.
- **Portable (no install):** download `Anonimizador_Portable_X.Y.Z.zip`, unzip it anywhere (a USB stick works too) and open `Anonimizador.exe`. No administrator rights needed. Settings and mapping tables are stored in the `datos` subfolder next to the program: protect it, because it contains the real data.

Each file has a `.sha256` checksum. Binaries are not code-signed yet; see the [code signing policy](CODE_SIGNING_POLICY.md) for how to verify them.

## Development
How it works inside: [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) (in Spanish, with an English summary). Setup, tests and builds: [CONTRIBUTING.md](CONTRIBUTING.md). Requirements, design, tests and risks: [engineering docs](docs/ingenieria/README.md).

```
pip install -r requirements.txt
python instalador/descargar_modelo.py  # name model
python -m pytest tests
python Anonimizador.pyw            # open the app
python Anonimizador.pyw --autotest # full self-test
```

## Privacy
Everything runs on your computer. The program does not send documents, text or personal data, and does not collect usage statistics. The only connection is the **new-version notice**, which you choose to turn on or off on first start (and can change in «Acerca de»): it only reads the public GitHub releases page, which sees just your IP address and the program version. Without Internet, nothing happens.

## Important notice
This is a **helper tool with no warranty**. Detection is automatic and **may miss personal data**, so always review the result before sharing it. It is not legal advice and does not guarantee GDPR compliance: the Labels and Pseudonyms modes are pseudonymisation, not anonymisation. Read the [legal notice and terms of use](AVISO_LEGAL.md).

## License
Free software under the [GNU Affero General Public License v3.0 or later](LICENSE).
Copyright (C) 2026 jesusFernandezGomez and contributors.
Third-party components and their licenses are listed in [LICENCIAS_TERCEROS.md](LICENCIAS_TERCEROS.md).
