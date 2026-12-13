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


def main(*, authorization_provider=None):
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
    if not profile.profile.runtime.replay_directory:
        # A profile or CLI flag cannot grant a host-owned dispatch budget.
        from shahab_mcp_core.authorization import ReadAuthorizationProvider
        for name in ("reserve_dispatch", "record_response_bytes", "settle_dispatch"):
            method = getattr(authorization_provider, name, None)
            if not callable(method) or getattr(method, "__func__", None) is getattr(ReadAuthorizationProvider, name):
                parser.error("request_budget_authority_unavailable")
    adapter = BankAdapter(profile, authorization_provider=authorization_provider)
    run_stdio(profile, adapter, authorization_provider=authorization_provider)


if __name__ == "__main__":
    main()
