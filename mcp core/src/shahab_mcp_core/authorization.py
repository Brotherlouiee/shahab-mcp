"""Trusted, host-injected authorization for an explicitly selected source."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json


@dataclass(frozen=True)
class ReadAuthorization:
    """An authorization assertion returned by the embedding host, never MCP input."""

    bank_id: str
    session_id: str
    operation: str
    exact_url: str
    method: str
    authorization_ref: str
    expires_at_utc: str
    max_bytes: int
    request_body: bytes | None = None
    request_schema: dict | None = None
    request_body_sha256: str | None = None
    read_only_evidence_ref: str | None = None
    max_requests: int = 1
    repeat_safe: bool = False

    def valid_for(self, *, bank_id: str, session_id: str, operation: str, exact_url: str,
                  method: str = "GET",
                  now: datetime | None = None) -> bool:
        if (self.bank_id != bank_id or self.session_id != session_id or self.operation != operation
                or self.exact_url != exact_url or self.method != method or not self.authorization_ref.strip()
                or type(self.max_bytes) is not int or self.max_bytes < 1 or self.max_requests != 1):
            return False
        if method == "GET":
            if any(value is not None for value in (self.request_body,self.request_schema,self.request_body_sha256,self.read_only_evidence_ref)):
                return False
        elif method == "POST":
            if (not isinstance(self.request_body,bytes) or not 1 <= len(self.request_body) <= 65536
                    or not isinstance(self.request_schema,dict) or not self.read_only_evidence_ref
                    or not self.request_body_sha256 or sha256(self.request_body).hexdigest()!=self.request_body_sha256
                    or not isinstance(self.repeat_safe,bool)):
                return False
            try:
                payload=json.loads(self.request_body.decode("utf-8"))
            except (UnicodeError,ValueError):
                return False
            if not _matches_schema(payload,self.request_schema):
                return False
        else:
            return False
        try:
            expiry = datetime.fromisoformat(self.expires_at_utc.replace("Z", "+00:00"))
            current = now or datetime.now(timezone.utc)
            if expiry.tzinfo is None or current.tzinfo is None:
                return False
            return expiry > current
        except (TypeError, ValueError):
            return False


def _matches_schema(value, schema: dict) -> bool:
    """Validate the deliberately small host-approved JSON Schema subset."""
    if schema.get("type") != "object" or schema.get("additionalProperties") is not False:
        return False
    properties=schema.get("properties")
    required=schema.get("required",[])
    if not isinstance(properties,dict) or not isinstance(required,list) or not isinstance(value,dict):
        return False
    if any(name not in value for name in required) or set(value)-set(properties):
        return False
    for name,item in value.items():
        rule=properties[name]
        if not isinstance(rule,dict):return False
        expected=rule.get("type")
        if expected=="string":
            if not isinstance(item,str) or len(item)>int(rule.get("maxLength",4096)):return False
        elif expected=="integer":
            if isinstance(item,bool) or not isinstance(item,int):return False
            if item<int(rule.get("minimum",-2**63)) or item>int(rule.get("maximum",2**63-1)):return False
        elif expected=="boolean":
            if not isinstance(item,bool):return False
        else:return False
        if "enum" in rule and item not in rule["enum"]:return False
    return True


class ReadAuthorizationProvider:
    """Protocol-like base class; implementations belong to the trusted host."""

    def authorize_read(self, *, bank_id: str, session_id: str, operation: str,
                       exact_url: str, reference: dict) -> ReadAuthorization | None:
        raise NotImplementedError

    def authorize_redirect(self, *, bank_id: str, session_id: str, operation: str,
                           current_url: str, target_url: str, status_code: int,
                           method: str) -> bool:
        """Authorize one exact redirect hop; default is deny."""
        return False

    def reserve_dispatch(self, *, bank_id: str, operation: str, exact_url: str, method: str,
                         request_bytes: int, max_response_bytes: int, deadline_seconds: float):
        """Atomically reserve one dispatch and byte ceiling from the host's shared budget."""
        return None

    def record_response_bytes(self, reservation, count: int) -> bool:
        """Atomically account bytes for a live response; return false on quota breach."""
        return False

    def settle_dispatch(self, reservation, *, response_bytes: int, outcome: str) -> None:
        """Release unused reservation while retaining consumed request/byte counters."""
        return None

    def authorize_cache(self, *, bank_id: str, session_id: str, operation: str, method: str,
                        exact_url: str, request_sha256: str, source: dict) -> bool:
        """Independently authorize consumption of one in-memory cached artifact."""
        return False

    def authorize_replay(self, *, bank_id: str, session_id: str, operation: str, method: str,
                         request_sha256: str, artifact: dict) -> bool:
        """Independently authorize consumption of one disk replay artifact."""
        return False



def header_commitment(value):
    """Commit each physical field line in order without changing legacy scalar digests.

    Repeated lines use a domain-separated digest of their fixed-width ordered
    hashes. No raw fields, cookies or signer values cross the Host boundary.
    The leading NUL cannot occur in an approved HTTP field value.
    """
    if isinstance(value, str):
        return sha256(value.encode()).hexdigest()
    if not isinstance(value, (tuple, list)) or not value:
        raise ValueError("invalid_header_lines")
    digest = sha256(b"\0shahab-field-lines-v1\0")
    for line in value:
        digest.update(sha256(line.encode()).digest())
    return digest.hexdigest()


def wire_digest(method, url, mime, accept, body_hash, headers, scope):
    """Versioned wire identity. Never persist cookie values or transient fields."""
    parts = [2, method, url, mime, accept, body_hash, sorted(headers.items()), scope]
    return sha256(json.dumps(parts, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


class ReadFlowProvider(ReadAuthorizationProvider):
    """Trusted extension for host-bound read steps."""

    def open_flow(self, **selection):
        raise NotImplementedError

    def bind_step(self, **identity):
        raise NotImplementedError

    def close_flow(self, **selection):
        raise NotImplementedError

    def commit_read_checkpoint(self, **checkpoint):
        """Persist one Host-owned page boundary; implementations default to denial."""
        return False


def provider_headers(kind):
    """Names only. The optional trusted provider never obtains credentials from MCP."""
    if isinstance(kind, dict):
        if kind.get("kind")=="HMAC":
            # Exact, owner-pinned opaque authentication fields. The trusted
            # signer, not the profile or MCP agent, computes their values.
            # Preserve the existing transport/control field boundary.
            import re
            from .read_plan import _RESERVED
            auth_fields={"authorization","x-api-key","api-key","date","digest","content-digest","signature","signature-input"}
            names=kind.get("headers")
            if (set(kind)!={"kind","headers"} or type(names) is not list or not names or
                    not all(type(name) is str and re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+",name)
                            and name.lower() not in (_RESERVED-auth_fields)
                            and not name.lower().startswith(("proxy-","sec-","x-forwarded-","grpc-","connect-","trailer-connect-")) for name in names)
                    or len({name.lower() for name in names})!=len(names)):
                raise ValueError("invalid_provider_fields")
            return tuple(names)
        from .read_signing import validate_spec
        validate_spec(kind)
        return ("Signature-Input", "Signature", "Content-Digest")
    return {"Basic":("Authorization",),"Digest":("Authorization",),"Bearer":("Authorization",),
            "API-Key":("X-API-Key",),"HMAC":("Authorization",),
            "Message-Signature":("Signature-Input","Signature")}[kind]
