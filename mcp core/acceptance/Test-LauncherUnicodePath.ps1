param(
  [Parameter(Mandatory=$true)][string]$HarnessPythonPath,
  [Parameter(Mandatory=$true)][string]$AcceptanceRoot
)
$ErrorActionPreference = 'Stop'

# Knowledge gate: ENGINEERING_LESSONS section 8 item 166 requires matching UTF-8
# across PowerShell/CLI/STDIO/SDK. PLAYBOOK sections 4-5 require checking the
# real path and assertion, and the REA audit lesson groups at lines 94/128 require
# evidence-linked reporting and independent checks. Build expected Persian from ASCII codepoints
# so Windows PowerShell 5.1 source decoding cannot corrupt the test oracle.
function Convert-CodePointsToString([int[]]$CodePoints) {
  $characters = New-Object char[] $CodePoints.Length
  for ($index = 0; $index -lt $CodePoints.Length; $index++) {
    $characters[$index] = [char]$CodePoints[$index]
  }
  return (-join $characters)
}
function Get-CodePointTrace([string]$Text) {
  $items = @()
  foreach ($character in $Text.ToCharArray()) {
    $items += ('U+{0:X4}' -f [int]$character)
  }
  return [string]::Join(' ', [string[]]$items)
}
function Get-Utf8Hex([string]$Text) {
  return [BitConverter]::ToString([Text.Encoding]::UTF8.GetBytes($Text)).Replace('-', '')
}
function Assert-OrdinalEqual([string]$Expected,[string]$Actual,[string]$Label) {
  if (-not [string]::Equals($Expected,$Actual,[StringComparison]::Ordinal)) {
    throw ("{0}_ordinal_mismatch; expected_cp={1}; actual_cp={2}; expected_utf8={3}; actual_utf8={4}" -f `
      $Label,(Get-CodePointTrace $Expected),(Get-CodePointTrace $Actual),(Get-Utf8Hex $Expected),(Get-Utf8Hex $Actual))
  }
  Write-Output ("unicode_assertion={0}; expected_cp={1}; actual_cp={2}; PASS" -f `
    $Label,(Get-CodePointTrace $Expected),(Get-CodePointTrace $Actual))
}

$expectedName = Convert-CodePointsToString @(0x0634,0x0647,0x0627,0x0628,0x0020,0x0622,0x0632,0x0645,0x0648,0x0646,0x0020,0x0645,0x0633,0x06CC,0x0631,0x0020,0x0628,0x0627,0x0020,0x0641,0x0627,0x0635,0x0644,0x0647)
$expectedOutputName = Convert-CodePointsToString @(0x062E,0x0631,0x0648,0x062C,0x06CC,0x0020,0x0627,0x062C,0x0631,0x0627,0x06CC,0x0020,0x0622,0x0641,0x0644,0x0627,0x06CC,0x0646,0x0020,0x0628,0x0627,0x0020,0x0641,0x0627,0x0635,0x0644,0x0647)
$expectedPreflightName = Convert-CodePointsToString @(0x06AF,0x0632,0x0627,0x0631,0x0634,0x0020,0x067E,0x06CC,0x0634,0x200C,0x067E,0x0631,0x0648,0x0627,0x0632,0x0020,0x0645,0x062D,0x0644,0x06CC)
$expectedProfileLeaf = (Convert-CodePointsToString @(0x067E,0x0631,0x0648,0x0641,0x0627,0x06CC,0x0644)) + ' ' + `
  (Convert-CodePointsToString @(0x06AF,0x0631,0x062F,0x0634,0x06AF,0x0631,0x06CC)) + ' ' + `
  (Convert-CodePointsToString @(0x062A,0x0627,0x0631,0x06CC,0x062E,0x06CC)) + ' - fixture.json'
$expectedLeadWord = Convert-CodePointsToString @(0x0634,0x0647,0x0627,0x0628)
# Run 22 mojibake: UTF-8 bytes for the Persian lead word were read as CP1252.
$knownMojibake = Convert-CodePointsToString @(0x00D8,0x00B4,0x00D9,0x2021,0x00D8,0x00A7,0x00D8,0x00A8)
$mojibakeRejected = $false
try {
  Assert-OrdinalEqual $expectedLeadWord $knownMojibake 'run22_mojibake_negative'
} catch {
  $mojibakeRejected = $_.Exception.Message -like 'run22_mojibake_negative_ordinal_mismatch*'
}
if (-not $mojibakeRejected) { throw 'run22_mojibake_negative_was_not_rejected_by_ordinal_assertion' }
Write-Output ("unicode_assertion=run22_mojibake_negative; expected=reject; actual=rejected_by_Assert-OrdinalEqual; expected_cp={0}; actual_cp={1}; PASS" -f (Get-CodePointTrace $expectedLeadWord),(Get-CodePointTrace $knownMojibake))

$launcher = Join-Path $AcceptanceRoot 'Run-BankMcpAcceptance.ps1'
$fixtureServer = Join-Path $AcceptanceRoot 'fixture_server.py'
$runRoot = Join-Path $env:RUNNER_TEMP ('shahab-unicode-' + [Guid]::NewGuid().ToString('N'))
$temp = Join-Path $runRoot $expectedName
$expectedTempPath = [IO.Path]::GetFullPath($temp)
New-Item -ItemType Directory -Force -Path $temp | Out-Null
$actualTempPath = (Resolve-Path -LiteralPath $temp).Path
Assert-OrdinalEqual $expectedTempPath $actualTempPath 'unicode_temp_absolute_path'
if (-not [IO.Path]::IsPathRooted($actualTempPath)) { throw 'unicode_temp_path_not_absolute' }

$profilePath = Join-Path $temp $expectedProfileLeaf
$expectedProfilePath = [IO.Path]::GetFullPath($profilePath)
$actualProfileLeaf = [IO.Path]::GetFileName($expectedProfilePath)
Assert-OrdinalEqual $expectedProfileLeaf $actualProfileLeaf 'unicode_profile_filename'
$profileSource = Join-Path $AcceptanceRoot 'profiles\tourism-0.2.8.json'
$fixtureProfile = Get-Content -LiteralPath $profileSource -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
$fixtureProfile.bank_id = 'tourism_0_2_8_offline_fixture'
$fixtureProfile.bank_name = $expectedName
$fixtureProfile.artifact = [ordered]@{kind='synthetic fixture';project_path='.';source_commit='offline-fixture';project_version='0.0.0'}
foreach ($tool in $fixtureProfile.tools) { $tool.arguments = @{} }
$fixtureProfile.server.command = (Resolve-Path -LiteralPath $HarnessPythonPath).Path
$fixtureProfile.server.args = @((Resolve-Path -LiteralPath $fixtureServer).Path)
$fixtureProfile.server.cwd = '${PROJECT_ROOT}'
$fixtureProfile.server.offline_guard = 'synthetic_fixture'
$fixtureProfile.server.env = @{'FIXTURE_TOOL_PREFIX'='tb'}
$profileJson = $fixtureProfile | ConvertTo-Json -Depth 30
$utf8NoBom = [System.Text.UTF8Encoding]::new($false,$true)
[IO.File]::WriteAllText($profilePath,$profileJson,$utf8NoBom)
$profileBytes = [IO.File]::ReadAllBytes($profilePath)
if ($profileBytes.Length -ge 3 -and $profileBytes[0] -eq 239 -and $profileBytes[1] -eq 187 -and $profileBytes[2] -eq 191) { throw 'profile_json_must_be_utf8_without_bom' }
$profileRoundTrip = Get-Content -LiteralPath $profilePath -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
Assert-OrdinalEqual $expectedName ([string]$profileRoundTrip.bank_name) 'profile_json_utf8_roundtrip'
$profilePathActual = (Resolve-Path -LiteralPath $profilePath).Path
Assert-OrdinalEqual $expectedProfilePath $profilePathActual 'profile_absolute_path'

$outputPath = Join-Path $temp $expectedOutputName
$expectedOutputPath = [IO.Path]::GetFullPath($outputPath)
$preflightOutput = Join-Path $temp $expectedPreflightName
$expectedPreflightPath = [IO.Path]::GetFullPath($preflightOutput)
$old = Get-Location
try {
  Set-Location -LiteralPath $temp
  $actualCwd = (Get-Location).Path
  Assert-OrdinalEqual $expectedTempPath $actualCwd 'fixture_cwd_different_from_checkout'
  if ([string]::Equals($actualCwd,$old.Path,[StringComparison]::OrdinalIgnoreCase)) { throw 'fixture_cwd_was_not_changed' }

  Write-Output 'unicode_fixture_stage=preflight'
  $preflightLines = @(& $launcher -Bank fixture -Profile $profilePath -Mode preflight -HarnessPythonPath $HarnessPythonPath -Output $preflightOutput 2>$null)
  if ($LASTEXITCODE -ne 0) { throw ("Offline preflight failed with exit code {0}" -f $LASTEXITCODE) }
  $preflight = Get-ChildItem -LiteralPath $preflightOutput -Recurse -Filter 'preflight-fixture-*.json' | Select-Object -First 1
  if (-not $preflight) { throw 'preflight_report_missing' }
  $actualPreflightDir = (Resolve-Path -LiteralPath $preflight.Directory.FullName).Path
  Assert-OrdinalEqual $expectedPreflightPath $actualPreflightDir 'preflight_absolute_output_path'
  $expectedPreflightReportPath = [IO.Path]::GetFullPath((Join-Path $expectedPreflightPath $preflight.Name))
  Assert-OrdinalEqual $expectedPreflightReportPath $preflight.FullName 'preflight_report_absolute_path'
  $preflightReport = Get-Content -LiteralPath $preflight.FullName -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
  if ($preflightReport.network_requests -ne 0 -or $preflightReport.server_started -ne $false -or $preflightReport.status -ne 'READY_WITH_DECLARED_LIMITS') {
    throw 'preflight_must_be_offline_and_must_not_start_server'
  }
  $toolCountCheck = @($preflightReport.checks | Where-Object { $_.name -eq 'profile_tool_count' })[0]
  if (-not $toolCountCheck -or $toolCountCheck.status -ne 'PASS' -or $toolCountCheck.observed -ne 15) {
    throw 'preflight_must_observe_all_15_fixture_tools'
  }
  $preflightJsonLine = $null
  foreach ($line in $preflightLines) {
    try {
      $candidate = ConvertFrom-Json -InputObject ([string]$line) -ErrorAction Stop
      if ($candidate.mode -eq 'preflight' -and $candidate.bank -eq 'fixture') { $preflightJsonLine = $candidate }
    } catch { }
  }
  if (-not $preflightJsonLine -or $preflightJsonLine.network_requests -ne 0 -or $preflightJsonLine.server_started -ne $false) {
    throw 'preflight_cli_json_missing_or_invalid'
  }

  Write-Output 'unicode_fixture_stage=offline_cli'
  $cliLines = @(& $launcher -Bank fixture -Profile $profilePath -Mode offline -HarnessPythonPath $HarnessPythonPath -Output $outputPath 2>$null)
  if ($LASTEXITCODE -ne 0) { throw ("Offline profile CLI failed with exit code {0}" -f $LASTEXITCODE) }
  $cliSummary = $null
  foreach ($line in $cliLines) {
    try {
      $candidate = ConvertFrom-Json -InputObject ([string]$line) -ErrorAction Stop
      if ($candidate.run_id -and $candidate.output) { $cliSummary = $candidate }
    } catch { }
  }
  if (-not $cliSummary) { throw 'offline_cli_json_summary_missing_or_invalid' }
  Assert-OrdinalEqual $expectedOutputPath ([string]$cliSummary.output) 'cli_json_output_path'

  $expectedRunDir = Join-Path (Join-Path $outputPath 'tourism_0_2_8_offline_fixture') ([string]$cliSummary.run_id)
  $expectedResultPath = [IO.Path]::GetFullPath((Join-Path $expectedRunDir 'result.json'))
  $result = Get-Item -LiteralPath $expectedResultPath -ErrorAction Stop
  Assert-OrdinalEqual $expectedResultPath $result.FullName 'result_absolute_path'
  $payload = Get-Content -LiteralPath $result.FullName -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
  Assert-OrdinalEqual $expectedName ([string]$payload.bank_name) 'python_profile_json_unicode_roundtrip'
  Assert-OrdinalEqual $expectedProfileLeaf ([string]$payload.profile_name) 'result_profile_filename'
  if ($payload.bank_id -ne 'tourism_0_2_8_offline_fixture' -or $payload.summary.calls_started -ne 15 -or $payload.summary.responses_succeeded -ne 15) {
    throw 'synthetic_fixture_must_complete_all_15_stdio_calls'
  }
} catch {
  Write-Error ("unicode_fixture_stage={0}; {1}; stack={2}" -f $_.InvocationInfo.ScriptLineNumber,$_.Exception.ToString(),$_.ScriptStackTrace)
  throw
} finally {
  Set-Location -LiteralPath $old
}
Write-Output ("PowerShell={0}; profile=tourism-0.2.8-derived-offline-fixture; live_requests=0; calls=15; temp_utf8={1}; result_utf8={2}; PASS" -f `
  $PSVersionTable.PSVersion.ToString(),(Get-Utf8Hex $actualTempPath),(Get-Utf8Hex $result.FullName))
