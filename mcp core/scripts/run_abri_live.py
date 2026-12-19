"""Authenticated ABRI live GET composition for reviewed Tourism and Saman sessions.

The launcher verifies the pre-approved bundle; this process cannot issue grants.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.settings import AuthSettings

sys.path.insert(0, str(Path(__file__).resolve().parent))
import unified_local_runtime as launcher
from authorized_agent_mcp import AgentBinding, build_authorized_agent_server
from authorized_live_read_host import AuthorizedLiveReadHost, ReadScope, ReviewedGrant
from run_abri_discovery import ABRITokenVerifier, DiscoveryConfig

BANKS = ("saman", "tourism")
LIVE_SCOPE = "abri:read"
PIN = re.compile(r"[a-f0-9]{64}")


def principal(config: DiscoveryConfig) -> str:
    return json.dumps([config.issuer, config.expected_subject, config.expected_client], separators=(",", ":"))


class ReviewedRegistry:
    """Load an operator-pinned registry of only preexisting, privately reviewed bundles."""

    def __init__(self, path: Path, sha: str, config: DiscoveryConfig):
        if not path.is_absolute() or path.resolve(strict=True) != path or not path.is_file() or not PIN.fullmatch(sha):
            raise ValueError("absolute verified registry required")
        self.path, self.sha, self.config = path, sha, config
        self.entries()

    def entries(self):
        if self.path.is_symlink() or self.path.resolve(strict=True) != self.path:
            raise ValueError("registry changed")
        with self.path.open("rb") as f:
            raw = f.read(65537)
        if len(raw) > 65536 or hashlib.sha256(raw).hexdigest() != self.sha:
            raise ValueError("registry pin mismatch")

        def unique(pairs):
            obj = {}
            for k, v in pairs:
                if k in obj:
                    raise ValueError("duplicate key")
                obj[k] = v
            return obj

        doc = json.loads(raw, object_pairs_hook=unique)
        if not isinstance(doc, dict) or set(doc) != {"version", "issuer", "subject", "client_id", "banks"} or (
            type(doc["version"]) is not int or doc["version"] != 1
            or (doc["issuer"], doc["subject"], doc["client_id"]) != (
                self.config.issuer, self.config.expected_subject, self.config.expected_client)
            or not isinstance(doc["banks"], dict) or set(doc["banks"]) != set(BANKS)
        ):
            raise ValueError("invalid operator registry")
        out = {}
        for bank, entry in doc["banks"].items():
            if not isinstance(entry, dict) or set(entry) != {"context", "bundle", "approval_sha256"}:
                raise ValueError("invalid grant entry")
            jti, folder, pin = entry["context"], entry["bundle"], entry["approval_sha256"]
            if not isinstance(jti, str) or not 1 <= len(jti) <= 512 or (
                not isinstance(folder, str) or not isinstance(pin, str) or not PIN.fullmatch(pin)
            ):
                raise ValueError("invalid reviewed reference")
            launcher.identifier(folder)
            bundle = launcher.safe_bundle(self.path.parent, folder)
            if bundle.is_symlink() or bundle.resolve(strict=True) != bundle or not bundle.is_dir():
                raise ValueError("reviewed private bundle required")
            out[bank] = ReviewedGrant(ReadScope(principal(self.config), jti), bank, bundle, pin)
        if out["saman"].bundle == out["tourism"].bundle:
            raise ValueError("independent bank bundles required")
        return out

    async def resolve(self, scope: ReadScope, bank: str, tool: str):
        try:
            grant = self.entries().get(bank)
        except (OSError, ValueError, RecursionError):
            return None
        return grant if grant and grant.scope == scope and tool in launcher.SPECS else None


def live_server(config: DiscoveryConfig, registry: ReviewedRegistry):
    # Refuse startup while either preapproved bank scope is unavailable. Reuse
    # precisely the same verifier the existing launcher calls before dispatch.
    for bank, grant in registry.entries().items():
        _, _, loaded, _ = launcher.get.reviewed_session(grant.bundle, grant.approval_sha256)
        if loaded.profile.bank_id != bank or launcher.spent(grant.bundle):
            raise ValueError("bank approval not available")

    async def resolve_binding(bank: str):
        token = get_access_token()
        if token is None or bank not in BANKS or token.subject != config.expected_subject or (
            token.client_id != config.expected_client or LIVE_SCOPE not in token.scopes
        ):
            return None
        claims = token.claims or {}
        jti = claims.get("jti")
        if claims.get("iss") != config.issuer or not isinstance(jti, str) or not jti:
            return None
        return AgentBinding(ReadScope(principal(config), jti), bank)

    auth = AuthSettings.model_validate({
        "issuer_url": config.issuer, "resource_server_url": config.resource,
        "required_scopes": [LIVE_SCOPE], "validate_token_resource": True,
    })
    return build_authorized_agent_server(
        {bank: AuthorizedLiveReadHost(bank=bank, resolve_grant=registry.resolve) for bank in BANKS},
        resolve_bank_binding=resolve_binding, auth=auth,
        token_verifier=ABRITokenVerifier(config, required_scope=LIVE_SCOPE, require_jti=True),
        seconds=120,
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=18083)
    args = p.parse_args()
    if not 1024 <= args.port <= 65535:
        p.error("port must be 1024 to 65535")
    try:
        config = DiscoveryConfig.from_env()
        registry = ReviewedRegistry(Path(os.environ["ABRI_REVIEWED_REGISTRY"]),
                                    os.environ["ABRI_REVIEWED_REGISTRY_SHA256"], config)
        server = live_server(config, registry)
    except KeyError as exc:
        p.error(f"missing required environment variable: {exc.args[0]}")
    except (OSError, ValueError, RecursionError):
        p.error("invalid configuration, or independently reviewed bank scope unavailable")
    server.run(transport="streamable-http", host="127.0.0.1", port=args.port,
               streamable_http_path="/mcp", stateless_http=True, json_response=True,
               max_request_body_size=65536)


if __name__ == "__main__":
    main()
