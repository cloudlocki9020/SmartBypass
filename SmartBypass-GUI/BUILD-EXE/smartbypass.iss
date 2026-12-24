; Inno Setup 6 — نصب‌کننده‌ی SmartBypass (پس از build-exe.bat)
; UI: فارسی/انگلیسی + تم روشن/تیره (Inno Setup 6.7+) + ذخیره‌ی انتخاب‌ها و انتقال به خود برنامه
#define AppName "SmartBypass"
#define AppVersion "3.46"
#define AppExe "SmartBypass.exe"

[Setup]
AppId={{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=SmartBypass
AppPublisherURL=https://github.com/cloudlocki9020/SmartBypass
AppSupportURL=https://github.com/cloudlocki9020/SmartBypass/issues
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\{#AppExe}
SetupIconFile=icon.ico
OutputBaseFilename=SmartBypass-Setup-{#AppVersion}
OutputDir=Output
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=force
; --- ظاهر: تم روشن/تیره‌ی خودِ نصب‌کننده (Inno Setup 6.6+) ---
; dynamic = خودکار با تم ویندوز؛ کاربر می‌تواند در صفحه‌ی «تم» روشن/تیره را انتخاب کند
WizardStyle=modern dynamic
; --- زبان‌ها: فارسی پیش‌فرض، انگلیسی دوم ---
ShowLanguageDialog=yes
LanguageDetectionMethod=uilanguage

[Languages]
Name: "persian"; MessagesFile: "Persian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl,EnglishMessages.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "{cm:AutoStartProgram,{#AppName}}"; GroupDescription: "{cm:AutoStartProgramGroupDescription}"; Flags: unchecked

[Files]
Source: "dist\SmartBypass\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "schtasks.exe"; Parameters: "/Create /TN SmartBypass /TR ""\""{app}\{#AppExe}\"" --no-browser"" /SC ONLOGON /RL HIGHEST /F"; Flags: runhidden; Tasks: autostart
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

; --- کنترل‌پنل ویندوز: ردیف «SmartBypass» در Programs and Features با آیکون و نسخه ---
; (Inno خودش کلید Uninstall را می‌سازد؛ این‌ها فقط نمایش را کامل می‌کنند)
[Registry]
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: string; ValueName: "DisplayName"; ValueData: "{#AppName}"; Flags: uninsdeletekey
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: string; ValueName: "DisplayVersion"; ValueData: "{#AppVersion}"
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: string; ValueName: "DisplayIcon"; ValueData: "{app}\{#AppExe},0"
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: string; ValueName: "Publisher"; ValueData: "SmartBypass"
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: string; ValueName: "InstallLocation"; ValueData: "{app}"
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: string; ValueName: "UninstallString"; ValueData: """{uninstallexe}"""
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: string; ValueName: "QuietUninstallString"; ValueData: """{uninstallexe}"" /SILENT"
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: string; ValueName: "URLInfoAbout"; ValueData: "https://github.com/cloudlocki9020/SmartBypass"
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: dword; ValueName: "NoModify"; ValueData: "1"
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}}_is1"; ValueType: dword; ValueName: "NoRepair"; ValueData: "1"

[UninstallRun]
Filename: "taskkill.exe"; Parameters: "/IM {#AppExe} /F"; Flags: runhidden; RunOnceId: "KillApp"
Filename: "schtasks.exe"; Parameters: "/Delete /TN SmartBypass /F"; Flags: runhidden; RunOnceId: "DelTask"
; kill switch: اگر برنامه ناگهانی بسته شده بود، فایروال را برمی‌گرداند
Filename: "{app}\{#AppExe}"; Parameters: "--killswitch-off"; Flags: runhidden; RunOnceId: "KsOff"

[Code]
{ ---------------------------------------------------------------------------
  انتخاب‌های نصب‌کننده ذخیره می‌شوند تا بار بعد هم یادش بماند،
  و زبان و تمِ انتخاب‌شده به خودِ برنامه هم منتقل می‌شود (config.json).
  --------------------------------------------------------------------------- }
var
  ThemePage: TInputOptionWizardPage;
  SavedLang: String;
  SavedTheme: String;

function SettingsIni: String;
begin
  Result := AddBackslash(ExpandConstant('{userappdata}')) + 'SmartBypassInstaller.ini';
end;

function ThemeFromIni: String;
var v: String;
begin
  v := GetIniString('ui', 'theme', 'auto', SettingsIni);
  if (v <> 'light') and (v <> 'dark') and (v <> 'auto') then v := 'auto';
  Result := v;
end;

function LangFromIni: String;
var v: String;
begin
  v := GetIniString('ui', 'lang', '', SettingsIni);
  if (v <> 'fa') and (v <> 'en') then v := '';
  Result := v;
end;

procedure InitializeWizard;
begin
  SavedLang := LangFromIni;
  SavedTheme := ThemeFromIni;
  { زبان ذخیره‌شده را نگه می‌داریم تا بعد از ساخت صفحه‌ها اعمال شود }

  ThemePage := CreateInputOptionPage(wpSelectDir,
    CustomMessage('ThemeTitle'), CustomMessage('ThemeSubtitle'),
    CustomMessage('ThemeHint'), True, False);
  ThemePage.Add(CustomMessage('ThemeAuto'));
  ThemePage.Add(CustomMessage('ThemeLight'));
  ThemePage.Add(CustomMessage('ThemeDark'));
  if SavedTheme = 'light' then ThemePage.SelectedValueIndex := 1
  else if SavedTheme = 'dark' then ThemePage.SelectedValueIndex := 2
  else ThemePage.SelectedValueIndex := 0;
end;

function SelectedTheme: String;
begin
  if ThemePage.SelectedValueIndex = 1 then Result := 'light'
  else if ThemePage.SelectedValueIndex = 2 then Result := 'dark'
  else Result := 'auto';
end;

function SelectedLang: String;
begin
  if ActiveLanguage = 'english' then Result := 'en' else Result := 'fa';
end;

{ صفحه‌ی تم فقط انتخاب را ذخیره می‌کند؛ ظاهر خودِ نصب‌کننده را
  WizardStyle=modern dynamic با تم ویندوز هماهنگ می‌کند (Inno Setup 6.6+)
  و انتخاب کاربر به تمِ خود برنامه (gui_theme) منتقل می‌شود. }

{ اطلاعاتی که در صفحه‌ی «آماده‌ی نصب» نمایش داده می‌شود }
function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo,
  MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
var
  th: String;
begin
  if SelectedTheme = 'light' then th := CustomMessage('ThemeLight')
  else if SelectedTheme = 'dark' then th := CustomMessage('ThemeDark')
  else th := CustomMessage('ThemeAuto');
  Result := MemoDirInfo + NewLine + NewLine +
            MemoGroupInfo + NewLine + NewLine +
            MemoTasksInfo + NewLine + NewLine +
            CustomMessage('ThemeTitle') + ': ' + th + NewLine;
end;

{ ادغام ساده‌ی JSON: کلیدهای gui_lang / gui_theme را عوض یا اضافه می‌کند }
function SetJsonKey(Json, Key, Val: String): String;
var
  i, j, k: Integer;
  keyTok: String;
begin
  Result := Json;
  keyTok := '"' + Key + '"';
  i := Pos(keyTok, Result);
  if i = 0 then
  begin
    { اضافه به ابتدای شیء }
    if Length(Result) > 0 then
      Result := Copy(Result, 1, 1) + keyTok + ':"' + Val + '",' + Copy(Result, 2, Length(Result))
    else
      Result := '{"' + Key + '":"' + Val + '"}';
    Exit;
  end;
  { مقدار فعلی را پیدا کن: بعد از "key" تا کاما }
  j := Pos(':', Copy(Result, i + Length(keyTok), Length(Result)));
  if j = 0 then Exit;
  j := i + Length(keyTok) + j; { جای ':' }
  k := j;
  while (k <= Length(Result)) and (Result[k] <> ',') and (Result[k] <> '}') do Inc(k);
  Result := Copy(Result, 1, j) + '"' + Val + '"' + Copy(Result, k, Length(Result));
end;

procedure MergeJson(Path, Cfg, Lang, Theme: String);
var s: String;
begin
  s := Cfg;
  s := SetJsonKey(s, 'gui_lang', Lang);
  s := SetJsonKey(s, 'gui_theme', Theme);
  SaveStringToFile(Path, s, False);
end;

function ReadFileToString(Path: String): String;
var
  Lines: TArrayOfString;
  i: Integer;
  acc: String;
begin
  Result := '';
  if not LoadStringsFromFile(Path, Lines) then
  begin
    Exit;
  end;
  acc := '';
  for i := 0 to GetArrayLength(Lines) - 1 do
    acc := acc + Lines[i];
  Result := acc;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  cfg, cfgPath: String;
  lang, theme: String;
begin
  if CurStep = ssPostInstall then
  begin
    lang := SelectedLang;
    theme := SelectedTheme;
    SetIniString('ui', 'lang', lang, SettingsIni);
    SetIniString('ui', 'theme', theme, SettingsIni);

    { انتقال به خود برنامه: gui_lang و gui_theme در ~/.smartbypass/config.json }
    cfgPath := GetEnv('USERPROFILE') + '\.smartbypass\config.json';
    cfg := '';
    if FileExists(cfgPath) then
    begin
        cfg := ReadFileToString(cfgPath);
    end;

    if cfg = '' then
    begin
      { فایل تنظیمات هنوز ساخته نشده؛ فقط وقتی پوشه هست و برنامه قبلاً اجرا نشده
        دست نمی‌زنیم تا برنامه خودش config کامل بسازد }
    end
    else
    begin
      MergeJson(cfgPath, cfg, lang, theme);
    end;
  end;
end;

