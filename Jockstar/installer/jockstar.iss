; Build: iscc /DAppVersion=0.1.0 /DSource=..\dist\app /DOut=..\dist installer\jockstar.iss
#ifndef AppVersion
  #error AppVersion is required
#endif
[Setup]
AppId={{6B0F6B5E-6E0C-4F0E-9A0D-3C6B3E0A7F51}
AppName=Jockstar Launcher
AppVersion={#AppVersion}
AppPublisher=Jockstar
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\Jockstar Launcher
DisableProgramGroupPage=yes
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19041
OutputDir={#Out}
OutputBaseFilename=JockstarSetup
SetupIconFile=..\assets\jockstar.ico
UninstallDisplayIcon={app}\JockstarLauncher.exe
UninstallDisplayName=Jockstar Launcher
WizardStyle=modern
WizardImageFile=..\assets\installer-side.png
WizardSmallImageFile=..\assets\mark-256.png
Compression=lzma2/max
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
#ifdef Sign
SignTool=jockstar
SignedUninstaller=yes
#endif

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "{#Source}\..\MicrosoftEdgeWebview2Setup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall; Check: NeedsWebView2

[Icons]
Name: "{autoprograms}\Jockstar Launcher"; Filename: "{app}\JockstarLauncher.exe"
Name: "{autodesktop}\Jockstar Launcher"; Filename: "{app}\JockstarLauncher.exe"; Tasks: desktopicon

[Run]
Filename: "{tmp}\MicrosoftEdgeWebview2Setup.exe"; Parameters: "/silent /install"; StatusMsg: "Installing Microsoft Edge WebView2 Runtime..."; Check: NeedsWebView2
Filename: "{app}\JockstarLauncher.exe"; Description: "Start Jockstar Launcher"; Flags: nowait postinstall skipifsilent

[Code]
const WV2 = 'Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function NeedsWebView2: Boolean;
var V: String;
begin
  Result := not ((RegQueryStringValue(HKLM32, 'SOFTWARE\' + WV2, 'pv', V) and (V <> '') and (V <> '0.0.0.0'))
    or (RegQueryStringValue(HKCU, 'Software\' + WV2, 'pv', V) and (V <> '') and (V <> '0.0.0.0')));
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if Step = usPostUninstall then begin
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Jockstar Launcher');
    { Silent uninstall always keeps player data. }
    if (not UninstallSilent) and DirExists(ExpandConstant('{localappdata}\Jockstar')) then
      if MsgBox('Do you also want to remove the games, saves, and settings in ' + ExpandConstant('{localappdata}\Jockstar') + '?' + #13#10#13#10 + 'Choose No to keep them.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(ExpandConstant('{localappdata}\Jockstar'), True, True, True);
  end;
end;
