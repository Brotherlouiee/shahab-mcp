param(
  [Parameter(Mandatory=$true)][string]$HarnessPythonPath,
  [Parameter(Mandatory=$true)][string]$AcceptanceRoot
)
$ErrorActionPreference = 'Stop'

# Knowledge basis: ENGINEERING_LESSONS section 8 item 166 requires checking the
# actual launcher boundary; PLAYBOOK sections 4-5 require reproducible evidence
# and fail-closed checks; REA audit lesson groups 94/128 prohibit inferring
# installation identity from a successful process start.
$launcher = Join-Path $AcceptanceRoot 'Run-BankMcpAcceptance.ps1'
$sourceProfile = Join-Path $AcceptanceRoot 'profiles\tourism-0.2.8.json'
$fixtureServer = (Resolve-Path -LiteralPath (Join-Path $AcceptanceRoot 'fixture_server.py')).Path
$runRoot = Join-Path ([IO.Path]::GetTempPath()) ('shahab-installed-wheel-fixture-' + [Guid]::NewGuid().ToString('N'))
$projectRoot = Join-Path $runRoot 'synthetic-owner-project'
$outputRoot = Join-Path $runRoot 'output'
$venv = Join-Path $projectRoot '.venv'
$profilePath = Join-Path $runRoot 'synthetic-installed-wheel-profile.json'
$oldGuard = $env:SHAHAB_ACCEPTANCE_TEST_ONLY_SYNTHETIC_INSTALLED_WHEEL
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
function Write-ProfileJson([string]$Path,[object]$Value) {
  [IO.File]::WriteAllText($Path,($Value | ConvertTo-Json -Depth 30),$utf8NoBom)
}
New-Item -ItemType Directory -Force -Path (Join-Path $projectRoot 'dist') | Out-Null
try {
  # Create an isolated venv that inherits only the already-locked harness SDK;
  # no package installation or network operation is performed.
  & $HarnessPythonPath -m venv --system-site-packages $venv
  if ($LASTEXITCODE -ne 0) { throw 'synthetic_bank_venv_creation_failed' }
  $bankPython = Join-Path $venv 'Scripts\python.exe'
  if (-not (Test-Path -LiteralPath $bankPython -PathType Leaf)) { throw 'synthetic_bank_python_missing' }
  $sitePackages = (& $bankPython -c "import sysconfig;print(sysconfig.get_paths()['purelib'])" | Select-Object -Last 1).Trim()
  if ($LASTEXITCODE -ne 0 -or -not $sitePackages) { throw 'synthetic_bank_site_packages_unavailable' }

  $wheelPath = Join-Path $projectRoot 'dist\synthetic-tourism.whl'
  [IO.File]::WriteAllText($wheelPath,'synthetic tourism wheel bytes; no bank artifact',([Text.Encoding]::ASCII))
  $tourismHash = (Get-FileHash -LiteralPath $wheelPath -Algorithm SHA256).Hash.ToLowerInvariant()
  $coreHash = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::ASCII.GetBytes('synthetic core wheel bytes'))).Replace('-','').ToLowerInvariant()

  $metadataRows = @(
    @{leaf='shahab_tourism_public_mcp-0.2.8.dist-info'; name='shahab-tourism-public-mcp'; version='0.2.8'; hash=$tourismHash},
    @{leaf='shahab_mcp_core-0.2.3.dist-info'; name='shahab-mcp-core'; version='0.2.3'; hash=$coreHash}
  )
  foreach ($row in $metadataRows) {
    $distInfo = Join-Path $sitePackages $row.leaf
    New-Item -ItemType Directory -Force -Path $distInfo | Out-Null
    [IO.File]::WriteAllText((Join-Path $distInfo 'METADATA'),("Metadata-Version: 2.1`nName: {0}`nVersion: {1}`n`n" -f $row.name,$row.version),([Text.Encoding]::ASCII))
    [IO.File]::WriteAllText((Join-Path $distInfo 'WHEEL'),"Wheel-Version: 1.0`nGenerator: acceptance-test`nRoot-Is-Purelib: true`nTag: py3-none-any`n",([Text.Encoding]::ASCII))
    $directUrl = @{url=('file:///' + $wheelPath.Replace('\','/')); archive_info=@{hashes=@{sha256=$row.hash}}} | ConvertTo-Json -Depth 5 -Compress
    [IO.File]::WriteAllText((Join-Path $distInfo 'direct_url.json'),$directUrl,([Text.Encoding]::ASCII))
  }

  $profile = Get-Content -LiteralPath $sourceProfile -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
  $profile.bank_id = 'tourism_0_2_8_synthetic_installed_wheel_fixture'
  $profile.artifact.project_path = ''
  $profile.artifact.project_version = '0.2.8'
  $profile.artifact.distribution_name = 'shahab-tourism-public-mcp'
  $profile.artifact.wheel_sha256 = $tourismHash
  $profile.artifact.historical_wheel_path = 'dist/synthetic-tourism.whl'
  $profile.artifact.historical_wheel_sha256 = $tourismHash
  $profile.artifact.core_version = '0.2.3'
  $profile.artifact.core_wheel_sha256 = $coreHash
  $profile.artifact | Add-Member -Force -NotePropertyName core_wheel_path -NotePropertyValue $null
  $profile.artifact.dependencies_lock = $null
  $profile.artifact.dependency_lock_sha256 = $null
  $profile.artifact.dependency_lock_complete = $false
  $profile.artifact | Add-Member -Force -NotePropertyName synthetic_test_fixture -NotePropertyValue $true
  $profile.server.command = '${PYTHON}'
  $profile.server.args = @($fixtureServer)
  $profile.server.cwd = '${PROJECT_ROOT}'
  $profile.server.env = @{FIXTURE_TOOL_PREFIX='tb'}
  $profile.server.offline_guard = 'synthetic_installed_wheel_fixture'
  $fixtureProfile = Get-Content -LiteralPath (Join-Path $AcceptanceRoot 'profiles\fixture.json') -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
  $profile.tools = $fixtureProfile.tools
  foreach ($tool in $profile.tools) { $tool.name = ([string]$tool.name).Replace('fx_','tb_') }
  $profile.gold_dataset = $null
  Write-ProfileJson $profilePath $profile

  # Positive launcher path: exact wheel bytes + installed versions + direct_url
  # origins pass, then 15 fixture STDIO calls complete under the explicit test guard.
  $env:SHAHAB_ACCEPTANCE_TEST_ONLY_SYNTHETIC_INSTALLED_WHEEL = 'YES'
  $cli = @(& $launcher -Bank tourism-0.2.8 -Mode offline -Profile $profilePath -BankProjectRoot $projectRoot -HarnessPythonPath $HarnessPythonPath -Output $outputRoot 2>&1)
  if ($LASTEXITCODE -ne 0) { throw ("synthetic_installed_wheel_positive_failed exit={0}; output={1}" -f $LASTEXITCODE,([string]::Join("`n",[string[]]$cli))) }
  $resultFile = Get-ChildItem -LiteralPath $outputRoot -Recurse -Filter 'result.json' | Select-Object -First 1
  if (-not $resultFile) { throw 'synthetic_installed_wheel_result_missing' }
  $result = Get-Content -LiteralPath $resultFile.FullName -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
  if ($result.summary.calls_started -ne 15 -or $result.summary.responses_succeeded -ne 15) { throw 'synthetic_installed_wheel_must_complete_15_stdio_calls' }

  # Fail-closed guard: the exact same synthetic installation is refused when the
  # private test-only environment flag is absent.
  Remove-Item Env:SHAHAB_ACCEPTANCE_TEST_ONLY_SYNTHETIC_INSTALLED_WHEEL -ErrorAction SilentlyContinue
  $guardRejected = $false
  $guardText = ''
  $guardExit = 0
  try {
    $guardOutput = @(& $launcher -Bank tourism-0.2.8 -Mode offline -Profile $profilePath -BankProjectRoot $projectRoot -HarnessPythonPath $HarnessPythonPath -Output (Join-Path $runRoot 'guard-rejected') 2>&1)
    $guardExit = $LASTEXITCODE
    $guardText = [string]::Join("`n",[string[]]$guardOutput)
  } catch { $guardExit = 1; $guardText = $_.Exception.ToString() }
  $guardRejected = ($guardExit -ne 0) -and ($guardText.Contains('offline_run_refused') -or $guardText.Contains('synthetic_installed_wheel_test_guard_mismatch'))
  if (-not $guardRejected) { throw 'synthetic_installed_wheel_without_test_guard_was_not_rejected' }

  # Fail-closed wheel hash case.
  $badHash = Get-Content -LiteralPath $profilePath -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
  $badHash.artifact.historical_wheel_sha256 = ('0' * 64)
  $badHashPath = Join-Path $runRoot 'wrong-wheel-hash-profile.json'
  Write-ProfileJson $badHashPath $badHash
  $env:SHAHAB_ACCEPTANCE_TEST_ONLY_SYNTHETIC_INSTALLED_WHEEL = 'YES'
  $hashRejected = $false
  try {
    $badHashOutput = @(& $launcher -Bank tourism-0.2.8 -Mode offline -Profile $badHashPath -BankProjectRoot $projectRoot -HarnessPythonPath $HarnessPythonPath -Output (Join-Path $runRoot 'bad-hash') 2>&1)
    $hashRejected = ($LASTEXITCODE -ne 0) -and ([string]::Join("`n",[string[]]$badHashOutput).Contains('wheel SHA256 does not match'))
  } catch { $hashRejected = $_.Exception.ToString().Contains('wheel SHA256 does not match') }
  if (-not $hashRejected) { throw 'synthetic_installed_wheel_bad_hash_was_not_rejected' }

  # Fail-closed installed-version case.
  $badVersion = Get-Content -LiteralPath $profilePath -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
  $badVersion.artifact.project_version = '9.9.9'
  $badVersionPath = Join-Path $runRoot 'wrong-installed-version-profile.json'
  Write-ProfileJson $badVersionPath $badVersion
  $versionRejected = $false
  try {
    $badVersionOutput = @(& $launcher -Bank tourism-0.2.8 -Mode offline -Profile $badVersionPath -BankProjectRoot $projectRoot -HarnessPythonPath $HarnessPythonPath -Output (Join-Path $runRoot 'bad-version') 2>&1)
    $versionRejected = ($LASTEXITCODE -ne 0) -and ([string]::Join("`n",[string[]]$badVersionOutput).Contains('INSTALLED_IDENTITY_VERSION_MISMATCH'))
  } catch { $versionRejected = $_.Exception.ToString().Contains('INSTALLED_IDENTITY_VERSION_MISMATCH') }
  if (-not $versionRejected) { throw 'synthetic_installed_wheel_bad_version_was_not_rejected' }
} finally {
  if ($null -eq $oldGuard) { Remove-Item Env:SHAHAB_ACCEPTANCE_TEST_ONLY_SYNTHETIC_INSTALLED_WHEEL -ErrorAction SilentlyContinue }
  else { $env:SHAHAB_ACCEPTANCE_TEST_ONLY_SYNTHETIC_INSTALLED_WHEEL = $oldGuard }
  Remove-Item -LiteralPath $runRoot -Recurse -Force -ErrorAction SilentlyContinue
}
$global:LASTEXITCODE = 0
Write-Output 'synthetic_installed_wheel=PASS; network_requests=0; stdio_calls=15; hash_and_version_fail_closed=PASS; default_guard=PASS'
