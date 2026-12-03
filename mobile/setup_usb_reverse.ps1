# Forwards the phone's localhost port to the PC over USB (adb reverse).
# Usage (from the repository root): powershell -ExecutionPolicy Bypass -File mobile\setup_usb_reverse.ps1 [-Port 8000]
# Then set the app's server address to http://127.0.0.1:<Port>.

param(
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'

if (-not (Get-Command adb -ErrorAction SilentlyContinue)) {
    Write-Error 'adb introuvable. Installez Android platform-tools et ajoutez-le au PATH.'
    exit 1
}

$devices = adb devices | Select-Object -Skip 1 | Where-Object { $_ -match '\tdevice$' }
if (-not $devices) {
    Write-Error 'Aucun appareil Android autorisé. Activez le débogage USB et acceptez la clé RSA sur le téléphone.'
    exit 1
}

adb reverse "tcp:$Port" "tcp:$Port"
if ($LASTEXITCODE -ne 0) {
    Write-Error 'La commande adb reverse a échoué.'
    exit $LASTEXITCODE
}

adb reverse --list
Write-Host "Téléphone relié au PC sur le port $Port. Dans l'application, utilisez l'adresse : http://127.0.0.1:$Port"
