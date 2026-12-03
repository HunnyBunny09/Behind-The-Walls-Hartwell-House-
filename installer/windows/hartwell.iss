; Inno Setup script for the Windows installer.
; Built by installer/build_windows.ps1 (or the release workflow):
;   ISCC.exe /DMyAppVersion=1.0.0 installer\windows\hartwell.iss
; Output: dist\HartwellHouse-Setup-<version>.exe

#define MyAppName "Hartwell House"
#define MyAppExe "HartwellHouse.exe"
#ifndef MyAppVersion
  #define MyAppVersion "1.0.0"
#endif

[Setup]
; Never change AppId: it lets a new version update the old one in place.
AppId={{8E4B2C1A-5D7F-4A39-9B61-2F0C7D3E9A41}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher=Hartwell House
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=HartwellHouse-Setup-{#MyAppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Remove the previous version's program files on update. Player data lives in
; %APPDATA%\HartwellHouse, outside the install folder, so it is kept.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\..\build\pyinstaller\dist\HartwellHouse\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{userappdata}\HartwellHouse');
    if DirExists(DataDir) and not UninstallSilent then
    begin
      { Default answer is No: the player's accounts, games and settings are kept. }
      if MsgBox('Also remove my data?' + #13#10 + #13#10 +
                'This deletes your accounts, saved games, leaderboard and settings ' +
                '(including your OpenAI key) from:' + #13#10 + DataDir,
                mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(DataDir, True, True, True);
    end;
  end;
end;
