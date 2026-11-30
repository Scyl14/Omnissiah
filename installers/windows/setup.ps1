# Omnissiah - Windows Installer
# Run as Administrator
# Uses embeddable Python if system Python is missing.

$ErrorActionPreference = "Stop"
$InstallDir = "$env:ProgramFiles\Omnissiah"
$ToolsDir = "$InstallDir\tools"
$PythonDir = "$InstallDir\python"
$SourceDir = "$InstallDir\src"
$Launcher = "$InstallDir\launcher.py"

Write-Host "Omnissiah - Windows setup starting..." -ForegroundColor Cyan

New-Item -ItemType Directory -Force -Path $InstallDir, $ToolsDir, $PythonDir, $SourceDir | Out-Null

# 1. Embeddable Python
$pythonExe = "$PythonDir\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Downloading embeddable Python..."
    $pyZip = "$env:TEMP\python-embed.zip"
    Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.12.4/python-3.12.4-embed-amd64.zip" -OutFile $pyZip
    Expand-Archive -Path $pyZip -DestinationPath $PythonDir -Force
    Remove-Item $pyZip

    # Enable pip
    $pth = Get-ChildItem "$PythonDir\python*._pth" | Select-Object -First 1
    if ($pth) {
        (Get-Content $pth.FullName) -replace '#import site', 'import site' | Set-Content $pth.FullName
    }
    Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile "$PythonDir\get-pip.py"
    & $pythonExe "$PythonDir\get-pip.py"
}

# 2. Clone / update source
Write-Host "Getting application source..."
if (-not (Test-Path "$SourceDir\.git")) {
    git clone --depth 1 https://github.com/Scyl14/Omnissiah.git $SourceDir
} else {
    Push-Location $SourceDir
    git pull
    Pop-Location
}

# 3. Install Python dependencies
Write-Host "Installing Python packages..."
& $pythonExe -m pip install --upgrade pip
& $pythonExe -m pip install pystray pillow plyer requests watchdog

# 4. Create launcher
$launcherContent = @"
import sys
import os
src = r'$SourceDir'
sys.path.insert(0, src)
os.chdir(src)
from app.tray import main
main()
"@
Set-Content -Path $Launcher -Value $launcherContent -Encoding UTF8

# 5. Ollama
Write-Host "Setting up Ollama..."
$ollamaExe = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Test-Path $ollamaExe)) {
    Write-Host "Downloading Ollama..."
    $ollamaInstaller = "$env:TEMP\OllamaSetup.exe"
    Invoke-WebRequest -Uri "https://ollama.com/download/OllamaSetup.exe" -OutFile $ollamaInstaller
    Start-Process -FilePath $ollamaInstaller -ArgumentList "/S" -Wait
    Start-Sleep -Seconds 5
}
if (Test-Path $ollamaExe) {
    Start-Process -FilePath $ollamaExe -ArgumentList "serve" -WindowStyle Hidden -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    & $ollamaExe pull qwen2.5:1.5b
}

# 6. Tools folders (placeholders)
foreach ($tool in @("clamav", "yara", "osquery")) {
    New-Item -ItemType Directory -Force -Path "$ToolsDir\$tool" | Out-Null
}

# 7. Persistence - Scheduled Task
Write-Host "Configuring startup..."
$taskName = "Omnissiah"
$action = New-ScheduledTaskAction -Execute $pythonExe -Argument "`"$Launcher`"" -WorkingDirectory $SourceDir
$trigger = New-ScheduledTaskTrigger -AtLogOn
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null

# 8. Create user data dir
$userDir = "$env:USERPROFILE\.omnissiah"
New-Item -ItemType Directory -Force -Path $userDir | Out-Null

Write-Host "Setup completed." -ForegroundColor Green
Write-Host "Omnissiah will start at next logon."
Write-Host "You can also start it now with:"
Write-Host "  Start-ScheduledTask -TaskName Omnissiah"
