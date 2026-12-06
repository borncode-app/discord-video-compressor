[Setup]
AppId={{E8B6B4E5-2A59-4A6E-9D37-0D2F1B5D9B9F}
AppName=BornCode Compress
AppVersion=1.2.0
AppPublisher=BornCode
AppPublisherURL=https://github.com/borncode-app
DefaultDirName={autopf}\Compress to 9MB
DefaultGroupName=BornCode Compress
UninstallDisplayIcon={app}\app.exe
SetupIconFile=assets\brand\borncode-video.ico
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
OutputBaseFilename=Setup_BornCodeCompress
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "dist\app.exe"; DestDir: "{app}"; DestName: "app.exe"; Flags: ignoreversion
Source: "ffmpeg.exe";  DestDir: "{app}"; Flags: ignoreversion
Source: "ffprobe.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\BornCode Compress"; Filename: "{app}\app.exe"

Name: "{autodesktop}\BornCode Compress"; Filename: "{app}\app.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create desktop icon"

[Registry]
; Remove the old all-files entries from earlier versions.
Root: HKLM; Subkey: "Software\Classes\*\shell\CompressTo9MB"; Flags: deletekey
Root: HKLM; Subkey: "Software\Classes\*\shell\CompressVideo"; Flags: deletekey

; Video files only (perceived type = video); never documents, folders or programs.
Root: HKLM; Subkey: "Software\Classes\SystemFileAssociations\video\shell\CompressTo9MB"; \
  ValueType: string; ValueName: ""; ValueData: "Compress to ~9MB"; Flags: uninsdeletekey
Root: HKLM; Subkey: "Software\Classes\SystemFileAssociations\video\shell\CompressTo9MB"; \
  ValueType: string; ValueName: "Icon"; ValueData: """{app}\app.exe"""
Root: HKLM; Subkey: "Software\Classes\SystemFileAssociations\video\shell\CompressTo9MB\command"; \
  ValueType: string; ValueName: ""; ValueData: """{app}\app.exe"" ""%1"""

[Run]
Filename: "{app}\app.exe"; Description: "Open BornCode Compress"; Flags: nowait postinstall skipifsilent
