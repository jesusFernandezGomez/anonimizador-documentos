# Code signing policy

*Política de firma de código y verificación de descargas*

> **Estado: los programas publicados no están firmados con un certificado de firma de código.**
> Una solicitud de firma gratuita a SignPath Foundation no fue aprobada (piden más visibilidad pública del
> proyecto). Se puede volver a solicitar más adelante. Mientras tanto, Windows puede mostrar «Windows protegió
> su PC»: pulsa «Más información» y luego «Ejecutar de todas formas», después de comprobar la huella SHA-256.
>
> *Status: published binaries are **not** code-signed. Verify each download with its SHA-256 checksum.*

## Cómo comprobar que la descarga es auténtica
Cada archivo de las [versiones publicadas](../../releases) va acompañado de un archivo `.sha256` con su huella.
En PowerShell:

```
Get-FileHash .\Anonimizador_Setup_X.Y.Z.exe -Algorithm SHA256
```

El resultado debe coincidir con el contenido del `.sha256` que está junto al archivo en la misma versión.

## Cómo se compilan los programas
- `Anonimizador.exe`, el programa empaquetado con PyInstaller.
- `Anonimizador_Setup_<versión>.exe`, el instalador creado con Inno Setup.
- `Anonimizador_Portable_<versión>.zip`, la versión portable.

Se compilan **solo a partir del código de este repositorio**, con el flujo público de GitHub Actions
[`.github/workflows/instalador.yml`](.github/workflows/instalador.yml), en máquinas de GitHub, nunca en un
equipo personal. Si en el futuro se firman, cada solicitud de firma se aprobará a mano y solo se firmarán
versiones publicadas; el flujo ya tiene ese paso preparado, pero está desactivado.

## Equipo y funciones (team roles)
| Función | Miembros |
|---|---|
| Committers y reviewers (autores y revisores) | [jesusFernandezGomez](https://github.com/jesusFernandezGomez) |
| Approvers (aprueban cada firma) | [jesusFernandezGomez](https://github.com/jesusFernandezGomez) |

Los cambios de otras personas (pull requests) los revisa un miembro del equipo antes de integrarlos. Todos los
miembros usan autenticación en dos pasos (2FA) en GitHub.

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
