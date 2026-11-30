# Omnissiah - Windows Uninstaller
# Run as Administrator

$ErrorActionPreference = "SilentlyContinue"
$InstallDir = "$env:ProgramFiles\Omnissiah"
$AppDir = "$env:USERPROFILE\.omnissiah"
$TaskName = "Omnissiah"

Write-Host "Uninstalling Omnissiah..." -ForegroundColor Cyan

# 1. Stop and remove Scheduled Task
Write-Host "Removing scheduled task..."
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue

# 2. Remove application directory
if (Test-Path $InstallDir) {
    Write-Host "Removing application files..."
    Remove-Item -Recurse -Force $InstallDir -ErrorAction SilentlyContinue
}

# 3. Remove user data
if (Test-Path $AppDir) {
    Write-Host "Removing user data and settings..."
    Remove-Item -Recurse -Force $AppDir -ErrorAction SilentlyContinue
}

# 4. Optional: remove Ollama model (uncomment if desired)
# $ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
# if (Test-Path $ollama) {
#     & $ollama rm qwen2.5:1.5b
# }

Write-Host "Omnissiah has been uninstalled." -ForegroundColor Green
Write-Host "Note: Ollama itself was left installed. Remove it manually if no longer needed."
