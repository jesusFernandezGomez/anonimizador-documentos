# Anonimizador de documentos

[![Licencia: AGPL v3](https://img.shields.io/badge/licencia-AGPL--3.0-blue.svg)](LICENSE)

[Descargar](../../releases/latest) · [Aviso legal](AVISO_LEGAL.md) · [Code signing policy](CODE_SIGNING_POLICY.md) · [Privacidad](CODE_SIGNING_POLICY.md#privacy-policy--política-de-privacidad)

Aplicación de escritorio para Windows que anonimiza documentos **en local, sin Internet**, para poder subirlos a una IA sin datos personales. Después permite restaurar los datos reales en la respuesta de la IA.

**Versión estable:** 4.2.1

## Qué hace
- **Formatos:** PDF (también escaneados, con OCR local), Word, Excel, PowerPoint, LibreOffice (.odt/.ods/.odp), correos (.eml/.msg), TXT, CSV y Markdown.
- **Detecta:** nombres, DNI/NIE, teléfonos, emails, IBAN, tarjetas, NSS, direcciones, fechas de nacimiento, etc. Funciona en español, catalán, gallego, euskera e inglés, con una IA local de nombres (spaCy).
- **Perfiles por sector:** General, Sanitario, Legal y RR. HH.
- **Imágenes:** tapa fotos con caras, firmas e imágenes con datos.
- **Revisión:** puedes revisar lo detectado antes de guardar y ver una vista previa antes / después.
- **Limpieza de datos ocultos:** control de cambios, comentarios, texto oculto, hojas y filas ocultas, anotaciones, formularios, adjuntos y metadatos.
- **Comprobación final:** al guardar, avisa si queda algo con pinta de dato personal.
- **Informe:** genera un informe de anonimización en PDF (RGPD).
- **Restauración:** la tabla de correspondencias se guarda en `%APPDATA%`, fuera de la carpeta de documentos, y sirve para restaurar las etiquetas `[PERSONA_1]` de la respuesta de la IA.

## Instalar
Descarga `Anonimizador_Setup_X.Y.Z.exe` de la última [versión publicada](../../releases/latest) y haz doble clic. No hace falta Python ni nada más. Consulta la [code signing policy](CODE_SIGNING_POLICY.md).

El instalador lo crea GitHub automáticamente al publicar cada versión; el flujo está en `.github/workflows/instalador.yml`.

## Crear el instalador a mano
Doble clic en `CREAR_INSTALADOR.bat`. Instala Python 3.12 e Inno Setup si faltan, pasa las pruebas y genera `dist\Anonimizador_Setup_4.2.1.exe`. Más detalles en `LEEME.txt`.

## Desarrollo
```
pip install -r requirements.txt
python -m pytest tests
python Anonimizador.pyw            # abrir la aplicación
python Anonimizador.pyw --autotest # autoprueba completa
```

## Privacidad
Todo el proceso se hace en tu equipo. El programa no se conecta a Internet, no envía documentos ni datos y no recoge estadísticas de uso. Más detalles en la [política de privacidad](CODE_SIGNING_POLICY.md#privacy-policy--política-de-privacidad).

## Aviso importante
Es una **herramienta de ayuda y no ofrece ninguna garantía**. La detección es automática y **puede dejar datos personales sin ocultar**, así que revisa siempre el resultado antes de compartirlo. No es asesoramiento jurídico ni garantiza el cumplimiento del RGPD: el modo «Etiquetas» es una seudonimización, no una anonimización. Lee el [aviso legal y las condiciones de uso](AVISO_LEGAL.md).

## Licencia
Software libre bajo la [GNU Affero General Public License v3.0 o posterior](LICENSE).
Copyright (C) 2026 jesusFernandezGomez y colaboradores.

Puedes usarlo, estudiarlo, modificarlo y redistribuirlo. Si distribuyes una versión modificada, o la ofreces como servicio en red, tienes que publicar su código fuente bajo la misma licencia.
Los componentes de terceros y sus licencias están en [LICENCIAS_TERCEROS.md](LICENCIAS_TERCEROS.md).
