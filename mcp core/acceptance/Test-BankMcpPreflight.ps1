param(
  [ValidateSet('saman','tourism','tourism-0.2.8','fixture')][string]$Bank = 'saman',
  [string]$ProfilePathInput,
  [string]$BankProjectRoot,
  [string]$HarnessPythonPath,
  [string]$OutputPath = 'acceptance-preflight'
)
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$profileName = switch ($Bank) {
  'tourism-0.2.8' { 'tourism-0.2.8.json' }
  default { "$Bank.json" }
}
$profilePath = if ($ProfilePathInput) { (Resolve-Path -LiteralPath $ProfilePathInput).Path } else { Join-Path $PSScriptRoot "profiles\$profileName" }
$checks = New-Object System.Collections.Generic.List[object]
function Add-Check([string]$Name,[string]$Status,[object]$Expected,[object]$Observed,[string]$Detail='') {
  $checks.Add([ordered]@{name=$Name;status=$Status;expected=$Expected;observed=$Observed;detail=$Detail}) | Out-Null
}
function Resolve-LocalPath([string]$Value) {
  if ([IO.Path]::IsPathRooted($Value)) { return [IO.Path]::GetFullPath($Value) }
  return [IO.Path]::GetFullPath((Join-Path $repoRoot $Value))
}
$profileData = $null
if (Test-Path -LiteralPath $profilePath -PathType Leaf) {
  try { $profileData = Get-Content -LiteralPath $profilePath -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        Add-Check 'profile_json' 'PASS' 'valid JSON' 'valid JSON'
        Add-Check 'profile_tool_count' $(if ($profileData.tools.Count -eq 15) {'PASS'} else {'FAIL'}) 15 $profileData.tools.Count }
  catch { Add-Check 'profile_json' 'FAIL' 'valid JSON' $_.Exception.Message }
} else { Add-Check 'profile_file' 'FAIL' $profilePath 'missing' }
Add-Check 'powershell_runtime' 'PASS' 'Windows PowerShell 5.1 or PowerShell 7' $PSVersionTable.PSVersion.ToString()
Add-Check 'execution_policy_process' 'INFO' 'No persistent policy change' (Get-ExecutionPolicy -Scope Process) 'The launcher does not change policy; if blocked, use a temporary Process-scoped invocation.'
if (-not $HarnessPythonPath) {
  $candidate = Join-Path $PSScriptRoot '.mcp-acceptance-venv\Scripts\python.exe'
  if (Test-Path -LiteralPath $candidate -PathType Leaf) { $HarnessPythonPath = $candidate }
  else { $python = Get-Command python -ErrorAction SilentlyContinue; if ($python) { $HarnessPythonPath = $python.Source } }
}
if ($HarnessPythonPath -and (Test-Path -LiteralPath $HarnessPythonPath -PathType Leaf)) {
  $HarnessPythonPath = (Resolve-Path -LiteralPath $HarnessPythonPath).Path
  $pythonVersion = & $HarnessPythonPath -c "import sys;print('%d.%d.%d'%sys.version_info[:3])"
  Add-Check 'harness_python' $(if ($LASTEXITCODE -eq 0 -and $pythonVersion -like '3.12.*') {'PASS'} else {'FAIL'}) 'Python 3.12' $pythonVersion
  $sdk = & $HarnessPythonPath -c "import importlib.metadata as m;print(m.version('mcp'))" 2>$null
  Add-Check 'harness_mcp_sdk' $(if ($LASTEXITCODE -eq 0 -and $sdk.Trim() -eq '2.3.0') {'PASS'} else {'FAIL'}) '2.3.0' $sdk
  & $HarnessPythonPath -m pip check *> $null
  Add-Check 'harness_pip_check' $(if ($LASTEXITCODE -eq 0) {'PASS'} else {'FAIL'}) 'all locked dependencies satisfied' $LASTEXITCODE
  & $HarnessPythonPath (Join-Path $PSScriptRoot 'verify_lock.py') (Join-Path $PSScriptRoot 'requirements.lock') *> $null
  Add-Check 'harness_lock_versions' $(if ($LASTEXITCODE -eq 0) {'PASS'} else {'FAIL'}) 'exact requirements.lock versions' $LASTEXITCODE
} else { Add-Check 'harness_python' 'FAIL' 'existing Python 3.12 path; no install performed' $HarnessPythonPath 'Pass -HarnessPythonPath explicitly; preflight never installs dependencies.' }

if ($profileData -and $Bank -ne 'fixture') {
  $bankRootText = if ($BankProjectRoot) { $BankProjectRoot } else { $profileData.artifact.project_path }
  if ($profileData.artifact.kind -eq 'installed_wheel' -and -not $BankProjectRoot) {
    Add-Check 'bank_project_root' 'FAIL' 'explicit owner project root' 'not supplied'
  } else {
    $bankRoot = Resolve-LocalPath $bankRootText
    Add-Check 'bank_project_root' $(if (Test-Path -LiteralPath $bankRoot -PathType Container) {'PASS'} else {'FAIL'}) $bankRoot 'resolved independently of the current working directory'
    if ($profileData.artifact.kind -eq 'installed_wheel') {
      $wheelPath = Join-Path $bankRoot $profileData.artifact.historical_wheel_path
      if (Test-Path -LiteralPath $wheelPath -PathType Leaf) {
        $actualWheel = (Get-FileHash -LiteralPath $wheelPath -Algorithm SHA256).Hash.ToLowerInvariant()
        Add-Check 'tourism_wheel_sha256' $(if ($actualWheel -eq $profileData.artifact.historical_wheel_sha256) {'PASS'} else {'FAIL'}) $profileData.artifact.historical_wheel_sha256 $actualWheel
      } else { Add-Check 'tourism_wheel' 'FAIL' $wheelPath 'missing' }
      $bankPython = Join-Path $bankRoot '.venv\Scripts\python.exe'
      if (Test-Path -LiteralPath $bankPython -PathType Leaf) {
        $code = "import importlib.metadata as m,json,sys; data=[];`nfor n in sys.argv[1:]:`n d=m.distribution(n); u=json.loads(d.read_text('direct_url.json') or '{}'); a=u.get('archive_info',{}); h=a.get('hashes',{}).get('sha256') or str(a.get('hash','')); h=h[7:] if h.startswith('sha256=') else h; data.append({'name':n,'version':d.version,'sha256':h})`nprint(json.dumps(data,ensure_ascii=True))"
        $bankSdk = & $bankPython -c "import importlib.metadata as m;print(m.version('mcp'))" 2>$null
        Add-Check 'bank_mcp_sdk' $(if ($LASTEXITCODE -eq 0 -and $bankSdk.Trim() -eq '2.3.0') {'PASS'} else {'FAIL'}) '2.3.0' $bankSdk
        & $bankPython -m pip check *> $null
        Add-Check 'bank_pip_check' $(if ($LASTEXITCODE -eq 0) {'PASS'} else {'FAIL'}) 'owner environment dependencies consistent' $LASTEXITCODE
        $identityText = (& $bankPython -c $code $profileData.artifact.distribution_name 'shahab-mcp-core') -join [Environment]::NewLine
        if ($LASTEXITCODE -eq 0) {
          . (Join-Path $PSScriptRoot 'Validate-InstalledIdentity.ps1')
          $expectedIdentity = @{}
          $expectedIdentity[$profileData.artifact.distribution_name] = @{version=[string]$profileData.artifact.project_version;sha256=[string]$profileData.artifact.wheel_sha256}
          $expectedIdentity['shahab-mcp-core'] = @{version=[string]$profileData.artifact.core_version;sha256=[string]$profileData.artifact.core_wheel_sha256}
          try { [void](Test-InstalledDistributionIdentity -JsonText $identityText -Expected $expectedIdentity); Add-Check 'installed_distribution_identity' 'PASS' 'name/version/wheel origin match' 'two expected distributions' }
          catch { Add-Check 'installed_distribution_identity' 'FAIL' 'name/version/wheel origin match' $_.Exception.Message }
        } else { Add-Check 'installed_distribution_identity' 'FAIL' 'installed metadata readable' 'python identity query failed' }
      } else { Add-Check 'bank_venv' 'FAIL' 'existing owner venv Python' $bankPython 'No venv creation or installation performed.' }
      Add-Check 'owner_dependency_lock' 'WARN' 'complete exact lock including Core' 'INCOMPLETE' 'The supplied Tourism 0.2.8 lock omits shahab-mcp-core==0.2.3. Direct_url identity records wheel origin; it does not hash every installed file.'
    } else {
      $pyproject = Join-Path $bankRoot 'pyproject.toml'
      Add-Check 'source_artifact' $(if (Test-Path -LiteralPath $pyproject -PathType Leaf) {'PASS'} else {'BLOCKED'}) $pyproject $(if (Test-Path -LiteralPath $pyproject -PathType Leaf) {'present'} else {'missing'})
      $bankPython = if ($env:OS -eq 'Windows_NT') {Join-Path $bankRoot '.venv\Scripts\python.exe'} else {Join-Path $bankRoot '.venv\bin\python'}
      Add-Check 'bank_venv' $(if (Test-Path -LiteralPath $bankPython -PathType Leaf) {'PASS'} else {'BLOCKED'}) $bankPython $(if (Test-Path -LiteralPath $bankPython -PathType Leaf) {'present'} else {'missing; no install attempted'})
    }
  }
}
Add-Check 'network_probe' 'NOT_RUN' 'no network during preflight' '0 requests' 'For live mode, externally restrict egress to the exact approved official hosts; the launcher cannot enforce process-wide egress.'
$failures = @($checks | Where-Object { $_.status -eq 'FAIL' })
$status = if ($failures.Count) {'BLOCKED'} else {'READY_WITH_DECLARED_LIMITS'}
$checkRows = $checks.ToArray()
$report = [ordered]@{schema_version=1;mission='G03';bank=$Bank;mode='preflight';status=$status;
  generated_at_utc=[DateTime]::UtcNow.ToString('o');network_requests=0;server_started=$false;checks=$checkRows}
$destination = Resolve-LocalPath $OutputPath
New-Item -ItemType Directory -Force -Path $destination | Out-Null
$reportFile = Join-Path $destination ("preflight-$Bank-" + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '.json')
$report | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $reportFile -Encoding UTF8
Write-Output ($report | ConvertTo-Json -Depth 20 -Compress)
if ($status -eq 'BLOCKED') { exit 4 }
exit 0
