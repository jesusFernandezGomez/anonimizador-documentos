<p align="center"><img src="icono.png" width="88" alt=""></p>

<h1 align="center">Document Anonymizer</h1>

<p align="center"><strong>Anonymize documents on your PC before you upload them to an AI, offline.</strong></p>

<p align="center">
  <a href="../../releases/latest"><img src="https://img.shields.io/badge/%E2%AC%87%20Download%20for%20Windows%2C%20Mac%20and%20Linux-free-16a34a?style=for-the-badge" alt="Download for Windows, Mac and Linux"></a>
</p>

<p align="center">
  <a href="../../releases/latest"><img src="https://img.shields.io/github/v/release/jesusFernandezGomez/anonimizador-documentos?label=version&color=2563eb" alt="Latest version"></a>
  <img src="https://img.shields.io/badge/works-offline-16a34a" alt="Works offline">
  <a href="docs/PRECISION.md"><img src="https://img.shields.io/badge/precision-98.9%20%25-16a34a" alt="Precision 98.9 %"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-blue.svg" alt="License: AGPL v3"></a>
</p>

<p align="center"><a href="README.md">Español</a> · <b>English</b></p>

<p align="center"><img src="docs/capturas/demo_en.gif" width="880" alt="Demo: a PDF lease agreement is added, the app finds names, phone numbers, emails, IBAN and addresses, shows a before/after preview and saves the anonymized copy"></p>
<p align="center"><sub>Demo with a lease agreement full of made-up data.</sub></p>

A free, open-source desktop app for Windows, Mac and Linux. It removes names, ID numbers, phone numbers, emails, bank accounts and addresses from your PDF, Word and Excel files so you can use them with ChatGPT, Claude, Gemini or Copilot without handing over personal data. Afterwards it puts the real data back into the AI's answer.

- **Offline:** everything runs on your computer. Your documents never leave your PC and no account is needed.
- **You decide:** before saving you see the list of what will be hidden and a before/after preview.
- **Measured in public:** every release is tested on made-up documents: 98.9 % precision and 99.8 % recall. See the [accuracy report](docs/PRECISION.md) (in Spanish).
- **Reversible:** a mapping table stays on your PC so the real data can be restored in the AI's answer.

The user interface is available in English and Spanish (menu at the top right; the first time it follows the system language). Detection works for Spanish, Catalan, Galician, Basque and English text.

[Install](#install) · [Legal notice](AVISO_LEGAL.md#english-summary) · [Code signing policy](CODE_SIGNING_POLICY.md) · [Privacy](CODE_SIGNING_POLICY.md#privacy-policy--política-de-privacidad)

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
Everything is in the latest [release](../../releases/latest), under «Assets».

### Windows 10 and 11
- **Installer:** download `Anonimizador_Setup_X.Y.Z.exe` and double-click it. No Python or anything else needed.
- **Portable (no install):** download `Anonimizador_Portable_X.Y.Z.zip`, unzip it anywhere (a USB stick works too) and open `Anonimizador.exe`. No administrator rights needed. Settings and mapping tables are stored in the `datos` subfolder next to the program: protect it, because it contains the real data.

### Mac
1. Download `Anonimizador_Mac_arm64_X.Y.Z.dmg` for Apple silicon Macs (M1, M2, M3, M4…) or `Anonimizador_Mac_x86_64_X.Y.Z.dmg` for Intel Macs. Not sure? Apple menu () > *About This Mac*.
2. Open the `.dmg` and drag *Anonimizador* to *Applications*.
3. **The first time**, macOS says it cannot verify the app, because it is not signed with an Apple certificate. Click *OK*, go to *System Settings > Privacy & Security*, scroll down to *Security* and click **Open Anyway**. You only need to do this once.

Requires macOS 14 or later (13 on Intel Macs). Settings and mapping tables are stored in `~/Library/Application Support/Anonimizador`.

### Linux
- **AppImage (easiest):** download `Anonimizador_Linux_x86_64_X.Y.Z.AppImage`, make it executable (right-click > *Properties* > *Allow executing*, or `chmod +x`) and double-click it.
- **.tar.gz folder:** download `Anonimizador_Linux_x86_64_X.Y.Z.tar.gz`, extract it and run `./instalar.sh` to add it to your applications menu (current user only, no administrator password).

Works on recent 64-bit distributions (Ubuntu 22.04, Debian 12, Fedora 36, Linux Mint 21 or later). Settings and mapping tables are stored in `~/.local/share/Anonimizador`.

### Verify the download
Each file has a `.sha256` checksum. Binaries are not code-signed yet; see the [code signing policy](CODE_SIGNING_POLICY.md) for how to verify them.

> The Mac version is built and tested automatically on GitHub's Mac machines (Apple silicon and Intel), but few people have tried it yet. If something goes wrong, please [let us know](../../issues/new/choose).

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
