#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python}"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1767225600}"
"$PY" -c 'import setuptools; assert setuptools.__version__ == "84.2.1", "run scripts/setup.sh for the locked build backend"'
"$PY" -m pip wheel --no-deps --no-build-isolation --wheel-dir "$ROOT/dist" "$ROOT"
