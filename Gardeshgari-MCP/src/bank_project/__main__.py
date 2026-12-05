"""Start the installed bank package with an external bank-owned Profile."""
from __future__ import annotations
import argparse
import os
from pathlib import Path


def resolve_profile_path(value: str | None = None) -> Path:
    path = Path(value or os.environ.get("SHAHAB_BANK_PROFILE") or Path.cwd() / "config" / "bank_profile.json").expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Bank Profile not found: {path}; provide --profile or SHAHAB_BANK_PROFILE")
    return path


def main():
    parser = argparse.ArgumentParser(description="Public read-only bank MCP")
    parser.add_argument("--profile", help="External bank Profile path (default: SHAHAB_BANK_PROFILE or ./config/bank_profile.json)")
    args = parser.parse_args()
    try:
        path = resolve_profile_path(args.profile)
    except FileNotFoundError as exc:
        parser.error(str(exc))
    from shahab_mcp_core.profile import load_profile
    from shahab_mcp_core.server import run_stdio
    from .adapter import BankAdapter
    profile = load_profile(path)
    run_stdio(profile, BankAdapter(profile))


if __name__ == "__main__":
    main()

