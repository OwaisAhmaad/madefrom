# MadeFrom - Windows PC audit (read-only: installs nothing, changes nothing)
# Run in PowerShell from the project folder:
#   powershell -ExecutionPolicy Bypass -File scripts\pc_audit.ps1
# Output: docs\PC_AUDIT_REPORT.md

$ErrorActionPreference = "SilentlyContinue"
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root "docs\PC_AUDIT_REPORT.md"

function Ver($cmd, $arg = "--version") {
    $c = Get-Command $cmd -ErrorAction SilentlyContinue
    if (-not $c) { return "NOT INSTALLED" }
    try { return ((& $cmd $arg 2>&1) | Select-Object -First 1).ToString().Trim() } catch { return "installed (version unknown)" }
}

$os   = Get-CimInstance Win32_OperatingSystem
$cpu  = Get-CimInstance Win32_Processor | Select-Object -First 1
$ramGB = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
$freeRamGB = [math]::Round($os.FreePhysicalMemory / 1MB, 1)
$gpus = Get-CimInstance Win32_VideoController
$disk = Get-PSDrive -Name ($root.Substring(0,1))
$freeGB = [math]::Round($disk.Free / 1GB, 1)

# NVIDIA VRAM (accurate) if nvidia-smi exists
$nvidia = $null
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    $nvidia = (nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader 2>&1)
}

$py   = Ver python
$git  = Ver git
$node = Ver node
$npm  = Ver npm
$ff   = Ver ffmpeg "-version"
$ffp  = Ver ffprobe "-version"
$net  = if (Test-Connection -ComputerName www.youtube.com -Count 1 -Quiet) { "OK" } else { "NO CONNECTION" }

$lines = @()
$lines += "# MadeFrom PC Audit Report"
$lines += ""
$lines += "Generated: $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
$lines += ""
$lines += "## Hardware"
$lines += ""
$lines += "| Item | Value |"
$lines += "| --- | --- |"
$lines += "| Windows | $($os.Caption) $($os.Version) (build $($os.BuildNumber)) |"
$lines += "| CPU | $($cpu.Name.Trim()) - $($cpu.NumberOfCores) cores / $($cpu.NumberOfLogicalProcessors) threads |"
$lines += "| RAM | $ramGB GB total, $freeRamGB GB free now |"
foreach ($g in $gpus) {
    $vram = if ($g.AdapterRAM) { [math]::Round($g.AdapterRAM / 1GB, 1) } else { "?" }
    $lines += "| GPU | $($g.Name) (driver $($g.DriverVersion), reported VRAM ~$vram GB - Windows caps this at 4 GB) |"
}
if ($nvidia) { $lines += "| NVIDIA (nvidia-smi) | $nvidia |" }
$lines += "| Free disk on $($disk.Name): | $freeGB GB |"
$lines += "| Internet | $net |"
$lines += ""
$lines += "## Software"
$lines += ""
$lines += "| Tool | Status |"
$lines += "| --- | --- |"
$lines += "| Python | $py |"
$lines += "| Git | $git |"
$lines += "| Node.js | $node (not required) |"
$lines += "| npm | $npm (not required) |"
$lines += "| FFmpeg | $ff |"
$lines += "| FFprobe | $ffp |"
$lines += ""
$lines += "## What this PC can run"
$lines += ""
$hasNvidia = [bool]$nvidia
$lines += "- Video assembly (FFmpeg), branding, subtitles, thumbnails, dashboard: runs on any PC with 8 GB RAM."
$lines += "- Piper TTS voice: runs on CPU, ~100 MB per voice. OK on this PC."
if ($ramGB -ge 8) { $lines += "- faster-whisper base.en (subtitle alignment): OK on CPU." } else { $lines += "- faster-whisper: use tiny.en only (low RAM)." }
if ($hasNvidia) {
    $lines += "- NVIDIA GPU found: local image generation (e.g. Stable Diffusion via ComfyUI) may be possible. Check VRAM above: 6 GB+ for SD 1.5, 8-12 GB+ for SDXL. Ask before downloading (2-7 GB per model)."
} else {
    $lines += "- No NVIDIA GPU: local AI image/video generation is NOT practical. Use Google Flow free daily credits (manual), your own phone footage, or licensed free stock."
}
$lines += ""
$lines += "## Storage estimate"
$lines += ""
$lines += "- Project + tools: ~2 GB (Python, FFmpeg, Piper voice, packages)"
$lines += "- Per Short: ~150-400 MB working files, ~30 MB final MP4"
$lines += "- 30 Shorts: plan for ~10 GB; clean production/ after upload"
if ($freeGB -lt 20) { $lines += "- WARNING: less than 20 GB free. Free up space before starting." }
$lines += ""
$lines += "## Next step"
$lines += ""
$missing = @()
if ($py -eq "NOT INSTALLED") { $missing += "Python" }
if ($git -eq "NOT INSTALLED") { $missing += "Git" }
if ($ff -eq "NOT INSTALLED") { $missing += "FFmpeg" }
if ($missing.Count -gt 0) {
    $lines += "Missing: $($missing -join ', '). Run: powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1"
} else {
    $lines += "All required tools found. Run: powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 (it will only create the Python environment)."
}

$lines | Out-File -FilePath $out -Encoding utf8
Write-Host "Report written to $out" -ForegroundColor Green
Get-Content $out
