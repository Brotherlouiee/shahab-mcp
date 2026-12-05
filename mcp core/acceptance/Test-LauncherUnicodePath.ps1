param(
  [Parameter(Mandatory=$true)][string]$HarnessPythonPath,
  [Parameter(Mandatory=$true)][string]$AcceptanceRoot
)
$ErrorActionPreference = 'Stop'
$launcher = Join-Path $AcceptanceRoot 'Run-BankMcpAcceptance.ps1'
$fixtureServer = Join-Path $AcceptanceRoot 'fixture_server.py'
$repoRoot = (Resolve-Path (Join-Path $AcceptanceRoot '..\..')).Path
$temp = Join-Path $env:RUNNER_TEMP 'شهاب آزمون مسیر با فاصله'
New-Item -ItemType Directory -Force -Path $temp | Out-Null
$profilePath = Join-Path $temp 'پروفایل گردشگری تاریخی - fixture.json'
Write-Output 'unicode_fixture_stage=load_profile'
$fixtureProfile = Get-Content -LiteralPath (Join-Path $AcceptanceRoot 'profiles\tourism-0.2.8.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$fixtureProfile.bank_id = 'tourism_0_2_8_offline_fixture'
$fixtureProfile.bank_name = 'آزمون آفلاین شکل پروفایل تاریخی گردشگری'
$fixtureProfile.artifact = [ordered]@{kind='synthetic fixture';project_path='.';source_commit='offline-fixture';project_version='0.0.0'}
foreach ($tool in $fixtureProfile.tools) { $tool.arguments = @{} }
$fixtureProfile.server.command = $HarnessPythonPath
$fixtureProfile.server.args = @($fixtureServer)
$fixtureProfile.server.cwd = '${PROJECT_ROOT}'
$fixtureProfile.server.offline_guard = 'synthetic_fixture'
$fixtureProfile.server.env = @{'FIXTURE_TOOL_PREFIX'='tb'}
Write-Output 'unicode_fixture_stage=write_profile'
$profileJson = $fixtureProfile | ConvertTo-Json -Depth 30
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[IO.File]::WriteAllText($profilePath, $profileJson, $utf8NoBom)
$profileBytes = [IO.File]::ReadAllBytes($profilePath)
if ($profileBytes.Length -ge 3 -and $profileBytes[0] -eq 239 -and $profileBytes[1] -eq 187 -and $profileBytes[2] -eq 191) { throw 'Synthetic profile JSON must be UTF-8 without a BOM.' }
$outputPath = Join-Path $temp 'خروجی اجرای آفلاین با فاصله'
$old = Get-Location
try {
  Set-Location -LiteralPath $temp
  $preflightOutput = Join-Path $temp 'گزارش پیش‌پرواز محلی'
  Write-Output 'unicode_fixture_stage=preflight'
  & $launcher -Bank fixture -Profile $profilePath -Mode preflight -HarnessPythonPath $HarnessPythonPath -Output $preflightOutput
  if ($LASTEXITCODE -ne 0) { throw "Offline preflight failed with exit code $LASTEXITCODE" }
  $preflight = Get-ChildItem -LiteralPath $preflightOutput -Recurse -Filter 'preflight-fixture-*.json' | Select-Object -First 1
  if (-not $preflight) { throw 'Preflight did not emit its report.' }
  $preflightReport = Get-Content -LiteralPath $preflight.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
  if ($preflightReport.network_requests -ne 0 -or $preflightReport.server_started -ne $false -or $preflightReport.status -ne 'READY_WITH_DECLARED_LIMITS') {
    throw 'Preflight must be offline and report readiness without starting the MCP server.'
  }
  $toolCountCheck = @($preflightReport.checks | Where-Object { $_.name -eq 'profile_tool_count' })[0]
  if (-not $toolCountCheck -or $toolCountCheck.status -ne 'PASS' -or $toolCountCheck.observed -ne 15) {
    throw 'Preflight must inspect the supplied 15-tool fixture profile and report the observed count.'
  }
  Write-Output 'unicode_fixture_stage=offline_cli'
  & $launcher -Bank fixture -Profile $profilePath -Mode offline -HarnessPythonPath $HarnessPythonPath -Output $outputPath
  if ($LASTEXITCODE -ne 0) { throw "Offline profile CLI failed with exit code $LASTEXITCODE" }
} catch {
  Write-Error ("unicode_fixture_stage=$($_.InvocationInfo.ScriptLineNumber); $($_.Exception.ToString()); stack=$($_.ScriptStackTrace)")
  throw
} finally {
  Set-Location -LiteralPath $old
}
$result = Get-ChildItem -LiteralPath $outputPath -Recurse -Filter result.json | Select-Object -First 1
if (-not $result) { throw 'Offline profile CLI did not write result.json.' }
$payload = Get-Content -LiteralPath $result.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
if ($payload.bank_id -ne 'tourism_0_2_8_offline_fixture' -or $payload.summary.calls_started -ne 15 -or $payload.summary.responses_succeeded -ne 15) {
  throw 'Tourism-shaped offline fixture invocation did not complete all 15 independent STDIO calls.'
}
Write-Output "PowerShell=$($PSVersionTable.PSVersion.ToString()); profile=tourism-0.2.8-derived-offline-fixture; live_requests=0; calls=15; PASS"
