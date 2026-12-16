# Manifiesto de winget

Esta carpeta contiene el manifiesto del paquete `jesusFernandezGomez.Anonimizador` para el
[repositorio comunitario de winget](https://github.com/microsoft/winget-pkgs). Una vez aceptado,
el programa se instala con:

```
winget install jesusFernandezGomez.Anonimizador
```

La estructura de `manifests/` es la misma que en `microsoft/winget-pkgs`, así que la carpeta de la
versión se copia tal cual al enviar el pull request.

## Comprobarlo en un PC con Windows

```
winget validate --manifest winget\manifests\j\jesusFernandezGomez\Anonimizador\4.7.1
winget settings --enable LocalManifestFiles
winget install --manifest winget\manifests\j\jesusFernandezGomez\Anonimizador\4.7.1
```

## Nueva versión

En cada versión cambian `PackageVersion`, `InstallerUrl`, `InstallerSha256` (el valor del fichero
`.sha256` de la versión, en mayúsculas), `ReleaseDate`, `ReleaseNotesUrl` y el número de versión de
`DisplayName`. Con [wingetcreate](https://github.com/microsoft/winget-create) se hace de una vez:

```
wingetcreate update jesusFernandezGomez.Anonimizador --version X.Y.Z --urls <url del instalador> --submit
```

Notas: el instalador (Inno Setup) se instala por usuario sin pedir permisos de administrador, por eso
`Scope: user`. El instalador no está firmado; winget lo admite, pero el análisis de Microsoft puede
tardar algo más.
