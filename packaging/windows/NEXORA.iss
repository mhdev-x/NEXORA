; Installateur Windows de NEXORA, compile par Inno Setup 6.
; Il installe l'application dans le dossier personnel de l'utilisateur,
; sans demander les droits administrateur.

#define MyAppName "NEXORA"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Equipe NEXORA"
#define MyAppExeName "NEXORA.exe"

[Setup]
AppId={{5B1B9E87-4F0A-4C9F-9B47-7A2E3F6E8D12}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=NEXORA-Setup
SetupIconFile=..\..\assets\nexora.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
VersionInfoDescription=Installateur de NEXORA
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Creer un raccourci sur le Bureau"; GroupDescription: "Liens :"; Flags: checkedonce

[Files]
Source: "..\..\dist\NEXORA\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Lancer NEXORA"; Flags: nowait postinstall skipifsilent
