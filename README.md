# Anonimizador de documentos

[![Licencia: AGPL v3](https://img.shields.io/badge/licencia-AGPL--3.0-blue.svg)](LICENSE)

**Español** · [English](README.en.md)

[Descargar](../../releases/latest) · [Aviso legal](AVISO_LEGAL.md) · [Firma y verificación](CODE_SIGNING_POLICY.md) · [Privacidad](CODE_SIGNING_POLICY.md#privacy-policy--política-de-privacidad)

Aplicación de escritorio para Windows que anonimiza documentos **en local: tus documentos nunca salen de tu PC**, para poder subirlos a una IA sin datos personales. Después permite restaurar los datos reales en la respuesta de la IA.

**Versión estable:** 4.7.1

![Revisión de los datos detectados](docs/capturas/2_revisar.png)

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
Hay dos opciones en la última [versión publicada](../../releases/latest):

- **Instalador:** descarga `Anonimizador_Setup_X.Y.Z.exe` y haz doble clic. No hace falta Python ni nada más.
- **Portable (sin instalar):** descarga `Anonimizador_Portable_X.Y.Z.zip`, descomprímelo donde quieras (también en un USB) y abre `Anonimizador.exe`. No necesita permisos de administrador. La configuración y las tablas de correspondencias se guardan en la subcarpeta `datos`, junto al programa: protégela, porque contiene los datos reales.

Cada archivo tiene su `.sha256` para comprobar que la descarga está íntegra. Los programas aún no están firmados con certificado; cómo comprobar la huella en [Firma y verificación](CODE_SIGNING_POLICY.md).

El instalador y el zip los crea GitHub automáticamente al publicar cada versión; el flujo está en `.github/workflows/instalador.yml`.

## Crear el instalador a mano
Doble clic en `CREAR_INSTALADOR.bat`. Instala Python 3.12 e Inno Setup si faltan, pasa las pruebas y genera `dist\Anonimizador_Setup_4.7.1.exe`. Más detalles en `LEEME.txt`.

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
