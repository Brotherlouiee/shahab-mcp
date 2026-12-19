"""ABRI discovery or transport-only probe on loopback HTTP, with no bank access."""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import sys
import time
from urllib.parse import quote_plus, urlsplit

import httpx
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from pydantic import AnyHttpUrl, TypeAdapter

sys.path.insert(0, str(Path(__file__).resolve().parent))

from authorized_agent_mcp import AgentBinding, build_abri_transport_probe, build_authorized_agent_server
from authorized_live_read_host import AuthorizedLiveReadHost, ReadScope

SCOPE = "abri:discover"
BANK = "tourism"
_url = TypeAdapter(AnyHttpUrl, config={"url_preserve_empty_path": True})


def https_url(value: str) -> str:
    parsed = _url.validate_python(value)
    url = urlsplit(value)
    if parsed.scheme != "https" or not parsed.host or url.username is not None or (
        url.password is not None or url.fragment or url.query or str(parsed) != value
    ):
        raise ValueError("canonical HTTPS URL required")
    return value


@dataclass(frozen=True)
class DiscoveryConfig:
    issuer: str
    resource: str
    introspection_url: str
    introspection_id: str = field(repr=False)
    introspection_secret: str = field(repr=False)
    expected_subject: str = field(repr=False)
    expected_client: str = field(repr=False)

    def __post_init__(self):
        for value in (self.issuer, self.resource, self.introspection_url):
            https_url(value)
        if urlsplit(self.resource).path != "/mcp":
            raise ValueError("ABRI resource path must be /mcp")
        for value in (
            self.introspection_id, self.introspection_secret,
            self.expected_subject, self.expected_client,
        ):
            if not isinstance(value, str) or not 1 <= len(value) <= 1024 or any(
                ord(ch) < 33 or ord(ch) == 127 for ch in value
            ):
                raise ValueError("invalid discovery configuration")

    @classmethod
    def from_env(cls):
        return cls(*(os.environ[f"ABRI_{key}"] for key in (
            "ISSUER", "RESOURCE", "INTROSPECTION_URL", "INTROSPECTION_ID",
            "INTROSPECTION_SECRET", "EXPECTED_SUBJECT", "EXPECTED_CLIENT",
        )))


class ABRITokenVerifier:
    """Verify on every incoming MCP HTTP request at the configured authority."""

    def __init__(self, config: DiscoveryConfig, transport=None, *, required_scope=SCOPE, require_jti=False):
        self.config = config
        self.transport = transport
        self.required_scope = required_scope
        self.require_jti = require_jti

    async def verify_token(self, token: str) -> AccessToken | None:
        c = self.config
        if not token or len(token) > 16000:
            return None
        try:
            async with asyncio.timeout(7), httpx.AsyncClient(
                timeout=5.0, follow_redirects=False, trust_env=False, transport=self.transport,
                auth=httpx.BasicAuth(quote_plus(c.introspection_id), quote_plus(c.introspection_secret)),
            ) as client:
                async with client.stream(
                    "POST", c.introspection_url, data={"token": token, "token_type_hint": "access_token"},
                    headers={"Accept": "application/json", "Accept-Encoding": "identity"},
                ) as response:
                    response.raise_for_status()
                    if response.headers.get("content-encoding", "identity").lower() != "identity":
                        return None
                    payload = bytearray()
                    async for piece in response.aiter_bytes(chunk_size=4096):
                        if len(payload) + len(piece) > 32768:
                            return None
                        payload.extend(piece)
            doc = json.loads(payload)
        except (httpx.HTTPError, ValueError, TimeoutError, RecursionError):
            return None
        if not isinstance(doc, dict):
            return None
        aud = doc.get("aud")
        scopes = doc.get("scope")
        expires = doc.get("exp")
        jti = doc.get("jti")
        if (
            doc.get("active") is not True
            or doc.get("iss") != c.issuer
            or doc.get("sub") != c.expected_subject
            or doc.get("client_id") != c.expected_client
            or not (aud == c.resource or isinstance(aud, list) and c.resource in aud)
            or not isinstance(scopes, str) or self.required_scope not in scopes.split()
            or self.require_jti and (not isinstance(jti, str) or not 1 <= len(jti) <= 512)
            or type(expires) is not int or expires <= time.time()
        ):
            return None
        return AccessToken(
            token=token, client_id=c.expected_client, scopes=scopes.split(),
            expires_at=expires, resource=c.resource, subject=c.expected_subject,
            claims={"iss": c.issuer, **({"jti": jti} if self.require_jti else {})},
        )


def discovery_server(config: DiscoveryConfig, *, transport=None):
    async def binding():
        token = get_access_token()
        if token is None or token.subject != config.expected_subject or (
            token.client_id != config.expected_client
        ):
            return None
        principal = json.dumps([config.issuer, token.subject, token.client_id], separators=(",", ":"))
        # This context cannot acquire or reuse a read lease. A live-read host
        # must independently bind per-retrieval context and approved grants.
        return AgentBinding(ReadScope(principal, "discovery-only"), BANK)

    async def no_grant(*_):
        return None

    auth = AuthSettings.model_validate({
        "issuer_url": config.issuer, "resource_server_url": config.resource,
        "required_scopes": [SCOPE], "validate_token_resource": True,
    })
    return build_authorized_agent_server(
        AuthorizedLiveReadHost(bank=BANK, resolve_grant=no_grant),
        resolve_binding=binding, auth=auth, token_verifier=ABRITokenVerifier(config, transport),
        discovery_only=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18083)
    parser.add_argument("--transport-probe-only", action="store_true",
                        help="Return a static connection marker; no identity or bank tools.")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be 1024 to 65535")
    if args.transport_probe_only:
        server = build_abri_transport_probe()
    else:
        try:
            config = DiscoveryConfig.from_env()
        except KeyError as exc:
            parser.error(f"missing required environment variable: {exc.args[0]}")
        except ValueError:
            parser.error("invalid ABRI discovery configuration")
        server = discovery_server(config)
    server.run(
        transport="streamable-http", host="127.0.0.1", port=args.port,
        streamable_http_path="/mcp", stateless_http=True, json_response=True,
        max_request_body_size=65536,
    )


if __name__ == "__main__":
    main()
