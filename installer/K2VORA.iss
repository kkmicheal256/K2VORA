#define MyAppName "K2VORA"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "K2VORA"
#define MyAppExeName "K2VORA.exe"

[Setup]
AppId={{B75A2C71-5A83-4B7B-9D3B-3A5A5F4C2D81}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\K2VORA
DefaultGroupName=K2VORA
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=..\installer-output
OutputBaseFilename=K2VORA-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\K2VORA\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\K2VORA"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\K2VORA"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch K2VORA"; Flags: postinstall nowait skipifsilent
