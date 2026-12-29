; Inno Setup script - compile with Inno Setup 6 after running build.bat
#define MyAppName "Kinect VMD Polish"
#define MyAppVersion "1.70.5.1"
#define MyAppPublisher "Ryan McBride"

[Setup]
AppId={{8F3A2C41-6B7D-4E19-9A52-1B2C3D4E5F60}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Kinect VMD Polish
DefaultGroupName=Kinect VMD Polish
OutputBaseFilename=Kinect-VMD-Polish-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=kinect-vmd-polish.ico
PrivilegesRequired=lowest

[Files]
Source: "dist\Kinect VMD Polish.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE-icon.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Kinect VMD Polish"; Filename: "{app}\Kinect VMD Polish.exe"; IconFilename: "{app}\Kinect VMD Polish.exe"
Name: "{autodesktop}\Kinect VMD Polish"; Filename: "{app}\Kinect VMD Polish.exe"; IconFilename: "{app}\Kinect VMD Polish.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\Kinect VMD Polish.exe"; Description: "Launch Kinect VMD Polish"; Flags: nowait postinstall skipifsilent
