# Reel Studio — one-command Windows launcher
#   powershell -ExecutionPolicy Bypass -File pipeline\serve.ps1
#   $env:PORT=8080; powershell -File pipeline\serve.ps1
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Definition
$port = if ($env:PORT) { $env:PORT } else { "7860" }

function Find-Ffmpeg {
    $c = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    $globs = @(
        "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Gyan.FFmpeg*\**\ffmpeg.exe",
        "$env:LOCALAPPDATA\Microsoft\WinGet\Links\ffmpeg.exe",
        "$env:ProgramFiles\ffmpeg\bin\ffmpeg.exe",
        "C:\ffmpeg\bin\ffmpeg.exe"
    )
    foreach ($g in $globs) {
        $hit = Get-ChildItem -Path $g -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($hit) { return $hit.FullName }
    }
    return $null
}

function Find-Python {
    foreach ($cand in @("py", "python", "python3")) {
        $c = Get-Command $cand -ErrorAction SilentlyContinue
        if ($c) { return $cand }
    }
    return $null
}

$ff = Find-Ffmpeg
if (-not $ff) {
    Write-Host ""
    Write-Host "  ffmpeg nahi mila. Ek baar ye chalao (phir terminal band karke dobara kholo):" -ForegroundColor Yellow
    Write-Host "    winget install --id Gyan.FFmpeg -e" -ForegroundColor Cyan
    Write-Host ""
    exit 1
}
$env:PATH = "$env:PATH;" + (Split-Path -Parent $ff)

$py = Find-Python
if (-not $py) {
    Write-Host ""
    Write-Host "  Python nahi mila. Install karo:" -ForegroundColor Yellow
    Write-Host "    winget install --id Python.Python.3.12 -e" -ForegroundColor Cyan
    Write-Host "  (install ke baad terminal dobara kholo)" -ForegroundColor Yellow
    Write-Host ""
    exit 1
}

& $py -c "import fastapi, uvicorn, PIL, numpy" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "  deps install kar raha hoon (ek hi baar)…" -ForegroundColor DarkGray
    & $py -m pip install --quiet --upgrade pip
    & $py -m pip install --quiet -r "$here\requirements.txt"
    if ($LASTEXITCODE -ne 0) { Write-Host "  pip install fail hua — output dekho." -ForegroundColor Red; exit 1 }
}

$media = Join-Path $here "media"
if (-not (Test-Path $media)) { New-Item -ItemType Directory -Path $media | Out-Null }
$clips = @(Get-ChildItem -Path $media -Include *.mp4, *.mov, *.mkv -File -ErrorAction SilentlyContinue)
if ($clips.Count -eq 0) {
    Write-Host "  note: pipeline\media\ khaali hai — raw clip wahan copy karo, warna preview blank rahega." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "  Reel Studio chal raha hai:" -ForegroundColor Green
Write-Host "    -> http://localhost:$port"
$lan = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } |
        Select-Object -First 1).IPAddress
if ($lan) { Write-Host "    -> http://${lan}:$port   (same wifi se phone/laptop)" }
Write-Host ""
Write-Host "  Browser: F = focus mode | fullscreen button | T = timeline | Z = zoom | space = play | Ctrl+Z = undo"
Write-Host "  Band karne ke liye: Ctrl+C"
Write-Host ""

if ($env:OPEN -eq "1") { Start-Process "http://localhost:$port" }

& $py "$here\server.py" --port $port
