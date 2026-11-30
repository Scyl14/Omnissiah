# Omnissiah - Windows Installer
# Run as Administrator

$ErrorActionPreference = "Stop"
$InstallDir = "$env:ProgramFiles\Omnissiah"
$ToolsDir = "$InstallDir\tools"
$SourceDir = "$InstallDir\src"
$Launcher = "$InstallDir\launcher.py"

Write-Host "Omnissiah - Windows setup starting..." -ForegroundColor Cyan

New-Item -ItemType Directory -Force -Path $InstallDir, $ToolsDir, $SourceDir | Out-Null

# Prefer system Python 3.12 if available
$pythonExe = $null
$candidates = @(
    "C:\Program Files\Python312\python.exe",
    "C:\Program Files\Python311\python.exe",
    "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
)
foreach ($c in $candidates) {
    if (Test-Path $c) {
        $pythonExe = $c
        break
    }
}

if (-not $pythonExe) {
    $PythonDir = "$InstallDir\python"
    New-Item -ItemType Directory -Force -Path $PythonDir | Out-Null
    $pythonExe = "$PythonDir\python.exe"
    if (-not (Test-Path $pythonExe)) {
        Write-Host "Downloading embeddable Python..."
        $pyZip = "$env:TEMP\python-embed.zip"
        Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.12.4/python-3.12.4-embed-amd64.zip" -OutFile $pyZip
        Expand-Archive -Path $pyZip -DestinationPath $PythonDir -Force
        Remove-Item $pyZip
        $pth = Get-ChildItem "$PythonDir\python*._pth" | Select-Object -First 1
        if ($pth) {
            (Get-Content $pth.FullName) -replace '#import site', 'import site' | Set-Content $pth.FullName
        }
        Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile "$PythonDir\get-pip.py"
        & $pythonExe "$PythonDir\get-pip.py"
    }
}

Write-Host "Using Python: $pythonExe"

# Clone / update source
Write-Host "Getting application source..."
if (-not (Test-Path "$SourceDir\.git")) {
    git clone --depth 1 https://github.com/Scyl14/Omnissiah.git $SourceDir
} else {
    Push-Location $SourceDir
    git pull
    Pop-Location
}

# Install Python dependencies
Write-Host "Installing Python packages..."
& $pythonExe -m pip install --upgrade pip
& $pythonExe -m pip install pystray pillow plyer requests watchdog

# Create launcher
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

# --- Detection tools ---

function Download-File {
    param($Url, $OutFile)
    try {
        Invoke-WebRequest -Uri $Url -OutFile $OutFile -UseBasicParsing -TimeoutSec 120
        return $true
    } catch {
        Write-Host "Failed to download $Url : $_" -ForegroundColor Yellow
        return $false
    }
}

# ClamAV
$clamDir = "$ToolsDir\clamav"
New-Item -ItemType Directory -Force -Path $clamDir | Out-Null
if (-not (Test-Path "$clamDir\clamscan.exe")) {
    Write-Host "Downloading ClamAV..."
    $clamZip = "$env:TEMP\clamav.zip"
    $urls = @(
        "https://www.clamav.net/downloads/production/clamav-1.5.5.win.x64.zip",
        "https://github.com/Cisco-Talos/clamav/releases/download/clamav-1.5.5/clamav-1.5.5.win.x64.zip"
    )
    $ok = $false
    foreach ($u in $urls) {
        if (Download-File -Url $u -OutFile $clamZip) {
            $ok = $true
            break
        }
    }
    if ($ok) {
        Expand-Archive -Path $clamZip -DestinationPath $clamDir -Force
        Remove-Item $clamZip -ErrorAction SilentlyContinue
        if (Test-Path "$clamDir\freshclam.exe") {
            & "$clamDir\freshclam.exe" --quiet 2>$null
        }
    } else {
        Write-Host "ClamAV download failed. Place clamscan.exe manually in $clamDir" -ForegroundColor Yellow
    }
}

# YARA
$yaraDir = "$ToolsDir\yara"
New-Item -ItemType Directory -Force -Path $yaraDir | Out-Null
if (-not (Test-Path "$yaraDir\yara.exe")) {
    Write-Host "Downloading YARA..."
    $yaraZip = "$env:TEMP\yara.zip"
    if (Download-File -Url "https://github.com/VirusTotal/yara/releases/download/v4.5.2/yara-4.5.2-win64.zip" -OutFile $yaraZip) {
        Expand-Archive -Path $yaraZip -DestinationPath $yaraDir -Force
        Remove-Item $yaraZip -ErrorAction SilentlyContinue
    } else {
        Write-Host "YARA download failed - place yara.exe manually in $yaraDir" -ForegroundColor Yellow
    }
}

# Basic YARA rules
$rulesDir = "$yaraDir\rules"
New-Item -ItemType Directory -Force -Path $rulesDir | Out-Null
$hacktoolRule = @'
rule Hacktool_Mimikatz_SafetyKatz_Rubeus {
    meta:
        description = "Common credential dumping and Kerberos attack tools"
        author = "Omnissiah"
    strings:
        $s1 = "mimikatz" nocase
        $s2 = "sekurlsa" nocase
        $s3 = "SafetyKatz" nocase
        $s4 = "Rubeus" nocase
        $s5 = "kerberoast" nocase
        $s6 = "lsadump" nocase
    condition:
        any of them
}
'@
Set-Content -Path "$rulesDir\hacktools.yar" -Value $hacktoolRule -Encoding UTF8

# OSQuery
$osqDir = "$ToolsDir\osquery"
New-Item -ItemType Directory -Force -Path $osqDir | Out-Null
if (-not (Test-Path "$osqDir\osqueryi.exe")) {
    Write-Host "Downloading OSQuery..."
    $osqZip = "$env:TEMP\osquery.zip"
    if (Download-File -Url "https://github.com/osquery/osquery/releases/download/5.24.1/osquery-5.24.1.windows_x86_64.zip" -OutFile $osqZip) {
        Expand-Archive -Path $osqZip -DestinationPath $osqDir -Force
        Remove-Item $osqZip -ErrorAction SilentlyContinue
    } else {
        Write-Host "OSQuery download failed - place osqueryi.exe manually in $osqDir" -ForegroundColor Yellow
    }
}

# Ollama
Write-Host "Setting up Ollama..."
$ollamaExe = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Test-Path $ollamaExe)) {
    Write-Host "Downloading Ollama..."
    $ollamaInstaller = "$env:TEMP\OllamaSetup.exe"
    Invoke-WebRequest -Uri "https://ollama.com/download/OllamaSetup.exe" -OutFile $ollamaInstaller -UseBasicParsing
    Start-Process -FilePath $ollamaInstaller -ArgumentList "/S" -Wait
    Start-Sleep -Seconds 5
}
if (Test-Path $ollamaExe) {
    Start-Process -FilePath $ollamaExe -ArgumentList "serve" -WindowStyle Hidden -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    & $ollamaExe pull qwen2.5:1.5b
}

# Ensure pet assets folder
New-Item -ItemType Directory -Force -Path "$SourceDir\assets\pet" | Out-Null

# Persistence
Write-Host "Configuring startup..."
$taskName = "Omnissiah"
$action = New-ScheduledTaskAction -Execute $pythonExe -Argument "`"$Launcher`"" -WorkingDirectory $SourceDir
$trigger = New-ScheduledTaskTrigger -AtLogOn
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null

# User data dir
$userDir = "$env:USERPROFILE\.omnissiah"
New-Item -ItemType Directory -Force -Path $userDir | Out-Null

Write-Host "Setup completed." -ForegroundColor Green
Write-Host "ClamAV, YARA and OSQuery have been installed in $ToolsDir"
Write-Host "Start now with: Start-ScheduledTask -TaskName Omnissiah"
