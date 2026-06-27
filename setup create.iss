; Inno Setup Script para EvaluaLite
; Herramienta gratuita para uso comercial y no comercial.
; Licencia: https://jrsoftware.org/isinfo.php#license

// --- Definiciones Globales ---
#define MyAppName "EvaluaLite"
#define MyAppVersion "1.0"
#define MyAppPublisher "Idiomania Idiomas"
#define MyAppURL "https://www.idiomania.cl"
#define MyAppExeName "EvaluaLite.exe"

[Setup]
AppId={{DA97F42B-6296-4CCB-9877-3CA55743ACAB}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
DisableProgramGroupPage=yes
OutputBaseFilename=Setup-EvaluaLite-v{#MyAppVersion}
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "OllamaSetup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
; 1. Instala Ollama (si es necesario) usando una función de chequeo personalizada
Filename: "{tmp}\OllamaSetup.exe"; Parameters: "/S"; StatusMsg: "Instalando el motor de IA (Ollama)..."; Flags: waituntilterminated; Check: ShouldInstallOllama

; 2. Descarga el modelo de IA usando la ruta completa (más robusto)
Filename: "{localappdata}\Programs\Ollama\ollama.exe"; Parameters: "pull phi3:mini"; StatusMsg: "Descargando modelo de IA (phi3:mini). Por favor, espere..."; Flags: waituntilterminated runhidden;

; 3. Ofrece iniciar EvaluaLite al final de la instalación
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
function ShouldInstallOllama(): Boolean;
begin
  // Devuelve True (continuar con la instalación de Ollama) si la clave de desinstalación NO existe.
  // Busca la clave en el registro del USUARIO ACTUAL (HKCU), que es donde Ollama se registra.
  Result := not RegKeyExists(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\Ollama');
end;
