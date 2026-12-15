param(
 [Parameter(Mandatory)][ValidateSet("install","preflight","draft","inspect","stage","check","ready","live")] [string]$Action,
 [string]$Source, [string]$OutDir, [string]$Approval, [switch]$SendOnce
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$HomeDir = 'E:\SHAHAB-MCP\G05-POST-LIVE-dev11'
$Python = "$HomeDir\Scripts\python.exe"
$Wheel = '0a0a22c2245f9d49e8cf8a0b6ea7ccde53538cae2912b15a9b75b422a2c328f4'
$Lock = 'c32d4af0a46835ae7fcd89a9ccdea64ae5d11747e946720555b5d8b472219011'
$Manifest = '77022f78cf4cdf4e5ee83a5061de385395f3661298768fafeca1a39ae9559be6'
$Whl = "$Root\dist\shahab_mcp_core-0.2.7.dev11-py3-none-any.whl"
$Base = "$Root\requirements-0.2.7.dev11.lock"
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
Assert-Digest "$PSScriptRoot\..\wheel-0.2.7.dev11-manifest.json" $Manifest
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
 $Params = @($Action,'--version','0.2.7.dev11','--wheel',$Wheel,'--manifest',$Manifest,'--lock',$Lock)
 if ($Action -ne 'preflight') {
  if (!$Source -or $Approval -cnotmatch '^[0-9a-f]{64}$') { throw 'Reviewed approval hash required' }
  if ($Action -eq 'live' -and !$SendOnce) { throw 'Separate consent required' }
  $Params += @('--bundle',$Source,'--approval-sha256',$Approval)
 }
 Invoke-Isolated "$Root\scripts\run_post_candidate.py" @Params
}
