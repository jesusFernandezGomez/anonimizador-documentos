<p align="center"><img src="icono.png" width="88" alt=""></p>

<h1 align="center">Anonimizador de documentos</h1>

<p align="center"><strong>Anonimiza documentos en tu PC antes de subirlos a una IA, sin conexión.</strong></p>

<p align="center">
  <a href="../../releases/latest"><img src="https://img.shields.io/badge/%E2%AC%87%20Descargar%20para%20Windows%2C%20Mac%20y%20Linux-gratis-16a34a?style=for-the-badge" alt="Descargar para Windows, Mac y Linux"></a>
</p>

<p align="center">
  <a href="../../releases/latest"><img src="https://img.shields.io/github/v/release/jesusFernandezGomez/anonimizador-documentos?label=versi%C3%B3n&color=2563eb" alt="Última versión"></a>
  <img src="https://img.shields.io/badge/funciona-sin%20Internet-16a34a" alt="Funciona sin Internet">
  <a href="docs/PRECISION.md"><img src="https://img.shields.io/badge/precisi%C3%B3n-98.9%20%25-16a34a" alt="Precisión 98,9 %"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licencia-AGPL--3.0-blue.svg" alt="Licencia: AGPL v3"></a>
</p>

<p align="center"><b>Español</b> · <a href="README.en.md">English</a></p>

<p align="center"><img src="docs/capturas/demo.gif" width="880" alt="Demostración: se añade un contrato en PDF, el programa detecta nombres, DNI, teléfonos, correos, IBAN y direcciones, muestra el antes y el después y guarda la copia anonimizada"></p>
<p align="center"><sub>Demostración con un contrato de datos inventados.</sub></p>

Aplicación de escritorio para Windows, Mac y Linux, gratuita y de código abierto. Quita nombres, DNI, teléfonos, correos, cuentas bancarias y direcciones de tus PDF, Word y Excel para que puedas usarlos con ChatGPT, Claude, Gemini o Copilot sin entregarles datos personales. Después vuelve a poner los datos reales en la respuesta de la IA.

- **Sin conexión:** todo se hace en tu equipo. Tus documentos nunca salen del PC y no hace falta crear ninguna cuenta.
- **Tú decides:** antes de guardar ves la lista de lo que se va a ocultar y una vista previa del antes y el después.
- **Medido en público:** en cada versión se mide cuánto acierta con documentos inventados: 98,9 % de precisión y 99,8 % de cobertura. Consulta el [informe de precisión](docs/PRECISION.md).
- **Reversible:** guarda en tu PC la tabla de correspondencias para recuperar los datos reales en la respuesta de la IA.

[Instalar](#instalar) · [Aviso legal](AVISO_LEGAL.md) · [Firma y verificación](CODE_SIGNING_POLICY.md) · [Privacidad](CODE_SIGNING_POLICY.md#privacy-policy--política-de-privacidad)

## Guía rápida
1. **Elige los documentos.** Arrástralos a la ventana o haz clic para buscarlos. Marca qué tipos de datos quieres ocultar, o elige un perfil (General, Sanitario, Legal, RR. HH.).
2. **Revisa lo detectado.** Pulsa *Analizar documentos* y desmarca lo que no sea un dato personal. Si falta algo, escríbelo y pulsa *Añadir*. Con *Vista previa* ves el antes y el después.
3. **Guarda y sube a la IA.** Pulsa *Guardar documentos anonimizados*. Se guardan en una carpeta «Anonimizados» y el programa comprueba que no quede nada con pinta de dato personal.
4. **Restaura la respuesta.** Copia la respuesta de la IA en la pestaña *Restaurar respuesta de la IA* y pulsa *Restaurar*: vuelven a aparecer los nombres y datos reales.

| 1. Elegir | 3. Listo | 4. Restaurar |
|---|---|---|
| ![Elegir documentos](docs/capturas/1_elegir.png) | ![Documentos anonimizados](docs/capturas/3_listo.png) | ![Restaurar la respuesta de la IA](docs/capturas/4_restaurar.png) |

*Las capturas usan datos inventados.*

### Tres formas de ocultar
| Modo | Ejemplo | Para qué sirve |
|---|---|---|
| **Etiquetas** | `[PERSONA_1]`, `[DNI_1]` | Lo más claro y seguro. Reversible. |
| **Seudónimos** | *Ainhoa Carrasco Flores*, `72372769A` | Datos inventados pero realistas: el texto se lee con naturalidad y la IA trabaja mejor. Reversible. |
| **Tachado** | `████` | Elimina el dato sin posibilidad de restaurarlo. |

Los seudónimos son coherentes (la misma persona siempre recibe el mismo nombre inventado) y válidos en formato: DNI con letra correcta, IBAN y tarjetas con dígito de control válido, emails en `example.com` y direcciones IP de documentación. Nunca coinciden con un dato real del documento.

## Qué hace
- **Formatos:** PDF (también escaneados, con OCR local), Word, Excel, PowerPoint, LibreOffice (.odt/.ods/.odp), correos (.eml/.msg), TXT, CSV y Markdown.
- **Interfaz en español o inglés:** se elige arriba a la derecha.
- **Detecta:** nombres, DNI/NIE, teléfonos, emails, IBAN, tarjetas, NSS, direcciones, fechas de nacimiento, etc. Funciona en español, catalán, gallego, euskera e inglés, con una IA local de nombres (RoBERTa-BNE, un modelo en español que funciona sin Internet). Consulta el [informe de precisión](docs/PRECISION.md).
- **Perfiles por sector:** General, Sanitario, Legal y RR. HH.
- **Imágenes:** tapa fotos con caras, firmas e imágenes con datos.
- **Revisión:** puedes revisar lo detectado antes de guardar y ver una vista previa antes / después.
- **Limpieza de datos ocultos:** control de cambios, comentarios, texto oculto, hojas y filas ocultas, anotaciones, formularios, adjuntos y metadatos.
- **Comprobación final:** al guardar, avisa si queda algo con pinta de dato personal.
- **Informe:** genera un informe de anonimización en PDF (RGPD).
- **Aviso de versiones nuevas** (opcional): al arrancar te avisa si hay una versión estable nueva para descargarla.
- **Restauración:** la tabla de correspondencias se guarda en tu PC, fuera de la carpeta de documentos, y sirve para restaurar las etiquetas o seudónimos de la respuesta de la IA.

## Instalar
Todo se descarga de la última [versión publicada](../../releases/latest), en el apartado «Assets».

### Windows 10 y 11
- **Instalador:** descarga `Anonimizador_Setup_X.Y.Z.exe` y haz doble clic. No hace falta Python ni nada más.
- **Portable (sin instalar):** descarga `Anonimizador_Portable_X.Y.Z.zip`, descomprímelo donde quieras (también en un USB) y abre `Anonimizador.exe`. No necesita permisos de administrador. La configuración y las tablas de correspondencias se guardan en la subcarpeta `datos`, junto al programa: protégela, porque contiene los datos reales.

### Mac
1. Descarga `Anonimizador_Mac_arm64_X.Y.Z.dmg` si tu Mac tiene chip Apple (M1, M2, M3, M4…) o `Anonimizador_Mac_x86_64_X.Y.Z.dmg` si tiene procesador Intel. Si no lo sabes: menú Apple () > *Acerca de este Mac*.
2. Abre el `.dmg` y arrastra *Anonimizador* a la carpeta *Aplicaciones*.
3. **La primera vez** el Mac dice que no puede verificar el programa, porque no está firmado con un certificado de Apple. Pulsa *OK*, ve a *Ajustes del Sistema > Privacidad y seguridad*, baja hasta *Seguridad* y pulsa **Abrir igualmente**. Solo hace falta una vez.

Necesita macOS 14 o posterior (13 en los Mac con Intel). Los ajustes y las tablas de correspondencias se guardan en `~/Library/Application Support/Anonimizador`.

### Linux
- **AppImage (lo más fácil):** descarga `Anonimizador_Linux_x86_64_X.Y.Z.AppImage`, dale permiso de ejecución (clic derecho > *Propiedades* > *Permitir ejecutar*, o `chmod +x` en una terminal) y ábrelo con doble clic.
- **Carpeta .tar.gz:** descarga `Anonimizador_Linux_x86_64_X.Y.Z.tar.gz`, descomprímelo y ejecuta `./instalar.sh` para añadirlo al menú de aplicaciones (solo para tu usuario, sin contraseña de administrador).

Funciona en distribuciones de 64 bits recientes (Ubuntu 22.04, Debian 12, Fedora 36, Linux Mint 21 o posteriores). Los ajustes y las tablas de correspondencias se guardan en `~/.local/share/Anonimizador`.

### Comprobar la descarga
Cada archivo tiene su `.sha256` para comprobar que la descarga está íntegra. Los programas aún no están firmados con certificado; cómo comprobar la huella en [Firma y verificación](CODE_SIGNING_POLICY.md).

GitHub crea automáticamente los paquetes de los tres sistemas al publicar cada versión; el flujo está en `.github/workflows/instalador.yml`.

> La versión de Mac se compila y se prueba automáticamente en Mac de GitHub (con chip Apple e Intel), pero la han probado pocas personas. Si algo no va bien, [avísanos](../../issues/new/choose).

## Crear el instalador a mano
En Mac o Linux: `bash instalador/empaquetar_mac_linux.sh` (después de los pasos de *Desarrollo*). En Windows: doble clic en `CREAR_INSTALADOR.bat`. Instala Python 3.12 e Inno Setup si faltan, pasa las pruebas y genera `dist\Anonimizador_Setup_4.8.0.exe`. Más detalles en `LEEME.txt`.

## Desarrollo
Cómo está hecho por dentro: [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md). Cómo preparar el entorno, probar y compilar: [CONTRIBUTING.md](CONTRIBUTING.md). Requisitos, diseño, pruebas y riesgos: [documentación de ingeniería](docs/ingenieria/README.md).

```
pip install -r requirements.txt
python instalador/descargar_modelo.py  # modelo de nombres
python -m pytest tests
python Anonimizador.pyw            # abrir la aplicación
python Anonimizador.pyw --autotest # autoprueba completa
```

## Privacidad
Todo el proceso se hace en tu equipo. El programa no envía documentos, textos ni datos personales y no recoge estadísticas de uso. La única conexión es el **aviso de versiones nuevas**, que eliges activar o no al primer arranque (y puedes cambiar en «Acerca de»): solo lee la página pública de versiones de GitHub, que únicamente ve tu dirección IP y la versión del programa. Si no hay Internet, no pasa nada. Más detalles en la [política de privacidad](CODE_SIGNING_POLICY.md#privacy-policy--política-de-privacidad).

## Aviso importante
Es una **herramienta de ayuda y no ofrece ninguna garantía**. La detección es automática y **puede dejar datos personales sin ocultar**, así que revisa siempre el resultado antes de compartirlo. No es asesoramiento jurídico ni garantiza el cumplimiento del RGPD: los modos «Etiquetas» y «Seudónimos» son una seudonimización, no una anonimización. Lee el [aviso legal y las condiciones de uso](AVISO_LEGAL.md).

## Licencia
Software libre bajo la [GNU Affero General Public License v3.0 o posterior](LICENSE).
Copyright (C) 2026 jesusFernandezGomez y colaboradores.

Puedes usarlo, estudiarlo, modificarlo y redistribuirlo. Si distribuyes una versión modificada, o la ofreces como servicio en red, tienes que publicar su código fuente bajo la misma licencia.
Los componentes de terceros y sus licencias están en [LICENCIAS_TERCEROS.md](LICENCIAS_TERCEROS.md).
