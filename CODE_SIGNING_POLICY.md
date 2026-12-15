# Code signing policy

*Política de firma de código*

Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

*Firma de código gratuita de [SignPath.io](https://about.signpath.io/), con certificado de [SignPath Foundation](https://signpath.org/).*

> Estado: la solicitud a SignPath Foundation está pendiente. Hasta que se apruebe, los instaladores publicados no están firmados.

## Qué se firma
- `Anonimizador.exe`, el programa empaquetado con PyInstaller.
- `Anonimizador_Setup_<versión>.exe`, el instalador creado con Inno Setup.

Los binarios se compilan **solo a partir del código de este repositorio**, con el flujo público de GitHub Actions
[`.github/workflows/instalador.yml`](.github/workflows/instalador.yml), en máquinas de GitHub. Nunca se firman
binarios compilados en un equipo personal. Cada solicitud de firma se aprueba a mano antes de firmarse, y solo
se firman versiones publicadas.

En las [versiones publicadas](../../releases) cada instalador va con su huella SHA-256.

## Equipo y funciones (team roles)
| Función | Miembros |
|---|---|
| Committers y reviewers (autores y revisores) | [jesusFernandezGomez](https://github.com/jesusFernandezGomez) |
| Approvers (aprueban cada firma) | [jesusFernandezGomez](https://github.com/jesusFernandezGomez) |

Los cambios de otras personas (pull requests) los revisa un miembro del equipo antes de integrarlos. Todos los
miembros usan autenticación en dos pasos (2FA) en GitHub y en SignPath.

## Privacy policy / Política de privacidad
This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.

*Este programa no transmite ninguna información a otros sistemas en red, salvo que lo pida expresamente el
usuario o la persona que lo instala o lo usa.* Todo el proceso de los documentos se hace en el equipo: el programa
no envía documentos, textos ni datos personales y no recoge estadísticas de uso.

**Update check / Comprobación de versiones nuevas.** The only network connection is an optional check for new
stable versions. The user turns it on or off on first start (and later in «Acerca de»). When on, at start-up the
program reads the public GitHub page of the latest release (`api.github.com/repos/jesusFernandezGomez/anonimizador-documentos/releases/latest`).
It sends no documents, text or personal data; GitHub only sees the IP address and the program name and version.
It can be disabled for a whole computer with the environment variable `ANONIMIZADOR_SIN_ACTUALIZACIONES=1`.

*La única conexión es la comprobación opcional de versiones nuevas. El usuario la activa o desactiva al primer
arranque (y después en «Acerca de»). Si está activada, al arrancar el programa lee la página pública de la última
versión en GitHub. No envía documentos, textos ni datos personales; GitHub solo ve la dirección IP y el nombre y la
versión del programa. Se puede desactivar en todo un equipo con la variable de entorno
`ANONIMIZADOR_SIN_ACTUALIZACIONES=1`.*

Solo el script opcional
`CREAR_INSTALADOR.bat`, para compilar el programa a mano, descarga componentes de Python, de PyPI y de GitHub.

Más información en el [aviso legal](AVISO_LEGAL.md).
