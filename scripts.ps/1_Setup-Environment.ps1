# ==============================================================================
# SCRIPT 1: CONFIGURACIÓN DEL ENTORNO DE DESARROLLO
# ==============================================================================
# Este script prepara todo lo necesario para empezar a desarrollar.

# --- 1. Definición de Variables ---
$ProjectRoot = ".."
$VenvName = "venv"
$VenvPath = Join-Path $ProjectRoot $VenvName

Write-Host "=================================" -ForegroundColor Cyan
Write-Host "    INICIANDO CONFIGURACIÓN      "
Write-Host "=================================" -ForegroundColor Cyan

# --- 2. Navegar a la raíz del proyecto --- 
Push-Location $ProjectRoot

# --- 3. Crear el Archivo requirements.txt ---
Write-Host "[PASO 1/3] Creando archivo 'requirements.txt'..."
$requirements = @"
--extra-index-url https://download.pytorch.org/whl/cpu
certifi==2024.2.2
charset-normalizer==3.3.2
idna==3.7
Ollama==0.1.8
Pillow==10.3.0
PyInstaller==6.6.0
requests==2.31.0
urllib3==2.2.1
easyocr==1.7.1
"@
Set-Content -Path "requirements.txt" -Value $requirements
Write-Host "'requirements.txt' creado/actualizado con éxito." -ForegroundColor Green

# --- 4. Crear el Entorno Virtual (si no existe) ---
Write-Host "[PASO 2/3] Verificando entorno virtual..."
if (-not (Test-Path -Path $VenvPath)) {
    Write-Host "Creando entorno virtual en '$VenvPath'. Esto puede tardar un momento..."
    try {
        python -m venv $VenvName
        Write-Host "Entorno virtual creado con éxito." -ForegroundColor Green
    } catch {
        Write-Error "Error al crear el entorno virtual. Asegúrate de que Python esté instalado y añadido a tu PATH."
        Pop-Location
        exit 1
    }
} else {
    Write-Host "El entorno virtual ya existe." -ForegroundColor Green
}

# --- 5. Instalar las Dependencias ---
Write-Host "[PASO 3/3] Instalando dependencias desde requirements.txt..."
Write-Host "(Esto puede tardar varios minutos la primera vez. Sé paciente)."

$PipPath = Join-Path $VenvPath "Scripts" "pip.exe"

if (-not (Test-Path $PipPath)) {
    Write-Error "No se encontró pip en '$PipPath'. La creación del entorno virtual pudo haber fallado."
    Pop-Location
    exit 1
}

& $PipPath install -r requirements.txt

Write-Host "--------------------------------------------------------" -ForegroundColor Green
Write-Host "¡ENTORNO CONFIGURADO! Ya puedes ejecutar la aplicación." -ForegroundColor Green
Write-Host "--------------------------------------------------------"

# Volver a la ubicación original
Pop-Location
