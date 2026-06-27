# ==============================================================================
# SCRIPT 3: CONSTRUIR EL INSTALADOR EJECUTABLE
# ==============================================================================
# Este script utiliza PyInstaller para empaquetar la aplicación en un único .exe.

$ProjectRoot = ".."
$VenvName = "venv"
$VenvPath = Join-Path $ProjectRoot $VenvName
$PyInstallerPath = Join-Path $VenvPath "Scripts" "pyinstaller.exe"
$MainScriptPath = Join-Path $ProjectRoot "src" "main.py"

Write-Host "=================================" -ForegroundColor Cyan
Write-Host "   INICIANDO COMPILACIÓN EXE     "
Write-Host "=================================" -ForegroundColor Cyan

if (-not (Test-Path $PyInstallerPath)) {
    Write-Error "No se encuentra PyInstaller en '$PyInstallerPath'."
    Write-Error "Por favor, ejecuta primero el script '1_Setup-Environment.ps1' para configurar el entorno."
    exit 1
}

# Navegar a la raíz del proyecto
Push-Location $ProjectRoot

$AppName = "EvaluaLite"
$DistPath = "dist_installer"

Write-Host "Limpiando compilaciones anteriores (carpetas build, dist y archivo .spec)..."
Remove-Item -Path "./build" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path "./$DistPath" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path "./$AppName.spec" -Force -ErrorAction SilentlyContinue

Write-Host "Iniciando PyInstaller. Este proceso puede tardar varios minutos..."

# Argumentos para PyInstaller
$pyinstallerArgs = @(
    "--onefile",
    "--windowed",
    "--name $AppName",
    "--distpath $DistPath",
    $MainScriptPath
)

& $PyInstallerPath $pyinstallerArgs

Write-Host "--------------------------------------------------------" -ForegroundColor Green
if (Test-Path "./$DistPath/$AppName.exe") {
    Write-Host "¡COMPILACIÓN COMPLETADA!" -ForegroundColor Green
    Write-Host "Tu ejecutable se encuentra en la carpeta: $DistPath" -ForegroundColor Green
} else {
    Write-Error "La compilación ha fallado. Revisa los mensajes de PyInstaller para más detalles."
}
Write-Host "--------------------------------------------------------"

Pop-Location
