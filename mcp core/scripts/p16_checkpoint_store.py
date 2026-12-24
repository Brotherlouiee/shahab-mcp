"""Private PostgreSQL checkpoint adapter for the independent P16 Host candidate.

No database is discovered from ambient Backend settings. The caller supplies an
explicit independently provisioned engine and expected target identity. It owns
key material; only ciphertext and integrity metadata reach this single table.
This module is not installed into the currently active product runtime.
"""
from __future__ import annotations

import json
import math
import re
import time
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import (Boolean, Column, Float, LargeBinary, MetaData, String,
                        Table, insert, select, text, update)
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.pool import NullPool

from shahab_mcp_core.read_checkpoint import digest


class CheckpointDenied(RuntimeError):
    """No authorization or storage invariant was established."""


metadata = MetaData()
checkpoints = Table(
    "p16_read_checkpoint", metadata,
    Column("context_key", String(64), primary_key=True),
    Column("digest", String(64), nullable=False),
    Column("payload", LargeBinary, nullable=True),
    Column("expires", Float, nullable=False),
    Column("consumed", Boolean, nullable=False),
)


def _require(condition: Any) -> None:
    if not condition:
        raise CheckpointDenied("checkpoint_store_denied")


def _hex64(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


class CheckpointStore:
    def __init__(self, engine: Engine, *, database: str, marker: str,
                 port: int, data_directory: str, encryption_key: bytes):
        # Explicit target parameters are a deployment/test precondition, not a
        # discovery/fallback mechanism. Never create an engine from ambient env.
        _require(isinstance(engine.pool, NullPool) and engine.dialect.name == "postgresql" and engine.url.database == database
                 and engine.url.host == "127.0.0.1" and engine.url.port == port
                 and bool(marker) and bool(data_directory))
        self.engine = engine
        self.identity = (database, marker, port, data_directory)
        self.cipher = Fernet(encryption_key)

    def _guard(self, conn: Connection) -> None:
        row = conn.execute(text("""SELECT current_database(),
            shobj_description(oid, 'pg_database'), inet_server_port(),
            current_setting('data_directory')
            FROM pg_database WHERE datname=current_database()""")).one()
        _require(tuple(row) == self.identity)

    def migrate(self) -> None:
        """Independent, limited P16 schema creation; never run unguarded DDL."""
        with self.engine.begin() as conn:
            self._guard(conn)
            metadata.create_all(conn)

    def acquire(self, key: str) -> "CheckpointLease":
        """The Host must first authenticate the context and explicitly admit work.

        A session-level PostgreSQL lock spans the run, releases on connection/
        process death, and never authorizes a network dispatch by itself.
        """
        _require(_hex64(key))
        conn = self.engine.connect()
        lock_id = int.from_bytes(bytes.fromhex(key[:16]), "big", signed=True)
        try:
            self._guard(conn)
            _require(conn.execute(text("SELECT pg_try_advisory_lock(:lock_id)"),
                                  {"lock_id": lock_id}).scalar_one() is True)
            conn.commit()
            return CheckpointLease(self, conn, key, lock_id)
        except BaseException:
            conn.close()
            raise


class CheckpointLease:
    def __init__(self, store: CheckpointStore, conn: Connection, key: str, lock_id: int):
        self.store, self.conn, self.key, self.lock_id = store, conn, key, lock_id
        self.closed = False

    def __enter__(self) -> "CheckpointLease":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _row(self):
        _require(not self.closed and not self.conn.invalidated)
        self.store._guard(self.conn)
        return self.conn.execute(select(checkpoints).where(
            checkpoints.c.context_key == self.key).with_for_update()).mappings().one_or_none()

    def read(self, *, now: float | None = None) -> dict | None:
        """Read only an active checkpoint protected by the live lease."""
        try:
            row = self._row()
            if row is None:
                return None
            _require(not row["consumed"] and (time.time() if now is None else now) < row["expires"])
            try:
                envelope = json.loads(self.store.cipher.decrypt(bytes(row["payload"])))
            except (InvalidToken, ValueError, TypeError) as error:
                raise CheckpointDenied("checkpoint_store_integrity") from error
            _require(envelope.get("digest") == row["digest"]
                     and digest(envelope.get("payload")) == row["digest"]
                     and envelope["payload"]["expires"] == row["expires"])
            return envelope
        finally:
            self.conn.rollback()

    def commit(self, consumed_digest: str | None, envelope: dict | None, *, now: float | None = None) -> None:
        """Atomic compare-and-swap at the committed page boundary.

        Deletion is a consumed tombstone rather than permission to replay; its
        original expiry is preserved. The Host is responsible for validation of
        semantic context, sources and fresh authority before calling this port.
        """
        now = time.time() if now is None else now
        try:
            row = self._row()
            _require((row is None and consumed_digest is None) or
                     (row is not None and not row["consumed"]
                      and now < row["expires"] and row["digest"] == consumed_digest))
            if envelope is None:
                _require(row is not None and consumed_digest is not None)
                self.conn.execute(update(checkpoints).where(checkpoints.c.context_key == self.key)
                                  .values(payload=None, consumed=True))
            else:
                _require(type(envelope) is dict and set(envelope) == {"digest", "payload"})
                payload = envelope["payload"]
                _require(type(payload) is dict and _hex64(envelope["digest"])
                         and digest(payload) == envelope["digest"])
                expires = payload.get("expires")
                _require(type(expires) in (int, float) and math.isfinite(expires) and now < expires
                         and (row is None or expires <= row["expires"]))
                encoded = json.dumps(envelope, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")
                values = dict(digest=envelope["digest"], payload=self.store.cipher.encrypt(encoded),
                              expires=expires, consumed=False)
                if row is None:
                    self.conn.execute(insert(checkpoints).values(context_key=self.key, **values))
                else:
                    self.conn.execute(update(checkpoints).where(checkpoints.c.context_key == self.key)
                                      .values(**values))
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        try:
            self.conn.rollback()
            if not self.conn.invalidated:
                self.conn.execute(text("SELECT pg_advisory_unlock(:lock_id)"), {"lock_id": self.lock_id})
                self.conn.commit()
        finally:
            self.conn.close()
