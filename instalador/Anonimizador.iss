; Instalador de Windows del Anonimizador (Inno Setup 6)
#define AppName "Anonimizador de documentos"
#define AppVersion "4.5.0"
#define AppExe "Anonimizador.exe"

[Setup]
AppId={{6E2B7B1C-4C1A-4F7E-9C2D-3A7F51D20A11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Anonimizador de documentos (software libre, AGPL-3.0)
DefaultDirName={autopf}\Anonimizador
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=Anonimizador_Setup_{#AppVersion}
SetupIconFile=..\icono.ico
LicenseFile=CONDICIONES.txt
AppPublisherURL=https://github.com/jesusFernandezGomez/anonimizador-documentos
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}
VersionInfoVersion={#AppVersion}
VersionInfoDescription=Instalador de {#AppName}
VersionInfoCopyright=Copyright (C) 2026 jesusFernandezGomez y colaboradores. AGPL-3.0-or-later
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "escritorio"; Description: "Crear un icono en el Escritorio"; GroupDescription: "Iconos adicionales:"
Name: "enviara"; Description: "Añadir «Enviar a > Anonimizador» al menú del clic derecho"; GroupDescription: "Iconos adicionales:"

[Files]
Source: "..\dist\Anonimizador\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "CONDICIONES.txt"; DestDir: "{app}"; DestName: "AVISO_LEGAL.txt"; Flags: ignoreversion
Source: "..\LICENCIAS_TERCEROS.md"; DestDir: "{app}"; DestName: "LICENCIAS_TERCEROS.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\Desinstalar {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: escritorio
Name: "{usersendto}\Anonimizador"; Filename: "{app}\{#AppExe}"; Tasks: enviara

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir el Anonimizador ahora"; Flags: nowait postinstall skipifsilent
