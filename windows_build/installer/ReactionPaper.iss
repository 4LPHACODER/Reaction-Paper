; Inno Setup — Reaction Paper (per-user, onedir input).
; Version is rewritten by build_installer.ps1 from src.core.version.

#define MyAppName "Reaction Paper"
#define MyAppVersion "1.2.0"
#define MyAppPublisher "Reaction Paper"
#define MyAppExeName "ReactionPaper.exe"
#define MyAppId "{{A8F3C2E1-9B4D-4F2A-8C1E-REACTIONPAPER01}"

[Setup]
AppId={#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\ReactionPaper
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\releases
OutputBaseFilename=ReactionPaper-Setup-x64
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName}
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
; Onedir layout produced by windows_build/build.ps1 -Mode Onedir
Source: "..\dist\onedir\ReactionPaper\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent

[Code]
function InitializeUninstall(): Boolean;
begin
  Result := True;
  MsgBox('User data under %LOCALAPPDATA%\ReactionPaper (captures, PDFs, history) will be preserved by default.', mbInformation, MB_OK);
end;
