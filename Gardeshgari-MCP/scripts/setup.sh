#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CORE_WHEEL="${SHAHAB_CORE_WHEEL:-$ROOT/../mcp core/dist/shahab_mcp_core-0.2.4-py3-none-any.whl}"
if [[ ! -f "$CORE_WHEEL" ]]; then
  echo "Core v0.2.4 wheel not found: $CORE_WHEEL" >&2
  echo "Set SHAHAB_CORE_WHEEL to the approved wheel path." >&2
  exit 2
fi
python -m venv "$ROOT/.venv"
PY="$ROOT/.venv/bin/python"
"$PY" -m pip install -r "$ROOT/requirements.lock"
"$PY" -m pip install --no-deps "$CORE_WHEEL"
"$PY" -m pip install --no-deps --no-build-isolation "$ROOT"
"$PY" -m pip check
