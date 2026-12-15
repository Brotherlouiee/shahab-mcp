param([string]$Har, [switch]$Offline, [string]$OutDir)
$ErrorActionPreference = 'Stop'
$Root = Join-Path $PSScriptRoot 'mcp core'
$Index = Join-Path $PSScriptRoot 'files.json'
if ((Get-FileHash -LiteralPath $Index -Algorithm SHA256).Hash -ne 'INDEX_SHA256') { throw 'Kit index mismatch' }
foreach ($Entry in (Get-Content -Raw -LiteralPath $Index | ConvertFrom-Json)) {
    $Path = Join-Path $PSScriptRoot $Entry.path
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Entry.sha256) { throw "Kit mismatch $Path" }
}
if (!$Offline -and !$Har) {
    Add-Type -AssemblyName System.Windows.Forms
    $Dialog = New-Object System.Windows.Forms.OpenFileDialog
    $Dialog.Title = 'Choose a local Tourism Bank public branch search HAR'
    $Dialog.Filter = 'HTTP Archive (*.har)|*.har|JSON (*.json)|*.json'
    if ($Dialog.ShowDialog() -ne 'OK') { throw 'No local HAR selected' }
    $Har = $Dialog.FileName
    $Dialog.Dispose()
}
if (!$OutDir) { $OutDir = Join-Path $PSScriptRoot 'Results' }
$WindowsHost = $env:OS -eq 'Windows_NT'
$EnvDir = Join-Path $PSScriptRoot '.branch-venv'
$Exe = if ($WindowsHost) { Join-Path $EnvDir 'Scripts/python.exe' } else { Join-Path $EnvDir 'bin/python' }
function Invoke-CheckedPython {
    & $Exe -I -B @args
    if ($LASTEXITCODE -ne 0) { throw "Python stage failed with exit code $LASTEXITCODE. See the preceding status." }
}
if (!(Test-Path -LiteralPath $Exe)) {
    if ($WindowsHost) { & py -3.12 -I -m venv $EnvDir } else { & python3.12 -I -m venv $EnvDir }
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 venv required' }
}
$Marker = Join-Path $EnvDir 'installed.sha256'
$IndexHash = (Get-FileHash -LiteralPath $Index -Algorithm SHA256).Hash
if (!(Test-Path -LiteralPath $Marker) -or (Get-Content -Raw -LiteralPath $Marker).Trim() -ne $IndexHash) {
    Invoke-CheckedPython -m pip install -r "$Root/requirements-0.2.7.dev11.lock" -r "$Root/scripts/requirements-post-optional-v2.lock" -r "$Root/scripts/requirements-post-legacy.lock" -r "$Root/scripts/requirements-post-formats.lock" setuptools==84.2.1
    Invoke-CheckedPython -m pip install --force-reinstall --no-index --no-deps "$Root/dist/shahab_mcp_core-0.2.7.dev11-py3-none-any.whl"
    Invoke-CheckedPython -m pip check
    Set-Content -LiteralPath $Marker -Value $IndexHash -Encoding ascii
}
$Options = @("$Root/scripts/owner_branches.py", '--out', $OutDir)
if ($Offline) { $Options += '--offline' }
if ($Har) { $Options += @('--har', $Har) }
Invoke-CheckedPython @Options
