# ==============================================================================
# SCRIPT 2: EJECUTAR LA APLICACIÓN EN MODO DESARROLLO
# ==============================================================================
# Este script lanza la aplicación usando el entorno virtual.

$ProjectRoot = ".."
$VenvName = "venv"
$VenvPath = Join-Path $ProjectRoot $VenvName
$PythonPath = Join-Path $VenvPath "Scripts" "python.exe"
$MainScriptPath = Join-Path $ProjectRoot "src" "main.py"

Write-Host "=================================" -ForegroundColor Cyan
Write-Host "     INICIANDO EVALUALITE...     "
Write-Host "=================================" -ForegroundColor Cyan

if (-not (Test-Path $PythonPath)) {
    Write-Error "No se encuentra el intérprete de Python en '$PythonPath'."
    Write-Error "Por favor, ejecuta primero el script '1_Setup-Environment.ps1' para configurar el entorno."
    exit 1
}

if (-not (Test-Path $MainScriptPath)) {
    Write-Error "No se encuentra el script principal de la aplicación en '$MainScriptPath'."
    exit 1
}

# Navegar a la raíz del proyecto para que las rutas relativas funcionen correctamente
Push-Location $ProjectRoot

Write-Host "Ejecutando: $PythonPath $MainScriptPath"
Write-Host "La ventana de la aplicación aparecerá en breve..."

& $PythonPath $MainScriptPath

Pop-Location

Write-Host "La aplicación se ha cerrado."
