# Anonimizador de documentos

Aplicación de escritorio para Windows que anonimiza documentos **en local, sin Internet**, para poder subirlos a una IA sin datos personales. Después permite restaurar los datos reales en la respuesta de la IA.

**Versión estable:** 4.2.0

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
Descarga `Anonimizador_Setup_X.Y.Z.exe` de la última [versión publicada](../../releases/latest) y haz doble clic. No hace falta Python ni nada más.

El instalador lo crea GitHub automáticamente al publicar cada versión; el flujo está en `.github/workflows/instalador.yml`.

## Crear el instalador a mano
Doble clic en `CREAR_INSTALADOR.bat`. Instala Python 3.12 e Inno Setup si faltan, pasa las pruebas y genera `dist\Anonimizador_Setup_4.2.0.exe`. Más detalles en `LEEME.txt`.

## Desarrollo
```
pip install -r requirements.txt
python -m pytest tests
python Anonimizador.pyw            # abrir la aplicación
python Anonimizador.pyw --autotest # autoprueba completa
```
