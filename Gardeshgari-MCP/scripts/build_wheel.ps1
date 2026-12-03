$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Py = if ($env:PYTHON) { $env:PYTHON } else { Join-Path $Root '.venv\Scripts\python.exe' }
if (-not (Test-Path $Py)) { throw "Python not found: $Py. Run setup.ps1 or set PYTHON." }
$env:SOURCE_DATE_EPOCH = if ($env:SOURCE_DATE_EPOCH) { $env:SOURCE_DATE_EPOCH } else { '1767225600' }
& $Py -c 'import setuptools; assert setuptools.__version__ == "84.2.1", "run setup.ps1 for the locked build backend"'
& $Py -m pip wheel --no-deps --no-build-isolation --wheel-dir (Join-Path $Root 'dist') $Root
