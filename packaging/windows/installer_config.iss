; Inno Setup script (prepare-only). Build on Windows with Inno Setup Compiler.
; Unverified from Fedora/Linux — run build_windows.ps1 first, then compile this script on Windows.

#define MyAppName "Reaction Paper"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Reaction Paper"
#define MyAppExeName "ReactionPaper.exe"

[Setup]
AppId={{A8F3C2E1-9B4D-4F2A-8C1E-REACTIONPAPER01}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\Reaction Paper
DefaultGroupName={#MyAppName}
OutputDir=..\..\dist
OutputBaseFilename=ReactionPaper-{#MyAppVersion}-windows-x86_64-setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest

[Files]
Source: "..\..\dist\ReactionPaper\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent