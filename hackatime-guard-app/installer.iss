; Inno Setup script: a normal Windows installer (Start Menu, uninstaller, optional start with Windows)
#ifndef AppVersion
  #define AppVersion "2.1.0"
#endif
[Setup]
AppId={{6C1F2A52-4B0E-4E55-9D3B-6F1A7C0A5B21}
AppName=Hackatime Guard
AppVersion={#AppVersion}
AppPublisher=Hackatime Guard
DefaultDirName={autopf}\Hackatime Guard
DefaultGroupName=Hackatime Guard
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\HackatimeGuard.exe
OutputDir=dist
OutputBaseFilename=HackatimeGuard-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
Name: "autostart"; Description: "Start Hackatime Guard when I sign in to Windows"

[Files]
Source: "dist\HackatimeGuard.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Hackatime Guard"; Filename: "{app}\HackatimeGuard.exe"
Name: "{autodesktop}\Hackatime Guard"; Filename: "{app}\HackatimeGuard.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "HackatimeGuard"; ValueData: """{app}\HackatimeGuard.exe"" run"; Tasks: autostart; Flags: uninsdeletevalue

[Run]
Filename: "{app}\HackatimeGuard.exe"; Description: "Open Hackatime Guard now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; give the user's Hackatime setting back BEFORE the program is deleted, otherwise their editor would keep pointing at a Guard that no longer exists
Filename: "{app}\HackatimeGuard.exe"; Parameters: "cleanup"; Flags: runhidden waituntilterminated; RunOnceId: "GuardCleanup"

[Code]
procedure StopGuard();
var R: Integer;
begin
  Exec('taskkill.exe', '/F /IM HackatimeGuard.exe', '', SW_HIDE, ewWaitUntilTerminated, R);
end;
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopGuard();   { upgrading: close the running copy first }
  Result := '';
end;
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then StopGuard();
end;
