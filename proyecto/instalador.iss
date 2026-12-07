[Setup]
AppName=IPR Durango
AppVersion=1.0
DefaultDirName={autopf}\IPR_Durango
DefaultGroupName=IPR Durango
LicenseFile=terminos.txt
OutputDir=instalador_final
OutputBaseFilename=IPR_Durango
SetupIconFile=assets\logo-ipr.ico
Compression=lzma
SolidCompression=yes
PrivilegesRequired=lowest

[Files]
Source: "dist\IPR_Durango.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\IPR Durango"; Filename: "{app}\IPR_Durango.exe"
Name: "{autodesktop}\IPR Durango"; Filename: "{app}\IPR_Durango.exe"

[Run]
Filename: "{app}\IPR_Durango.exe"; Description: "Ejecutar IPR Durango"; Flags: nowait postinstall skipifsilent