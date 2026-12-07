"""Trusted, host-injected authorization for an explicitly selected source."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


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

    def valid_for(self, *, bank_id: str, session_id: str, operation: str, exact_url: str,
                  now: datetime | None = None) -> bool:
        if (self.bank_id != bank_id or self.session_id != session_id or self.operation != operation
                or self.exact_url != exact_url or self.method != "GET" or not self.authorization_ref.strip()
                or not 1 <= self.max_bytes <= 20_000_000):
            return False
        try:
            expiry = datetime.fromisoformat(self.expires_at_utc.replace("Z", "+00:00"))
            current = now or datetime.now(timezone.utc)
            if expiry.tzinfo is None or current.tzinfo is None:
                return False
            return expiry > current
        except (TypeError, ValueError):
            return False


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

