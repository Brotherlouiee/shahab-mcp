$ErrorActionPreference = 'Stop'
$Bank = $PSScriptRoot
$RepoRoot = Split-Path $Bank -Parent
$Python = Join-Path $Bank '.venv\Scripts\python.exe'
$HostSource = Join-Path $Bank 'live_host\src\tourism_g05_live_host'
$CoreHarness = Join-Path $RepoRoot 'mcp core\scripts\run_20q_acceptance.py'

if (!(Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Bank venv missing: $Python" }
if (!(Test-Path -LiteralPath $HostSource -PathType Container)) { throw "Host module missing: $HostSource" }
if (!(Test-Path -LiteralPath $CoreHarness -PathType Leaf)) { throw "20Q harness missing: $CoreHarness" }

$Versions = & $Python -I -B -c "import importlib.metadata as m; print(m.version('shahab-mcp-core')+' '+m.version('bank-tourism-mcp'))"
if ($LASTEXITCODE -ne 0 -or $Versions.Trim() -ne '0.2.5 0.1.1') { throw "Unexpected installed versions: $Versions" }

$Site = (& $Python -I -B -c "import sysconfig; print(sysconfig.get_paths()['purelib'])").Trim()
if ($LASTEXITCODE -ne 0 -or !$Site) { throw 'Could not resolve venv site-packages' }
$HostPackage = Join-Path $Site 'tourism_g05_live_host'
New-Item -ItemType Directory -Force -Path $HostPackage | Out-Null
Copy-Item -LiteralPath (Join-Path $HostSource '__init__.py') -Destination $HostPackage -Force
Copy-Item -LiteralPath (Join-Path $HostSource '__main__.py') -Destination $HostPackage -Force

$Run = & (Join-Path $Bank 'Prepare.ps1')
if ($LASTEXITCODE -ne 0 -or !$Run) { throw 'Prepare.ps1 failed' }
$Run = $Run.Trim()
$DraftPath = Join-Path $Run 'draft.json'
$ApprovedPath = Join-Path $Run 'approved.json'
$PolicyPath = Join-Path $Run 'host-policy.json'
$AuditPath = Join-Path $Run 'evidence\host_budget.jsonl'

$Plan = Get-Content -Raw -Encoding UTF8 $DraftPath | ConvertFrom-Json
$Profile = Get-Content -Raw -Encoding UTF8 $Plan.profile_path | ConvertFrom-Json
$Profile.runtime.cache_ttl_seconds = 0
$Profile | ConvertTo-Json -Depth 50 | Set-Content -Encoding UTF8 $Plan.profile_path
$Plan.status = 'APPROVED'
$Plan.approval_ref = 'User approval in this chat: fixed 20-question read-only Tourism live test, 2026-12-13'
$Plan.module = 'tourism_g05_live_host'
$Plan | ConvertTo-Json -Depth 50 | Set-Content -Encoding UTF8 $ApprovedPath

$Policy = [ordered]@{
  authorization_ref = $Plan.approval_ref
  expires_at_utc = [DateTimeOffset]::UtcNow.AddMinutes(15).ToString('o')
  audit_log_path = $AuditPath
}
$Policy | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 $PolicyPath

$env:SHAHAB_TOURISM_HOST_POLICY = $PolicyPath
try {
  Write-Host "RUN: $Run"
  Write-Host 'Starting approved, read-only 20-question capture through the existing STDIO harness.'
  $HarnessCode = "import runpy,sys; from pathlib import Path; script=Path(sys.argv[3]).resolve(); sys.path.insert(0,str(script.parent)); plan=sys.argv[1]; output=sys.argv[2]; sys.argv=[str(script), '--plan', plan, '--output', output]; runpy.run_path(str(script), run_name='__main__')"
  & $Python -I -B -c $HarnessCode $ApprovedPath (Join-Path $Run 'raw.json') $CoreHarness
  $HarnessExit = $LASTEXITCODE
}
finally {
  Remove-Item Env:\SHAHAB_TOURISM_HOST_POLICY -ErrorAction SilentlyContinue
}
if ($HarnessExit -ne 0) { throw "20Q capture did not complete; inspect $Run\raw.json and $AuditPath (exit $HarnessExit)" }
Write-Host "CAPTURE_COMPLETE: $(Join-Path $Run 'raw.json')"
Write-Host "HOST_AUDIT: $AuditPath"
