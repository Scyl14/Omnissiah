# Agentic Host Scanner - Windows Installer (Complete)
# Run as Administrator

$ErrorActionPreference = "Stop"
$InstallDir = "$env:ProgramFiles\AgenticHostScanner"
$ToolsDir = "$InstallDir\tools"
$AppExe = "$InstallDir\AgenticHostScanner.exe"

Write-Host "Agentic Host Scanner - Windows setup starting..." -ForegroundColor Cyan

New-Item -ItemType Directory -Force -Path $InstallDir, $ToolsDir | Out-Null

# 1. Download application binary (placeholder - replace with real release URL)
if (-not (Test-Path $AppExe)) {
    Write-Host "Downloading application..."
    # TODO: replace with actual GitHub release asset URL
    # $appUrl = "https://github.com/Scyl14/agentic-host-scanner/releases/latest/download/AgenticHostScanner.exe"
    # Invoke-WebRequest -Uri $appUrl -OutFile $AppExe
    Write-Host "[Placeholder] Copy your built AgenticHostScanner.exe to $InstallDir" -ForegroundColor Yellow
}

# 2. Ollama
Write-Host "Setting up Ollama..."
$ollamaExe = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Test-Path $ollamaExe)) {
    Write-Host "Downloading Ollama..."
    $ollamaInstaller = "$env:TEMP\OllamaSetup.exe"
    Invoke-WebRequest -Uri "https://ollama.com/download/OllamaSetup.exe" -OutFile $ollamaInstaller
    Start-Process -FilePath $ollamaInstaller -ArgumentList "/S" -Wait
    Start-Sleep -Seconds 5
}
# Ensure service is running and pull model
if (Test-Path $ollamaExe) {
    Start-Process -FilePath $ollamaExe -ArgumentList "serve" -WindowStyle Hidden -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    & $ollamaExe pull qwen2.5:1.5b
}

# 3. Tools (placeholders with real structure)
# ClamAV portable (example - update URL as needed)
$clamDir = "$ToolsDir\clamav"
New-Item -ItemType Directory -Force -Path $clamDir | Out-Null
if (-not (Test-Path "$clamDir\clamscan.exe")) {
    Write-Host "ClamAV: please place portable clamscan.exe in $clamDir" -ForegroundColor Yellow
    # Example future URL: Invoke-WebRequest ...
}

# YARA
$yaraDir = "$ToolsDir\yara"
New-Item -ItemType Directory -Force -Path $yaraDir | Out-Null
if (-not (Test-Path "$yaraDir\yara.exe")) {
    Write-Host "YARA: please place yara.exe in $yaraDir" -ForegroundColor Yellow
}

# OSQuery
$osqDir = "$ToolsDir\osquery"
New-Item -ItemType Directory -Force -Path $osqDir | Out-Null
if (-not (Test-Path "$osqDir\osqueryi.exe")) {
    Write-Host "OSQuery: please place osqueryi.exe in $osqDir" -ForegroundColor Yellow
}

# 4. Persistence - Scheduled Task at logon
Write-Host "Configuring startup..."
$taskName = "AgenticHostScanner"
$action = New-ScheduledTaskAction -Execute $AppExe
$trigger = New-ScheduledTaskTrigger -AtLogOn
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null

Write-Host "Setup completed." -ForegroundColor Green
Write-Host "You can now run $AppExe or it will start at next logon."
