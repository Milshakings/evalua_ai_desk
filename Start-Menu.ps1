# ==============================================================================
# MENÚ DE INICIO PARA GESTIÓN DEL PROYECTO EVALUALITE
# ==============================================================================
# Ejecuta este script para gestionar las tareas comunes del proyecto.

# Bucle principal del menú
while ($true) {
    Clear-Host
    Write-Host "==================================================" -ForegroundColor Yellow
    Write-Host "          MENÚ DE GESTIÓN DE EVALUALITE           " -ForegroundColor Yellow
    Write-Host "==================================================" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Selecciona una opción:" -ForegroundColor Cyan
    Write-Host "  [1] Configurar Entorno de Desarrollo" -ForegroundColor White
    Write-Host "      (Ejecutar la primera vez o si cambian las dependencias)"
    Write-Host ""
    Write-Host "  [2] Ejecutar la Aplicación (Modo Desarrollo)" -ForegroundColor White
    Write-Host ""
    Write-Host "  [3] Construir Instalador (.exe)" -ForegroundColor White
    Write-Host "      (Empaqueta la app para distribución)"
    Write-Host ""
    Write-Host "  [q] Salir" -ForegroundColor Red
    Write-Host ""

    $choice = Read-Host -Prompt "Introduce tu elección"

    switch ($choice) {
        "1" {
            Write-Host "Ejecutando Script 1: Configuración del Entorno..."
            ./scripts.ps/1_Setup-Environment.ps1
        }
        "2" {
            Write-Host "Ejecutando Script 2: Iniciar Aplicación..."
            ./scripts.ps/2_Run-Application.ps1
        }
        "3" {
            Write-Host "Ejecutando Script 3: Construir Instalador..."
            ./scripts.ps/3_Build-Installer.ps1
        }
        "q" {
            Write-Host "Saliendo del menú de gestión."
            return
        }
        default {
            Write-Host "Opción no válida. Por favor, intenta de nuevo." -ForegroundColor Red
        }
    }

    Write-Host ""
    Read-Host -Prompt "Presiona Enter para volver al menú..."
}
