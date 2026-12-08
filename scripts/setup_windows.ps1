# MadeFrom - Windows setup. Installs ONLY missing free tools, asking before each one.
#   powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1
# Uses winget (built into Windows 10/11). No paid software, no trials.

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Ask($q) { $a = Read-Host "$q [y/N]"; return $a -match '^(y|yes)$' }
function Have($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }

if (-not (Have winget)) {
    Write-Host "winget not found. Install 'App Installer' from the Microsoft Store, then run this again." -ForegroundColor Red
    exit 1
}

$tools = @(
    @{ cmd = "python"; id = "Python.Python.3.12"; name = "Python 3.12" },
    @{ cmd = "git";    id = "Git.Git";            name = "Git" },
    @{ cmd = "ffmpeg"; id = "Gyan.FFmpeg";        name = "FFmpeg (includes ffprobe)" }
)
foreach ($t in $tools) {
    if (Have $t.cmd) { Write-Host "OK  $($t.name) already installed" -ForegroundColor Green; continue }
    if (Ask "Install $($t.name) with winget?") {
        winget install --id $t.id -e --accept-source-agreements --accept-package-agreements
    } else { Write-Host "Skipped $($t.name). Some features will not work." -ForegroundColor Yellow }
}
Write-Host "If anything was just installed, close and reopen PowerShell, then run this script again." -ForegroundColor Cyan

if (Have python) {
    if (-not (Test-Path ".venv")) {
        if (Ask "Create Python virtual environment in .venv and install requirements (~600 MB)?") {
            python -m venv .venv
            .\.venv\Scripts\python -m pip install --upgrade pip
            .\.venv\Scripts\pip install -r requirements.txt
        }
    } else { Write-Host "OK  .venv exists" -ForegroundColor Green }
}

if ((Test-Path ".venv") -and -not (Test-Path "models\kokoro\kokoro-v1.0.onnx")) {
    if (Ask "Download the Kokoro narrator voice from GitHub (~355 MB, Apache-2.0)?") {
        .\.venv\Scripts\python -m automation.cli voice-download --voice kokoro
    }
}

if (Test-Path ".venv") {
    .\.venv\Scripts\python -m automation.cli sfx
    .\.venv\Scripts\python -m automation.cli brand
    Write-Host ""
    Write-Host "Setup done. Start the dashboard with:" -ForegroundColor Green
    Write-Host "  .\.venv\Scripts\streamlit run dashboard\app.py"
}
