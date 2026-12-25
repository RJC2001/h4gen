; Inno Setup script for h4gen.
; Build with packaging\build.ps1, which passes the version from h4gen\__init__.py.
; The compiled application is expected in dist\h4gen.exe (PyInstaller).

#define AppName "h4gen"
#ifndef AppVersion
  #error Pass the version: ISCC.exe /DAppVersion=x.y.z
#endif
#define AppPublisher "h4gen contributors"
#define AppUrl "https://github.com/RJC2001/h4gen"

[Setup]
AppId={{7B2E1A54-8F38-4C2B-9F3E-5D91B6C4A7E1}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}
AppUpdatesURL={#AppUrl}
DefaultDirName={localappdata}\Programs\h4gen
DefaultGroupName=h4gen
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=h4gen-setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\h4gen.exe
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\h4gen.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\maps\Claude\*.h4c"; DestDir: "{app}\maps\Claude"; Flags: ignoreversion
Source: "..\maps\OpenCode\*.h4c"; DestDir: "{app}\maps\OpenCode"; Flags: ignoreversion

[Icons]
Name: "{group}\h4gen"; Filename: "{app}\h4gen.exe"
Name: "{group}\{cm:UninstallProgram,h4gen}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\h4gen"; Filename: "{app}\h4gen.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\h4gen.exe"; Description: "{cm:LaunchProgram,h4gen}"; Flags: nowait postinstall skipifsilent
