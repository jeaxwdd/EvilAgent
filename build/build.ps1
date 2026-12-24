# app klasörü değişince EvilAgentSetup.exe'yi yeniden üretir. Windows'un kendi derleyicisini kullanır.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$zip = Join-Path $env:TEMP "evil-agent-$PID.zip"
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$z = [IO.Compression.ZipFile]::Open($zip, 'Create')
try {
    $files = @(Get-ChildItem -LiteralPath "$root\app" -Recurse -File | Where-Object { $_.FullName -notmatch '__pycache__' -and $_.Name -ne 'test_agent.py' })
    $files += Get-Item -LiteralPath "$root\Kur.bat", "$root\README.md"
    foreach ($f in $files) {
        $name = $f.FullName.Substring($root.Length + 1).Replace('\', '/')
        [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z, $f.FullName, $name)
    }
} finally { $z.Dispose() }
try {
    $net = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
    & "$net\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/out:$root\EvilAgentSetup.exe" `
        "/win32icon:$root\app\web\icon.ico" "/win32manifest:$PSScriptRoot\Setup.manifest" `
        "/resource:$zip,app.zip" "/resource:$PSScriptRoot\logo.png,logo.png" `
        /r:System.Web.Extensions.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll "$PSScriptRoot\Setup.cs"
    if ($LASTEXITCODE) { throw 'Derleme başarısız.' }
} finally { Remove-Item -LiteralPath $zip }
Get-Item -LiteralPath "$root\EvilAgentSetup.exe" | Select-Object Name, Length
