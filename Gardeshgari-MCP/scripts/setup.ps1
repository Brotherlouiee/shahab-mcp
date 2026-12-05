$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$CoreWheel = if ($env:SHAHAB_CORE_WHEEL) { $env:SHAHAB_CORE_WHEEL } else { Join-Path $Root '..\mcp core\dist\shahab_mcp_core-0.2.4-py3-none-any.whl' }
if (-not (Test-Path $CoreWheel)) { throw "Core v0.2.4 wheel not found: $CoreWheel. Set SHAHAB_CORE_WHEEL." }
$Venv = Join-Path $Root '.venv'
python -m venv $Venv
$Py = Join-Path $Venv 'Scripts\python.exe'
& $Py -m pip install -r (Join-Path $Root 'requirements.lock')
& $Py -m pip install --no-deps $CoreWheel
& $Py -m pip install --no-deps --no-build-isolation $Root
& $Py -m pip check
