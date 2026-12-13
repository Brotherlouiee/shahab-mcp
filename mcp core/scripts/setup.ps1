$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
python -m venv (Join-Path $root '.venv')
$py = Join-Path $root '.venv\Scripts\python.exe'
& $py -m pip install -r (Join-Path $root 'requirements-0.2.6.lock')
& $py -m pip install -e $root
