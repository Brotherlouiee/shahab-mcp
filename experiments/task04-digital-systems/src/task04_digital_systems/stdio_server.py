"""Minimal stdio entrypoint for an explicitly authorized replay/live profile."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient

from .mcp_adapter import AuthorizedDiscoveryAdapter, build_experimental_server
from .pipeline import BankSources, ExplicitAuthorization


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--authorization-file", required=True, type=Path)
    args = parser.parse_args(argv)
    profile = load_profile(args.profile)
    records = json.loads(args.authorization_file.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise SystemExit("authorization_file_must_be_array")
    authorizations = {}
    for row in records:
        auth = ExplicitAuthorization(**row)
        if auth.bank_id != profile.profile.bank_id or auth.exact_url in authorizations:
            raise SystemExit("authorization_bank_mismatch_or_duplicate_url")
        authorizations[auth.exact_url] = auth
    config = BankSources(profile.profile.bank_id, frozenset(profile.profile.official_domains),
                         tuple(profile.profile.source_routes.get("digital_systems", ())))
    client = SourceClient(profile)
    adapter = AuthorizedDiscoveryAdapter(config, client, authorizations)
    try:
        build_experimental_server(profile, adapter).run(transport="stdio")
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
