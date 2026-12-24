; Inno Setup 6 — نصب‌کننده‌ی SmartBypass (پس از build-exe.bat)
#define AppName "SmartBypass"
#define AppVersion "3.36"

[Setup]
AppId={{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=SmartBypass
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\SmartBypass.exe
SetupIconFile=icon.ico
OutputBaseFilename=SmartBypass-Setup-{#AppVersion}
OutputDir=Output
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
CloseApplications=force

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"
Name: "autostart"; Description: "Start SmartBypass when Windows starts (runs with Administrator rights)"; GroupDescription: "Startup:"; Flags: unchecked

[Files]
Source: "dist\SmartBypass\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\SmartBypass"; Filename: "{app}\SmartBypass.exe"
Name: "{group}\Uninstall SmartBypass"; Filename: "{uninstallexe}"
Name: "{autodesktop}\SmartBypass"; Filename: "{app}\SmartBypass.exe"; Tasks: desktopicon

[Run]
Filename: "schtasks.exe"; Parameters: "/Create /TN SmartBypass /TR ""\""{app}\SmartBypass.exe\"" --no-browser"" /SC ONLOGON /RL HIGHEST /F"; Flags: runhidden; Tasks: autostart
Filename: "{app}\SmartBypass.exe"; Description: "Launch SmartBypass"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "taskkill.exe"; Parameters: "/IM SmartBypass.exe /F"; Flags: runhidden; RunOnceId: "KillApp"
Filename: "schtasks.exe"; Parameters: "/Delete /TN SmartBypass /F"; Flags: runhidden; RunOnceId: "DelTask"
; kill switch: اگر برنامه ناگهانی بسته شده بود، فایروال را برمی‌گرداند
Filename: "{app}\SmartBypass.exe"; Parameters: "--killswitch-off"; Flags: runhidden; RunOnceId: "KsOff"
