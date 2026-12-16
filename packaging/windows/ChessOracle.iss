#define AppVersion GetEnv("CHESSORACLE_APP_VERSION")
#define SourceDir GetEnv("CHESSORACLE_SOURCE_DIR")
#define OutputDir GetEnv("CHESSORACLE_OUTPUT_DIR")

#if AppVersion == ""
  #error "CHESSORACLE_APP_VERSION is required."
#endif
#if SourceDir == ""
  #error "CHESSORACLE_SOURCE_DIR is required."
#endif
#if OutputDir == ""
  #error "CHESSORACLE_OUTPUT_DIR is required."
#endif

[Setup]
AppId={{A4A7C62C-3012-4A94-9D52-1EA02AC62570}
AppName=ChessOracle
AppVersion={#AppVersion}
AppVerName=ChessOracle {#AppVersion}
AppPublisher=manki202
AppPublisherURL=https://github.com/manki202/ChessOracle
DefaultDirName={localappdata}\Programs\ChessOracle
DefaultGroupName=ChessOracle
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\ChessOracle.exe
OutputDir={#OutputDir}
OutputBaseFilename=ChessOracle-v{#AppVersion}-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
VersionInfoVersion={#AppVersion}.0
VersionInfoProductName=ChessOracle

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\ChessOracle"; Filename: "{app}\ChessOracle.exe"
Name: "{autodesktop}\ChessOracle"; Filename: "{app}\ChessOracle.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ChessOracle.exe"; Description: "Launch ChessOracle"; Flags: postinstall nowait skipifsilent

[Code]
var
  FairPlayPage: TInputOptionWizardPage;

procedure InitializeWizard;
begin
  FairPlayPage := CreateInputOptionPage(
    wpWelcome,
    'Fair-play acknowledgment',
    'Please read before installing ChessOracle',
    'ChessOracle provides chess-engine analysis and hints. Using engine assistance in live games against people breaks Chess.com, Lichess, and tournament fair-play rules.' + #13#10 + #13#10 +
    'Use ChessOracle only for analysis, practice, review, and training where engine assistance is allowed.' + #13#10 + #13#10 +
    'Engine binaries are not bundled. At first launch, ChessOracle searches for an existing Stockfish engine and downloads the official Windows build if none is configured. Maia is optional and can be installed from the app.',
    False,
    False);
  FairPlayPage.Add('I understand and agree to use ChessOracle only where engine assistance is allowed.');
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = FairPlayPage.ID then
  begin
    Result := FairPlayPage.Values[0];
    if not Result then
      MsgBox('Please acknowledge the fair-play notice before continuing.',
        mbInformation, MB_OK);
  end;
end;
