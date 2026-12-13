$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Repo = Split-Path $Root -Parent
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$Plan = Get-Content -Raw -Encoding UTF8 (Join-Path $Root 'live.json') | ConvertFrom-Json
$Plan.core_wheel.path = Join-Path $Repo $Plan.core_wheel.path
$Wheel = Join-Path $Root 'dist\bank_tourism_mcp-0.1.1-py3-none-any.whl'
if ((Get-FileHash $Wheel).Hash -ne $Plan.bank_sha256 -or (Get-FileHash $Plan.core_wheel.path).Hash -ne $Plan.core_wheel.sha256) { throw 'Wheel digest mismatch' }
$Run = Join-Path $Root ('runs\' + [guid]::NewGuid().ToString())
$Config = Join-Path $Run 'config'
New-Item -ItemType Directory -Path $Config | Out-Null
$Plan.project_root = $Run
$Plan.profile_path = Join-Path $Config 'bank_profile.json'
$Plan.python = $Python
$Plan | Add-Member -NotePropertyName bank_wheel -NotePropertyValue $Wheel
$Plan | Add-Member -NotePropertyName bank_distribution -NotePropertyValue 'bank-tourism-mcp'
$Plan | Add-Member -NotePropertyName bank_version -NotePropertyValue '0.1.1'
$Plan | Add-Member -NotePropertyName run_id -NotePropertyValue (Split-Path $Run -Leaf)
$Plan | Add-Member -NotePropertyName mission_id -NotePropertyValue 'TASK-05A'
Copy-Item (Join-Path $Root 'config\bank_profile.json') $Plan.profile_path
if ((Get-Content -Raw -Encoding UTF8 $Plan.profile_path | ConvertFrom-Json).runtime.replay_directory) { throw 'Unexpected replay' }
$Draft = Join-Path $Run 'draft.json'
$Plan | ConvertTo-Json -Depth 40 | Set-Content -Encoding UTF8 $Draft
Write-Output $Run
