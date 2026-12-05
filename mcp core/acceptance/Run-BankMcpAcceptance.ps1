param(
  [ValidateSet('saman','tourism','tourism-0.2.8','fixture')][string]$Bank = 'saman',
  [ValidateSet('smoke','full')][string]$Suite = 'smoke',
  [switch]$Resume,
  [ValidateSet('preflight','offline','reference','live','contract','contract-validate')][string]$Mode = 'offline',
  [string]$Output = 'acceptance-runs',
  [string]$Profile,
  [string]$BankProjectRoot,
  [string]$HarnessPythonPath,
  [string]$FullApprovalFile,
  [ValidateSet('saman','tourism','tourism_0_2_8')][string]$Baseline,
  [string]$OwnerContractPath,
  [string]$PlanPath,
  [string[]]$ReferenceUrl,
  [ValidateSet('YES','NO')][string]$ReferenceAcknowledgement = 'NO',
  [ValidateSet('YES','NO')][string]$LiveAcknowledgement = 'NO',
  [ValidateSet('YES','NO')][string]$OwnerEgressBlocked = 'NO',
  [ValidateSet('YES','NO')][string]$OwnerEgressControlled = 'NO'
)
$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$AcceptanceRoot = $PSScriptRoot
. (Join-Path $AcceptanceRoot 'Validate-InstalledIdentity.ps1')
$ProfilePath = if ($Profile) { (Resolve-Path $Profile).Path } else { Join-Path $AcceptanceRoot "profiles\$Bank.json" }
if (-not (Test-Path $ProfilePath -PathType Leaf)) { throw "Profile not found: $ProfilePath" }
$ProfileData = Get-Content -Raw -Encoding UTF8 $ProfilePath | ConvertFrom-Json

if ($Suite -eq 'full' -and $Mode -notin @('offline','live')) {
  throw 'Full suite supports only -Mode offline or the gated owner -Mode live.'
}
if ($Suite -eq 'full' -and $Mode -eq 'live' -and (-not $Baseline -or -not $FullApprovalFile -or $OwnerEgressControlled -ne 'YES' -or $LiveAcknowledgement -ne 'YES')) { throw 'Full live requires baseline, approval file, explicit live acknowledgement, and externally enforced official-domain GET allowlisting.' }
if ($Resume -and $Suite -ne 'full') { throw '-Resume is supported only with -Suite full.' }

if ($Mode -eq 'preflight') {
  $Preflight = Join-Path $AcceptanceRoot 'Test-BankMcpPreflight.ps1'
  $PreflightArgs = @{ Bank = $Bank; OutputPath = $Output }
  if ($Profile) { $PreflightArgs['ProfilePathInput'] = $ProfilePath }
  if ($BankProjectRoot) { $PreflightArgs['BankProjectRoot'] = $BankProjectRoot }
  if ($HarnessPythonPath) { $PreflightArgs['HarnessPythonPath'] = $HarnessPythonPath }
  & $Preflight @PreflightArgs
  exit $LASTEXITCODE
}

if ($Mode -eq 'contract' -and $Bank -ne 'fixture' -and $OwnerEgressBlocked -ne 'YES') {
  throw 'Owner contract discovery requires externally enforced host egress controls; set -OwnerEgressBlocked YES only after confirming them.'
}

if ($Mode -eq 'live' -and $LiveAcknowledgement -ne 'YES') { throw 'Live mode requires the explicit -LiveAcknowledgement YES switch.' }
if ($Mode -ne 'live' -and $LiveAcknowledgement -eq 'YES') { throw 'Live acknowledgement is valid only with -Mode live.' }
if ($Mode -eq 'reference' -and $ReferenceAcknowledgement -ne 'YES') { throw 'Reference mode requires explicit owner approval of the exact source URLs and GET budget via -ReferenceAcknowledgement YES.' }
if ($Mode -ne 'reference' -and $ReferenceAcknowledgement -eq 'YES') { throw 'Reference acknowledgement is valid only with -Mode reference.' }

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
if ($Mode -eq 'contract-validate') {
  if (-not $OwnerContractPath) { throw 'Contract validation requires -OwnerContractPath.' }
  & $HarnessPythonPath (Join-Path $AcceptanceRoot 'contract_capture.py') validate --profile $ProfilePath --contract (Resolve-Path $OwnerContractPath).Path
  exit $LASTEXITCODE
}
if ($Mode -eq 'contract' -and $Bank -eq 'fixture') {
  & $HarnessPythonPath (Join-Path $AcceptanceRoot 'contract_capture.py') discover --profile $ProfilePath --output $OutputPath --fixture-only
  exit $LASTEXITCODE
}
if ($Suite -eq 'full' -and $Mode -eq 'offline') {
  $FullSuite = Join-Path $AcceptanceRoot 'full_suite.py'
  $FullPlan = Join-Path $OutputPath 'full-plan.json'
  $FullRun = Join-Path $OutputPath 'full-offline-fixture'
  if ($Resume) {
    if (-not (Test-Path -LiteralPath $FullPlan -PathType Leaf)) { throw 'Full resume requires the original full-plan.json.' }
  } else {
    $PlanArgs = @($FullSuite,'plan','--output',$FullPlan)
    if ($OwnerContractPath) { $PlanArgs += @('--owner-contract',(Resolve-Path $OwnerContractPath).Path) }
    & $HarnessPythonPath @PlanArgs
    if ($LASTEXITCODE -ne 0) { throw 'Full fixture planner failed.' }
  }
  $FullRunArgs = @($FullSuite,'run','--plan',$FullPlan,'--output',$FullRun,'--mode','offline','--fixture-only')
  if ($OwnerContractPath) { $FullRunArgs += @('--owner-contract',(Resolve-Path $OwnerContractPath).Path) }
  if ($Resume) { $FullRunArgs += '--resume' }
  & $HarnessPythonPath @FullRunArgs
  if ($LASTEXITCODE -ne 0) { throw 'Full offline fixture execution failed.' }
  exit 0
}
if ($Mode -eq 'reference') {
  if (-not $ReferenceUrl -or $ReferenceUrl.Count -gt 3) { throw 'Reference mode requires one to three explicit -ReferenceUrl values.' }
  $CollectorOutput = Join-Path $OutputPath ("reference\" + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '-' + [Guid]::NewGuid().ToString('N').Substring(0,8))
  $CollectorArgs = @((Join-Path $AcceptanceRoot 'collect_reference.py'), '--profile', $ProfilePath, '--output', $CollectorOutput, '--owner-approved')
  foreach ($Url in $ReferenceUrl) { $CollectorArgs += @('--url', $Url) }
  & $HarnessPythonPath @CollectorArgs
  exit $LASTEXITCODE
}

if ($Bank -ne 'fixture') {
  if ($ProfileData.artifact.kind -eq 'installed_wheel' -and -not $BankProjectRoot) {
    throw 'This installed-wheel profile requires the explicit owner path via -BankProjectRoot; the environment will not be guessed or bootstrapped.'
  }
  $BankRoot = if ($BankProjectRoot) { (Resolve-Path $BankProjectRoot).Path } else { Join-Path $RepoRoot $ProfileData.artifact.project_path }
  if ($ProfileData.artifact.kind -ne 'installed_wheel' -and -not (Test-Path (Join-Path $BankRoot 'pyproject.toml') -PathType Leaf)) {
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
  if ($ProfileData.artifact.kind -eq 'installed_wheel') {
    $WheelPath = Join-Path $BankRoot $ProfileData.artifact.historical_wheel_path
    if (-not (Test-Path $WheelPath -PathType Leaf)) { throw 'Tourism 0.2.8 historical wheel is missing from the owner project root.' }
    $WheelHash = (Get-FileHash -Algorithm SHA256 $WheelPath).Hash.ToLowerInvariant()
    if ($WheelHash -ne $ProfileData.artifact.historical_wheel_sha256) { throw 'Tourism 0.2.8 wheel SHA256 does not match the reviewed baseline.' }
    $BankPython = Join-Path $BankRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path $BankPython -PathType Leaf)) { throw 'Tourism 0.2.8 owner-provided Windows venv is missing; this profile never creates or modifies it.' }
  } elseif (-not (Test-Path $BankPython -PathType Leaf)) {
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
  if ($ProfileData.artifact.kind -eq 'installed_wheel') {
    $IdentityCode = "import importlib.metadata as m,json,sys; names=sys.argv[1:3]; data=[];`nfor n in names:`n d=m.distribution(n); u=json.loads(d.read_text('direct_url.json') or '{}'); a=u.get('archive_info',{}); h=a.get('hashes',{}).get('sha256') or str(a.get('hash','')); h=h[7:] if h.startswith('sha256=') else h; data.append({'name':n,'version':d.version,'sha256':h})`nprint(json.dumps(data,ensure_ascii=False))"
    $IdentityJson = & $BankPython -c $IdentityCode $ProfileData.artifact.distribution_name 'shahab-mcp-core'
    if ($LASTEXITCODE -ne 0) { throw 'Could not read exact installed-wheel provenance from the Tourism environment.' }
    $IdentityText = (@($IdentityJson) -join [Environment]::NewLine)
    $ExpectedIdentity = @{}
    $ExpectedIdentity[[string]$ProfileData.artifact.distribution_name] = @{
      version=[string]$ProfileData.artifact.project_version
      sha256=[string]$ProfileData.artifact.wheel_sha256
    }
    $ExpectedIdentity['shahab-mcp-core'] = @{
      version=[string]$ProfileData.artifact.core_version
      sha256=[string]$ProfileData.artifact.core_wheel_sha256
    }
    [void](Test-InstalledDistributionIdentity -JsonText $IdentityText -Expected $ExpectedIdentity)
  }
}

if ($Mode -eq 'contract') {
  $CaptureOutput = if ([IO.Path]::IsPathRooted($Output)) { $Output } else { Join-Path $RepoRoot $Output }
  $ContractArgs = @((Join-Path $AcceptanceRoot 'contract_capture.py'), 'discover', '--profile', $ProfilePath,
      '--output', $CaptureOutput, '--bank-project-root', $BankRoot, '--bank-python', $BankPython,
      '--owner-egress-blocked', 'YES')
  & $HarnessPythonPath @ContractArgs
  exit $LASTEXITCODE
}

if ($Suite -eq 'full' -and $Mode -eq 'live') {
  if ([string]$ProfileData.bank_id -ne $Baseline) { throw 'Selected profile bank_id does not match the approved baseline.' }
  $FullSuite = Join-Path $AcceptanceRoot 'full_suite.py'
  $FullPlan = if ($PlanPath) { (Resolve-Path $PlanPath).Path } else { Join-Path $OutputPath 'full-plan.json' }
  if (-not $PlanPath) {
    $PlanArgs = @($FullSuite,'plan','--output',$FullPlan)
    if ($OwnerContractPath) { $PlanArgs += @('--owner-contract',(Resolve-Path $OwnerContractPath).Path) }
    & $HarnessPythonPath @PlanArgs
    if ($LASTEXITCODE -ne 0) { throw 'Full plan generation failed; no server was started.' }
  }
  $FullRun = Join-Path $OutputPath 'full-live'
  $LiveFullArgs = @($FullSuite,'run','--plan',$FullPlan,'--output',$FullRun,'--mode','live',
      '--baseline',$Baseline,'--approval-file',(Resolve-Path $FullApprovalFile).Path,
      '--bank-project-root',$BankRoot,'--bank-python',$BankPython,'--owner-egress-controlled','YES')
  if ($OwnerContractPath) { $LiveFullArgs += @('--owner-contract',(Resolve-Path $OwnerContractPath).Path) }
  & $HarnessPythonPath @LiveFullArgs
  exit $LASTEXITCODE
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
