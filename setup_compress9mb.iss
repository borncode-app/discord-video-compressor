[Setup]
AppId={{E8B6B4E5-2A59-4A6E-9D37-0D2F1B5D9B9F}
AppName=Compress to ~9MB
AppVersion=1.0.0
AppPublisher=YourName
DefaultDirName={autopf}\Compress to 9MB
DefaultGroupName=Compress to 9MB
UninstallDisplayIcon={app}\app.exe
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
OutputBaseFilename=Setup_Compress9MB
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "app.exe";     DestDir: "{app}"; Flags: ignoreversion
Source: "ffmpeg.exe";  DestDir: "{app}"; Flags: ignoreversion
Source: "ffprobe.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Start Menu (ใช้ชื่อเต็ม ~9MB)
Name: "{group}\Compress to ~9MB"; Filename: "{app}\app.exe"

; Desktop (ชื่อสั้น Compress to 9MB)
Name: "{autodesktop}\Compress to 9MB"; Filename: "{app}\app.exe"; Tasks: desktopicon

[Tasks]
; ลบ Flags: unchecked → เป็นติ๊กค่าเริ่มต้น
Name: "desktopicon"; Description: "Create desktop icon"

[Registry]
; ลบรายการเดิมที่เคยขึ้นกับไฟล์ทุกชนิด (ถ้ามีจากเวอร์ชันเก่า)
Root: HKLM; Subkey: "Software\Classes\*\shell\CompressTo9MB"; Flags: deletekey
Root: HKLM; Subkey: "Software\Classes\*\shell\CompressVideo"; Flags: deletekey

; แสดงเฉพาะไฟล์วิดีโอ (perceived type = video) ไม่ขึ้นกับไฟล์เอกสาร/โปรแกรม
Root: HKLM; Subkey: "Software\Classes\SystemFileAssociations\video\shell\CompressTo9MB"; \
  ValueType: string; ValueName: ""; ValueData: "Compress to ~9MB"; Flags: uninsdeletekey
Root: HKLM; Subkey: "Software\Classes\SystemFileAssociations\video\shell\CompressTo9MB"; \
  ValueType: string; ValueName: "Icon"; ValueData: """{app}\app.exe"""
Root: HKLM; Subkey: "Software\Classes\SystemFileAssociations\video\shell\CompressTo9MB\command"; \
  ValueType: string; ValueName: ""; ValueData: """{app}\app.exe"" ""%1"""

[Run]
Filename: "{app}\app.exe"; Description: "Open program"; Flags: nowait postinstall skipifsilent
