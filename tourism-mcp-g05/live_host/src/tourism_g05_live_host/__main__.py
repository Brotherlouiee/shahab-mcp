"""Run the unchanged Tourism MCP with a local, bounded host budget authority.

The host policy file is supplied through SHAHAB_TOURISM_HOST_POLICY. The host
provider is intentionally separate from Core and the bank adapter.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

BANK_ID = "tourism"
ALLOWED_HOSTS = frozenset({"www.tourismbank.ir"})
MAX_DISPATCHES = 200
MAX_TOTAL_RESPONSE_BYTES = 64 * 1024 * 1024
MAX_RESPONSE_BYTES_PER_DISPATCH = 4_000_000
MAX_RUNTIME_SECONDS = 660.0
REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})


def _utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("host_policy_expiry_must_be_timezone_aware")
    return parsed.astimezone(timezone.utc)


def _safe_https_url(value: str) -> bool:
    try:
        p = urlsplit(value)
        return (
            p.scheme == "https"
            and p.hostname in ALLOWED_HOSTS
            and p.username is None
            and p.password is None
            and p.port in (None, 443)
            and not p.fragment
        )
    except (TypeError, ValueError):
        return False


@dataclass
class _Reservation:
    token: str
    ceiling: int
    reserved_remaining: int
    bytes_received: int = 0


class TourismHostAuthority:
    """Atomic, process-shared request and response-byte budget for one run."""

    def __init__(self, policy_path: Path):
        if not policy_path.is_absolute() or not policy_path.is_file():
            raise ValueError("host_policy_file_missing_or_not_absolute")
        policy = json.loads(policy_path.read_text(encoding="utf-8-sig"))
        reference = policy.get("authorization_ref")
        expiry = policy.get("expires_at_utc")
        log_path_value = policy.get("audit_log_path")
        if not isinstance(reference, str) or not reference.strip() or len(reference) > 240:
            raise ValueError("host_policy_authorization_ref_required")
        if not isinstance(expiry, str) or _utc(expiry) <= datetime.now(timezone.utc):
            raise ValueError("host_policy_expired")
        if not isinstance(log_path_value, str):
            raise ValueError("host_policy_audit_log_required")
        self.authorization_ref = reference.strip()
        self.expires_at = _utc(expiry)
        self.log_path = Path(log_path_value)
        if not self.log_path.is_absolute():
            raise ValueError("host_policy_audit_log_must_be_absolute")
        self.started = time.monotonic()
        self.lock = threading.RLock()
        self.dispatches = 0
        self.bytes_used = 0
        self.bytes_reserved = 0
        self.active: dict[str, _Reservation] = {}

    def _live(self) -> bool:
        return (
            datetime.now(timezone.utc) < self.expires_at
            and time.monotonic() - self.started < MAX_RUNTIME_SECONDS
        )

    def _log(self, event: dict) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "at_utc": datetime.now(timezone.utc).isoformat(),
            "authorization_ref": self.authorization_ref,
            **event,
        }
        with self.log_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    def reserve_dispatch(
        self, *, bank_id: str, operation: str, exact_url: str, method: str,
        request_bytes: int, max_response_bytes: int, deadline_seconds: float,
    ):
        with self.lock:
            if (
                bank_id != BANK_ID
                or method != "GET"
                or request_bytes != 0
                or not isinstance(operation, str)
                or not operation
                or not _safe_https_url(exact_url)
                or not self._live()
                or deadline_seconds <= 0
                or self.dispatches >= MAX_DISPATCHES
                or not 1 <= max_response_bytes <= MAX_RESPONSE_BYTES_PER_DISPATCH
                or self.bytes_used + self.bytes_reserved + max_response_bytes > MAX_TOTAL_RESPONSE_BYTES
            ):
                self._log({
                    "event": "dispatch_denied",
                    "bank_id": bank_id,
                    "operation": str(operation)[:100],
                    "host": urlsplit(exact_url).hostname if isinstance(exact_url, str) else None,
                    "reason": "host_policy_or_budget",
                    "dispatches": self.dispatches,
                    "bytes_used": self.bytes_used,
                })
                return None
            token = uuid4().hex
            reservation = _Reservation(token, max_response_bytes, max_response_bytes)
            self.active[token] = reservation
            self.dispatches += 1
            self.bytes_reserved += max_response_bytes
            self._log({
                "event": "dispatch_reserved",
                "reservation": token,
                "bank_id": bank_id,
                "operation": operation,
                "host": urlsplit(exact_url).hostname,
                "response_ceiling": max_response_bytes,
                "dispatches": self.dispatches,
            })
            return reservation

    def record_response_bytes(self, reservation, count: int) -> bool:
        with self.lock:
            if not isinstance(reservation, _Reservation) or type(count) is not int or count < 0:
                return False
            active = self.active.get(reservation.token)
            if active is not reservation or not self._live():
                return False
            if count > active.reserved_remaining:
                return False
            if self.bytes_used + self.bytes_reserved > MAX_TOTAL_RESPONSE_BYTES:
                return False
            active.reserved_remaining -= count
            active.bytes_received += count
            self.bytes_reserved -= count
            self.bytes_used += count
            return True

    def settle_dispatch(self, reservation, *, response_bytes: int, outcome: str) -> None:
        with self.lock:
            if not isinstance(reservation, _Reservation):
                return
            active = self.active.pop(reservation.token, None)
            if active is None:
                return
            self.bytes_reserved -= active.reserved_remaining
            self._log({
                "event": "dispatch_settled",
                "reservation": reservation.token,
                "response_bytes": active.bytes_received,
                "reported_response_bytes": response_bytes,
                "outcome": str(outcome)[:80],
                "dispatches": self.dispatches,
                "bytes_used": self.bytes_used,
            })

    def authorize_redirect(
        self, *, bank_id: str, session_id: str, operation: str,
        current_url: str, target_url: str, status_code: int, method: str,
    ) -> bool:
        del session_id, operation
        with self.lock:
            return (
                bank_id == BANK_ID
                and method == "GET"
                and status_code in REDIRECT_CODES
                and _safe_https_url(current_url)
                and _safe_https_url(target_url)
                and self._live()
            )

    def authorize_cache(self, **kwargs) -> bool:
        del kwargs
        return False

    def authorize_replay(self, **kwargs) -> bool:
        del kwargs
        return False


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Tourism live MCP host wrapper")
    parser.add_argument("--profile", required=True)
    args = parser.parse_args()
    policy_value = os.environ.get("SHAHAB_TOURISM_HOST_POLICY")
    if not policy_value:
        parser.error("trusted_host_policy_required")
    try:
        authority = TourismHostAuthority(Path(policy_value).expanduser().resolve())
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.error(f"host_policy_invalid:{type(exc).__name__}")
    from bank_project.__main__ import main as bank_main

    sys.argv = ["bank_project", "--profile", args.profile]
    bank_main(authorization_provider=authority)


if __name__ == "__main__":
    main()
