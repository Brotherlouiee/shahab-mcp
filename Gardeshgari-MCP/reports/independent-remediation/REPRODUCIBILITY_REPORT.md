# Reproducibility report

## Environment and dependencies

- Python: 3.12.16 on Linux x86_64; `pip 26.2.2`.
- Fresh isolated project `.venv` created with `scripts/setup.sh`; no previous owner environment or `.pth` reference was used.
- Core Wheel `mcp core/dist/shahab_mcp_core-0.2.4-py3-none-any.whl`: SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`.
- Core installed with `--no-deps` after exact pinned lock dependencies; Tourism package installed with `--no-deps` to avoid changing resolver-selected pins.
- Project import resolved to `.venv/lib/python3.12/site-packages/bank_project/__init__.py`; Core import to `.venv/lib/python3.12/site-packages/shahab_mcp_core/__init__.py`. Metadata versions: Tourism `0.1.0`, Core `0.2.4`.
- `pip check`: `No broken requirements found.`
- Tourism lock is based on Core's exact dependency pins; Windows-only `pywin32==312` uses the same version with a platform marker. Project lock pins the exact build backend `setuptools==84.2.1`; build script rejects a different installed version. `pyproject.toml` retains its existing `setuptools>=68` compatibility declaration.

## Package and paths

- `scripts/setup.sh` and `scripts/setup.ps1` create an isolated `.venv`, install the lock, install the external Core wheel, install Tourism, then run `pip check`.
- The Core wheel location is configurable via `SHAHAB_CORE_WHEEL`; defaults are relative to the monorepo. No absolute owner/device path or `.pth` file is referenced.
- `scripts/build_wheel.sh` (Linux/macOS) and `scripts/build_wheel.ps1` (Windows) build using the exact locked setuptools and fixed `SOURCE_DATE_EPOCH`; `scripts/build_wheel.sh` built `bank_tourism_mcp-0.1.0-py3-none-any.whl` (2,307 bytes), SHA-256 `be0429b5917a10f303b80036114368e7deb0662f238bdf49f8dd6e043095608f`. The candidate artifact is committed under `artifacts/`; it is not an operational release.
- Two consecutive `scripts/build_wheel.sh` runs with the fixed `SOURCE_DATE_EPOCH` produced byte-identical wheels (`cmp` passed).
- `PROJECT_FILE_MANIFEST.json` records path, size and SHA-256 for project deliverables; regenerate with `python scripts/create_manifest.py`.

## Limits

Install/build/import/MCP local stdio were exercised on Linux/Python 3.12 only. Windows setup script was reviewed but not executed. No live Tourism request was made. This verifies development packaging and offline execution, not live service behavior or final bank acceptance.
