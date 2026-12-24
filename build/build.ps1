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
    # Sürüm kendiliğinden artar: site bunu kurulum dosyasından okur, açık programlar kendininkiyle karşılaştırır
    $now = [DateTime]::UtcNow
    $main = [regex]::Match([IO.File]::ReadAllText("$root\app\common.py"), '(?m)^VERSION = "(\d+\.\d+)"').Groups[1].Value
    $version = '{0}.{1}.{2}' -f $main, ($now - [DateTime]'2026-01-01').Days, [int][Math]::Floor($now.TimeOfDay.TotalMinutes)
    $w = New-Object IO.StreamWriter($z.CreateEntry('app/build.txt').Open())
    $w.Write($version); $w.Dispose()
} finally { $z.Dispose() }
$cs = Join-Path $env:TEMP "evil-agent-$PID.cs"
[IO.File]::WriteAllText($cs, [IO.File]::ReadAllText("$PSScriptRoot\Setup.cs").Replace('1.0.0.0', $version))
try {
    $net = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
    & "$net\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/out:$root\EvilAgentSetup.exe" `
        "/win32icon:$root\app\web\icon.ico" "/win32manifest:$PSScriptRoot\Setup.manifest" `
        "/resource:$zip,app.zip" "/resource:$PSScriptRoot\logo.png,logo.png" `
        /r:System.Web.Extensions.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll $cs
    if ($LASTEXITCODE) { throw 'Derleme başarısız.' }
} finally { Remove-Item -LiteralPath $zip, $cs }
Get-Item -LiteralPath "$root\EvilAgentSetup.exe" | Select-Object Name, Length, @{ n = 'Version'; e = { $version } }
