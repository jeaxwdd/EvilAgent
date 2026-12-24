# Python'u bu klasorun icine kurar, sonra kurulum penceresini acar. Sisteme bir sey yazmaz.
param([switch]$Auto)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$root = Split-Path -Parent $PSScriptRoot
$rt = Join-Path $root 'runtime'
$uv = Join-Path $rt 'uv.exe'
$py = Join-Path $rt 'env\Scripts\python.exe'
$uvUrl = 'https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip'
$uvSha = '4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f'

function Invoke-Uv {
    for ($i = 1; $i -le 4; $i++) {
        $env:UV_SYSTEM_CERTS = "$(($i + 1) % 2)"   # HTTPS tarayan antiviruslerde gomulu sertifikalar yetmez
        $global:LASTEXITCODE = 1
        $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
        & $uv @args 2>&1 | ForEach-Object { "$_" } | Add-Content -LiteralPath (Join-Path $rt 'bootstrap.log') -Encoding UTF8
        $code = $LASTEXITCODE; $ErrorActionPreference = $old
        if ($code -eq 0) { return }
        Start-Sleep -Seconds (3 * $i)
    }
    throw "Python could not be installed. Details: runtime\bootstrap.log"
}

Write-Host ''
Write-Host '  Evil Agent' -ForegroundColor Yellow
Write-Host '  Developed by JeaxTech, made by jeaxwd'
Write-Host ''

try {
    if (-not [Environment]::Is64BitOperatingSystem) { throw '64-bit Windows is required.' }
    New-Item -ItemType Directory -Force -Path $rt | Out-Null
    if (-not (Test-Path -LiteralPath $uv)) {
        Write-Host '  Downloading setup tools...'
        $zip = Join-Path $rt 'uv.zip'
        for ($i = 1; ; $i++) {
            try {
                Invoke-WebRequest -UseBasicParsing -Uri $uvUrl -OutFile $zip -TimeoutSec 120
                if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $uvSha) { throw 'The downloaded file is damaged.' }
                break
            } catch {
                if ($i -ge 6) { throw "Download failed. Check your internet connection. ($($_.Exception.Message))" }
                Start-Sleep -Seconds (2 * $i)
            }
        }
        $tmp = Join-Path $rt 'uv-tmp'
        Expand-Archive -LiteralPath $zip -DestinationPath $tmp -Force
        Get-ChildItem -LiteralPath $tmp -Recurse -Filter 'uv.exe' | Select-Object -First 1 | Move-Item -Destination $uv -Force
        Remove-Item -LiteralPath $tmp, $zip -Recurse -Force
    }

    $env:UV_CACHE_DIR = Join-Path $rt 'uv-cache'
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $rt 'python'
    $env:UV_LINK_MODE = 'copy'
    $env:UV_NO_CONFIG = '1'
    $env:PYTHONHOME = $null; $env:PYTHONPATH = $null; $env:VIRTUAL_ENV = $null

    $ok = $false
    if (Test-Path -LiteralPath $py) {   # klasor tasindiysa eski ortam calismaz
        $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
        & $py -c "import pypdf, tkinter" 2>$null
        $ok = $LASTEXITCODE -eq 0
        $ErrorActionPreference = $old
    }
    if (-not $ok) {
        Write-Host '  Preparing Python...'
        Invoke-Uv python install 3.12 --no-bin --no-registry
        Invoke-Uv venv --clear --managed-python --python 3.12 (Join-Path $rt 'env')
        Invoke-Uv pip install --python $py 'pypdf==7.4.2'
    }

    $setup = Join-Path $root 'app\setup.py'
    if ($Auto) {
        $env:PYTHONUTF8 = '1'
        & $py $setup --auto
        exit $LASTEXITCODE
    }
    Write-Host '  Opening the setup window...'
    Start-Process -FilePath (Join-Path $rt 'env\Scripts\pythonw.exe') -ArgumentList "-E `"$setup`"" -WorkingDirectory $root
    Start-Sleep -Seconds 2
} catch {
    Write-Host ''
    Write-Host "  Setup stopped: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host '  Fix the problem and run setup again.'
    exit 1
}
