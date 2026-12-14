param(
 [Parameter(Mandatory)][ValidateSet("install","preflight","draft","inspect","stage","check","ready","live")] [string]$Action,
 [string]$Source, [string]$OutDir, [string]$Approval, [switch]$SendOnce
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$HomeDir = 'E:\SHAHAB-MCP\G05-POST-LIVE-dev5'
$Python = "$HomeDir\Scripts\python.exe"
$Wheel = 'a5e978832fc6b4419c52ac0c9ae8af7a8429334d5976cb779c942fb34f472f53'
$Lock = 'a064679455071b331dc01a00c306f66d0aa0c9b42b120480527d438ed391482e'
$Manifest = 'c98cbca09e0eae9604368b52bf3e3d7ed719d8e04be8dcffdb3470c898cf7748'
$Whl = "$Root\dist\shahab_mcp_core-0.2.7.dev5-py3-none-any.whl"
$Base = "$Root\requirements-0.2.7.dev5.lock"
$Extra = "$Root\scripts\requirements-post-optional-v2.lock"
function Assert-Digest($File,$Pin) {
 if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $Pin) { throw 'Identity mismatch' }
}
function Invoke-Isolated {
 & $Python -I -B @args
 if ($LASTEXITCODE -ne 0) { throw 'Candidate blocked' }
}
Assert-Digest $Whl $Wheel
Assert-Digest $Base $Lock
Assert-Digest $Extra '3e4a11e35201f67d5867c695f2c68e3a44727bec5d69fc157bf86684e4b250e1'
Assert-Digest "$PSScriptRoot\..\wheel-0.2.7.dev5-manifest.json" $Manifest
if ($Action -eq 'install') {
 New-Item -ItemType Directory -Path $HomeDir | Out-Null
 & py -3.12 -m venv $HomeDir
 if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
 Invoke-Isolated -m pip install -r $Base -r $Extra setuptools==84.2.1
 Invoke-Isolated -m pip install --no-index --no-deps $Whl
 Invoke-Isolated -m pip check
 $Action = 'preflight'
}
if ($Action -in 'draft','inspect','stage','check') {
 $Params = @($Action,$Source)
 if ($Action -in 'stage','draft') { $Params += @('--out',$OutDir) }
 Invoke-Isolated "$Root\scripts\post_owner.py" @Params
} else {
 $Params = @($Action,'--version','0.2.7.dev5','--wheel',$Wheel,'--manifest',$Manifest,'--lock',$Lock)
 if ($Action -ne 'preflight') {
  if (!$Source -or $Approval -cnotmatch '^[0-9a-f]{64}$') { throw 'Reviewed approval hash required' }
  if ($Action -eq 'live' -and !$SendOnce) { throw 'Separate consent required' }
  $Params += @('--bundle',$Source,'--approval-sha256',$Approval)
 }
 Invoke-Isolated "$Root\scripts\run_post_candidate.py" @Params
}
