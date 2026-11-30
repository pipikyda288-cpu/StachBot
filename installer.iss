[Setup]
AppId=StashAssistant.Native
AppName=Stash Assistant
AppVersion=21.0
DefaultDirName={localappdata}\Programs\StashAssistant
DefaultGroupName=Stash Assistant
PrivilegesRequired=lowest
OutputDir=installer-output
OutputBaseFilename=StashAssistant-Setup-x64
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\StashAssistant.exe
[Files]
Source: "publish\StashAssistant.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\Stash Assistant"; Filename: "{app}\StashAssistant.exe"
Name: "{autodesktop}\Stash Assistant"; Filename: "{app}\StashAssistant.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create desktop shortcut"; Flags: unchecked
