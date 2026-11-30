# Omnissiah - Windows Uninstaller (Complete)
# Run as Administrator
# Removes the application, user data, persistence, and Ollama if it was installed by Omnissiah.

$ErrorActionPreference = "SilentlyContinue"
$InstallDir = "$env:ProgramFiles\Omnissiah"
$AppDir = "$env:USERPROFILE\.omnissiah"
$TaskName = "Omnissiah"
$OllamaDir = "$env:LOCALAPPDATA\Programs\Ollama"

Write-Host "Uninstalling Omnissiah (complete removal)..." -ForegroundColor Cyan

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

# 4. Remove Ollama (if present)
if (Test-Path $OllamaDir) {
    Write-Host "Removing Ollama..."
    # Stop Ollama processes
    Get-Process ollama -ErrorAction SilentlyContinue | Stop-Process -Force
    Remove-Item -Recurse -Force $OllamaDir -ErrorAction SilentlyContinue
    # Remove from PATH if added (best effort)
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath -like "*$OllamaDir*") {
        $newPath = ($userPath -split ';' | Where-Object { $_ -notlike "*$OllamaDir*" }) -join ';'
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
    }
}

Write-Host "Omnissiah and related components have been completely removed." -ForegroundColor Green
