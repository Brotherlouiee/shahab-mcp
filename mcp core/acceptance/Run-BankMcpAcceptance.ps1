param(
  [ValidateSet('saman','tourism','fixture')][string]$Bank = 'saman',
  [ValidateSet('offline','reference','live')][string]$Mode = 'offline',
  [string]$Output = 'acceptance-runs',
  [string]$Profile,
  [string]$BankProjectRoot,
  [string]$HarnessPythonPath,
  [string[]]$ReferenceUrl,
  [ValidateSet('YES','NO')][string]$LiveAcknowledgement = 'NO'
)
$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$AcceptanceRoot = $PSScriptRoot
$ProfilePath = if ($Profile) { (Resolve-Path $Profile).Path } else { Join-Path $AcceptanceRoot "profiles\$Bank.json" }
if (-not (Test-Path $ProfilePath -PathType Leaf)) { throw "Profile not found: $ProfilePath" }
$ProfileData = Get-Content -Raw -Encoding UTF8 $ProfilePath | ConvertFrom-Json

if ($Mode -eq 'live' -and $LiveAcknowledgement -ne 'YES') { throw 'Live mode requires the explicit -LiveAcknowledgement YES switch.' }
if ($Mode -ne 'live' -and $LiveAcknowledgement -eq 'YES') { throw 'Live acknowledgement is valid only with -Mode live.' }

if (-not $HarnessPythonPath) {
  $HarnessPythonPath = Join-Path $AcceptanceRoot '.mcp-acceptance-venv\Scripts\python.exe'
  if (-not (Test-Path $HarnessPythonPath -PathType Leaf)) {
    $Python = Get-Command py -ErrorAction SilentlyContinue
    if ($Python) { & py -3.12 -m venv (Split-Path (Split-Path $HarnessPythonPath -Parent) -Parent) }
    else {
      $Python = Get-Command python -ErrorAction Stop
      & $Python.Source -m venv (Split-Path (Split-Path $HarnessPythonPath -Parent) -Parent)
    }
    if ($LASTEXITCODE -ne 0) { throw 'Could not create isolated harness Python environment.' }
    & $HarnessPythonPath -m pip install -r (Join-Path $AcceptanceRoot 'requirements.lock')
    if ($LASTEXITCODE -ne 0) { throw 'Could not install pinned harness dependencies.' }
  }
  $SdkVersion = & $HarnessPythonPath -c "import importlib.metadata as m; print(m.version('mcp'))"
  if ($LASTEXITCODE -ne 0 -or $SdkVersion.Trim() -ne '2.3.0') { throw 'Harness environment SDK does not match the pinned mcp==2.3.0 lock.' }
} else {
  if (-not (Test-Path $HarnessPythonPath -PathType Leaf)) { throw 'HarnessPythonPath is not a file.' }
}
$HarnessVersion = & $HarnessPythonPath -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0 -or $HarnessVersion.Trim() -ne '3.12') { throw 'Harness requires the locked Python 3.12 runtime.' }
& $HarnessPythonPath -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Harness Python environment failed pip check.' }
& $HarnessPythonPath (Join-Path $AcceptanceRoot 'verify_lock.py') (Join-Path $AcceptanceRoot 'requirements.lock')
if ($LASTEXITCODE -ne 0) { throw 'Harness dependency versions do not match requirements.lock.' }

$OutputPath = if ([IO.Path]::IsPathRooted($Output)) { $Output } else { Join-Path $RepoRoot $Output }
if ($Mode -eq 'reference') {
  if (-not $ReferenceUrl -or $ReferenceUrl.Count -gt 3) { throw 'Reference mode requires one to three explicit -ReferenceUrl values.' }
  $CollectorOutput = Join-Path $OutputPath ("reference\" + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '-' + [Guid]::NewGuid().ToString('N').Substring(0,8))
  $CollectorArgs = @((Join-Path $AcceptanceRoot 'collect_reference.py'), '--profile', $ProfilePath, '--output', $CollectorOutput)
  foreach ($Url in $ReferenceUrl) { $CollectorArgs += @('--url', $Url) }
  & $HarnessPythonPath @CollectorArgs
  exit $LASTEXITCODE
}

if ($Bank -ne 'fixture') {
  $BankRoot = if ($BankProjectRoot) { (Resolve-Path $BankProjectRoot).Path } else { Join-Path $RepoRoot $ProfileData.artifact.project_path }
  if (-not (Test-Path (Join-Path $BankRoot 'pyproject.toml') -PathType Leaf)) {
    $BlockedRoot = Join-Path $RepoRoot $Output
    New-Item -ItemType Directory -Force -Path $BlockedRoot | Out-Null
    $Blocked = [ordered]@{status='BLOCKED_ARTIFACT';bank_id=$Bank;required_ref=$ProfileData.artifact.source_ref;required_commit=$ProfileData.artifact.source_commit;reason='Bank project source is not present at the pinned project_path in this checkout.';observed_at_utc=[DateTime]::UtcNow.ToString('o')}
    $Blocked | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 (Join-Path $BlockedRoot "$Bank-blocked-artifact.json")
    Write-Error "BLOCKED_ARTIFACT: project source is not present; required ref $($ProfileData.artifact.source_ref) at $($ProfileData.artifact.source_commit)."
    exit 4
  }
  if ($Bank -eq 'tourism') {
    $CoreWheel = Join-Path $RepoRoot 'mcp core\dist\shahab_mcp_core-0.2.4-py3-none-any.whl'
    $ExpectedWheelHash = 'c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db'
    if (-not (Test-Path $CoreWheel -PathType Leaf) -or (Get-FileHash -Algorithm SHA256 $CoreWheel).Hash.ToLowerInvariant() -ne $ExpectedWheelHash) { throw 'Tourism baseline Core 0.2.4 wheel is missing or does not match the pinned SHA256.' }
  }
  $BankPython = if ($IsWindows -or $env:OS -eq 'Windows_NT') { Join-Path $BankRoot '.venv\Scripts\python.exe' } else { Join-Path $BankRoot '.venv\bin\python' }
  if (-not (Test-Path $BankPython -PathType Leaf)) {
    if ($Bank -eq 'tourism' -and (Test-Path (Join-Path $BankRoot 'scripts\setup.ps1'))) {
      & (Join-Path $BankRoot 'scripts\setup.ps1')
      if ($LASTEXITCODE -ne 0) { throw 'Tourism locked setup failed.' }
    } else {
      $Venv = Join-Path $BankRoot '.venv'
      if (Get-Command py -ErrorAction SilentlyContinue) { & py -3.12 -m venv $Venv } else { & python -m venv $Venv }
      if ($LASTEXITCODE -ne 0) { throw 'Bank venv creation failed.' }
      $BankPython = Join-Path $Venv 'Scripts\python.exe'
      & $BankPython -m pip install -r (Join-Path $RepoRoot $ProfileData.artifact.dependencies_lock)
      if ($LASTEXITCODE -ne 0) { throw 'Bank locked dependencies installation failed.' }
      & $BankPython -m pip install --no-deps --no-build-isolation -e $BankRoot
      if ($LASTEXITCODE -ne 0) { throw 'Bank project installation failed.' }
      & $BankPython -m pip check
      if ($LASTEXITCODE -ne 0) { throw 'Bank environment pip check failed.' }
    }
  }
  if (-not (Test-Path $BankPython -PathType Leaf)) {
    $BankPython = if ($env:OS -eq 'Windows_NT') { Join-Path $BankRoot '.venv\Scripts\python.exe' } else { Join-Path $BankRoot '.venv\bin\python' }
  }
  if (-not (Test-Path $BankPython -PathType Leaf)) { throw 'Bank Python environment is missing after setup.' }
  & $BankPython -m pip check
  if ($LASTEXITCODE -ne 0) { throw 'Bank locked environment failed pip check.' }
  $BankSdkVersion = & $BankPython -c "import importlib.metadata as m; print(m.version('mcp'))"
  if ($LASTEXITCODE -ne 0 -or $BankSdkVersion.Trim() -ne '2.3.0') { throw 'Bank environment MCP SDK does not match the pinned baseline (2.3.0).' }
}

$RunnerArgs = @((Join-Path $AcceptanceRoot 'runner.py'), '--profile', $ProfilePath, '--mode', $Mode, '--output', $OutputPath)
if ($BankProjectRoot) { $RunnerArgs += @('--bank-project-root', (Resolve-Path $BankProjectRoot).Path) }
$PreviousLiveAck = $env:SHAHAB_LIVE_ACK
try {
  if ($Mode -eq 'live') { $env:SHAHAB_LIVE_ACK = 'YES' }
  & $HarnessPythonPath @RunnerArgs
  $Code = $LASTEXITCODE
} finally {
  if ($null -eq $PreviousLiveAck) { Remove-Item Env:SHAHAB_LIVE_ACK -ErrorAction SilentlyContinue }
  else { $env:SHAHAB_LIVE_ACK = $PreviousLiveAck }
}
exit $Code
