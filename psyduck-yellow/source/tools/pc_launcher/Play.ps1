# Psyduck Yellow PC edition launcher.
# First run: asks for your own, original, unmodified USA HeartGold .nds, checks it, applies the patch (psyduck-yellow-pc.xdelta) and writes
# "Pokemon Psyduck Yellow PC-edition.nds" next to this script. Every later run just starts the game in the bundled emulator.
# The patched game ONLY runs in the bundled melonDS (it needs its extra RAM). Never copy it to a real DS / 3DS.
param([switch]$BuildOnly)
$ErrorActionPreference = 'Stop'
$here   = Split-Path -Parent $MyInvocation.MyCommand.Path
$out    = Join-Path $here 'Pokemon Psyduck Yellow PC-edition.nds'
$patch  = Join-Path $here 'psyduck-yellow-pc.xdelta'
$xdelta = Join-Path $here 'tools\xdelta3.exe'
$emu    = Join-Path $here 'melonDS.exe'
$wantSource = '65F02A56842B75AA92D775D56D657A56FE3FA993550B04DC20704AB82D760105'
$wantOut    = 'CB027F9998A13539A6BC350C86A261D54AB92A937C4F87D847683FCF23AB6E78'

function Fail($msg) { Write-Host ''; Write-Host "ERROR: $msg" -ForegroundColor Red; exit 1 }

foreach ($f in @($patch, $xdelta, $emu)) { if (-not (Test-Path $f)) { Fail "Missing file: $f (re-extract the whole folder)" } }

$needBuild = $true
if (Test-Path $out) {
    if ((Get-Item $out).Length -eq 203607808) { $needBuild = $false }
    else { Write-Host 'The game file here looks incomplete; rebuilding it.'; Remove-Item $out -Force }
}

if ($needBuild) {
    Write-Host 'First run: the game has to be built from your own HeartGold file.'
    $src = $null
    foreach ($c in (Get-ChildItem -Path $here -Filter '*.nds' -ErrorAction SilentlyContinue)) {
        if ($c.FullName -ne $out -and $c.Length -eq 134217728) { $src = $c.FullName; break }
    }
    if (-not $src) {
        Add-Type -AssemblyName System.Windows.Forms
        $dlg = New-Object System.Windows.Forms.OpenFileDialog
        $dlg.Title = 'Choose your own original USA Pokemon HeartGold .nds file'
        $dlg.Filter = 'Nintendo DS ROM (*.nds)|*.nds|All files (*.*)|*.*'
        if ($dlg.ShowDialog() -ne 'OK') { Fail 'No file chosen.' }
        $src = $dlg.FileName
    }
    Write-Host "Checking $src ..."
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $src).Hash
    if ($hash -ne $wantSource) {
        Fail ("That file is not the original USA HeartGold dump (expected SHA-256 $wantSource, got $hash). It must be unmodified: not another patched game, not a trimmed or renamed other region.")
    }
    $drive = Get-PSDrive -Name ($here.Substring(0,1))
    if ($drive.Free -lt 600MB) { Fail 'Not enough free disk space here (about 600 MB needed).' }
    Write-Host 'Building the PC edition (about a minute)...'
    $tmp = "$out.part"
    if (Test-Path $tmp) { Remove-Item $tmp -Force }
    & $xdelta -d -f -s $src $patch $tmp
    if ($LASTEXITCODE -ne 0) { if (Test-Path $tmp) { Remove-Item $tmp -Force }; Fail 'Patching failed.' }
    $h2 = (Get-FileHash -Algorithm SHA256 -LiteralPath $tmp).Hash
    if ($h2 -ne $wantOut) { Remove-Item $tmp -Force; Fail 'The built game does not match the expected checksum.' }
    Move-Item -LiteralPath $tmp -Destination $out
    Write-Host 'Done. The game was built next to this launcher.' -ForegroundColor Green
}

if ($BuildOnly) { exit 0 }
$env:MELONDS_EXTRAM = '1'
Start-Process -FilePath $emu -ArgumentList ('"' + $out + '"') -WorkingDirectory $here
