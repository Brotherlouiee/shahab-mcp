param(
 [Parameter(Mandatory)][ValidateSet("install","preflight","draft","inspect","stage","check","ready","live")] [string]$Action,
 [string]$Source, [string]$OutDir, [string]$Approval, [switch]$SendOnce
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$HomeDir = 'E:\SHAHAB-MCP\G05-POST-LIVE-dev4'
$Python = "$HomeDir\Scripts\python.exe"
$Wheel = 'cccc63c876e97724e102cba378736f065489c5f2896c48a2bbd950b97c699da6'
$Lock = '714274d7de3774119d5aa8f5a23325ec6469bad8f60dad0b08afd81e61556226'
$Manifest = 'c0729a2d20cdec7a32b4dbc12be31453a66c92e8e710f191c00b6b8cbeb77fee'
$Whl = "$Root\dist\shahab_mcp_core-0.2.7.dev4-py3-none-any.whl"
$Base = "$Root\requirements-0.2.7.dev4.lock"
$Extra = "$Root\scripts\requirements-post-optional.lock"
function Assert-Digest($File,$Pin) {
 if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $Pin) { throw 'Identity mismatch' }
}
function Invoke-Isolated {
 & $Python -I -B @args
 if ($LASTEXITCODE -ne 0) { throw 'Candidate blocked' }
}
Assert-Digest $Whl $Wheel
Assert-Digest $Base $Lock
Assert-Digest $Extra 'ac6bcd0f320b201cb1640d114e04afce7de1f72d95b8091ccdbc85fd9561b76f'
Assert-Digest "$PSScriptRoot\..\wheel-0.2.7.dev4-manifest.json" $Manifest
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
 $Params = @($Action,'--version','0.2.7.dev4','--wheel',$Wheel,'--manifest',$Manifest,'--lock',$Lock)
 if ($Action -ne 'preflight') {
  if (!$Source -or $Approval -cnotmatch '^[0-9a-f]{64}$') { throw 'Reviewed approval hash required' }
  if ($Action -eq 'live' -and !$SendOnce) { throw 'Separate consent required' }
  $Params += @('--bundle',$Source,'--approval-sha256',$Approval)
 }
 Invoke-Isolated "$Root\scripts\run_post_candidate.py" @Params
}
