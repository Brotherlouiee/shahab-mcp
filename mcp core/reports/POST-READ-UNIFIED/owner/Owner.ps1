param(
 [Parameter(Mandatory)][ValidateSet("install","preflight","draft","inspect","stage","check","ready","live")] [string]$Action,
 [string]$Source, [string]$OutDir, [string]$Approval, [switch]$SendOnce
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$HomeDir = 'E:\SHAHAB-MCP\G05-POST-LIVE-dev9'
$Python = "$HomeDir\Scripts\python.exe"
$Wheel = '8e884fea422a8a52f58803b278eeb22fdf1f315f8666ddb7ce97fcb41aef8b89'
$Lock = 'e178e5469131a4c9be13c3f21d5f3f9ef4a3c169fb61790037eb60f2fad5e195'
$Manifest = '473b3f9a03d3297ea8c6eb01748ede179aa2d3dc70cdf07e66da4601cde3fb18'
$Whl = "$Root\dist\shahab_mcp_core-0.2.7.dev9-py3-none-any.whl"
$Base = "$Root\requirements-0.2.7.dev9.lock"
$Extra = "$Root\scripts\requirements-post-optional-v2.lock"
$Legacy = "$Root\scripts\requirements-post-legacy.lock"
$Formats = "$Root\scripts\requirements-post-formats.lock"
function Assert-Digest($File,$Pin) {
 if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $Pin) { throw 'Identity mismatch' }
}
function Invoke-Isolated {
 & $Python -I -B @args
 if ($LASTEXITCODE -ne 0) { throw 'Candidate blocked' }
}
Assert-Digest $Legacy '2dbf671514cd9cca8bd1ad1a931fab6423cfb84d4cd8ff579e69ce548dde4556'
Assert-Digest $Formats 'cc537c3f9a90ab296067c19a38646062dfc7b38ee13819ee4fd6d6bbd5287a8a'
Assert-Digest $Whl $Wheel
Assert-Digest $Base $Lock
Assert-Digest $Extra '3e4a11e35201f67d5867c695f2c68e3a44727bec5d69fc157bf86684e4b250e1'
Assert-Digest "$PSScriptRoot\..\wheel-0.2.7.dev9-manifest.json" $Manifest
if ($Action -eq 'install') {
 New-Item -ItemType Directory -Path $HomeDir | Out-Null
 & py -3.12 -m venv $HomeDir
 if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
 Invoke-Isolated -m pip install -r $Base -r $Extra -r $Legacy -r $Formats setuptools==84.2.1
 Invoke-Isolated -m pip install --no-index --no-deps $Whl
 Invoke-Isolated -m pip check
 $Action = 'preflight'
}
if ($Action -in 'draft','inspect','stage','check') {
 $Params = @($Action,$Source)
 if ($Action -in 'stage','draft') { $Params += @('--out',$OutDir) }
 Invoke-Isolated "$Root\scripts\post_owner.py" @Params
} else {
 $Params = @($Action,'--version','0.2.7.dev9','--wheel',$Wheel,'--manifest',$Manifest,'--lock',$Lock)
 if ($Action -ne 'preflight') {
  if (!$Source -or $Approval -cnotmatch '^[0-9a-f]{64}$') { throw 'Reviewed approval hash required' }
  if ($Action -eq 'live' -and !$SendOnce) { throw 'Separate consent required' }
  $Params += @('--bundle',$Source,'--approval-sha256',$Approval)
 }
 Invoke-Isolated "$Root\scripts\run_post_candidate.py" @Params
}
