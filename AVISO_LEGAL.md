# Aviso legal y condiciones de uso

**Anonimizador de documentos** es software libre y de código abierto, publicado bajo la licencia
**GNU Affero General Public License v3.0 o posterior (AGPL-3.0-or-later)**. Ver [LICENSE](LICENSE).

Al instalar o usar el programa aceptas estas condiciones.

## 1. Sin garantía
El programa se ofrece **«tal cual», sin garantía de ningún tipo**, ni expresa ni implícita. No se
garantiza que funcione sin errores ni que sirva para un fin concreto (artículos 15 y 16 de la licencia).

## 2. La detección automática no es perfecta
Es una **herramienta de ayuda**. La detección es automática y puede:
- **dejar datos personales sin ocultar**: nombres poco comunes, datos mal escaneados, formatos no previstos,
  texto dentro de imágenes, etc.;
- ocultar información que no es personal.

**Revisa siempre el documento resultante antes de compartirlo o subirlo a cualquier servicio.**
La revisión, la comprobación final y el informe son ayudas. No certifican que el documento esté libre de
datos personales.

## 3. No es asesoramiento jurídico
El programa no es asesoramiento legal y no garantiza el cumplimiento del RGPD, de la LOPDGDD ni de otra
normativa. En concreto:
- Los modos **«Etiquetas»** (`[PERSONA_1]`…) y **«Seudónimos»** (datos inventados) con tabla de correspondencias son una **seudonimización**, no una
  anonimización en el sentido del RGPD (considerando 26). Quien tenga la tabla puede recuperar los datos.
- El modo **«Tachado»** no guarda tabla, pero el contexto del documento puede seguir permitiendo
  identificar a una persona.

Tú decides qué documentos tratas y con qué servicios los compartes. Por tanto, eres responsable de
cumplir la normativa de protección de datos, tus deberes de confidencialidad o secreto profesional y las
condiciones de uso de los servicios de IA que utilices.

## 4. Tabla de correspondencias
La tabla que permite restaurar los datos se guarda solo en tu equipo
(`%APPDATA%\Anonimizador\claves`). Protégela y no la compartas: contiene los datos reales.

## 5. Privacidad
El programa funciona de forma local. **No envía documentos ni datos a Internet** y no recoge
estadísticas de uso. La única conexión es la comprobación opcional de versiones nuevas, que
el usuario puede activar o desactivar: solo lee la página pública de versiones del proyecto en
GitHub, que únicamente ve la dirección IP y la versión del programa.

## 6. Limitación de responsabilidad
En la medida en que lo permita la ley, los autores y colaboradores no responden de ningún daño,
pérdida de datos, sanción o perjuicio derivado del uso del programa o de la imposibilidad de usarlo.

## 7. Componentes de terceros
Incluye componentes de código abierto con sus propias licencias. Ver
[LICENCIAS_TERCEROS.md](LICENCIAS_TERCEROS.md).

---

### English summary
Free and open source software under AGPL-3.0-or-later, provided **"as is", without any warranty**.
Detection is automatic and **may miss personal data**, so always review the output before sharing it.
This is not legal advice and does not guarantee GDPR compliance. Reversible labels are
pseudonymisation, not anonymisation. You are responsible for how you use the program and the documents.
Documents are processed locally and never sent anywhere. The only network connection is an optional,
user-controlled check for new versions that reads the public GitHub releases page.
