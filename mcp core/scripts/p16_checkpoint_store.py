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


def _validate_accounting(accounting):
    fields={"requests", "bytes", "request_limit", "byte_limit"}
    wire={"outbound", "raw", "streams", "outbound_limit", "raw_limit", "streams_limit"}
    _require(type(accounting) is dict and set(accounting) in (fields,fields|wire)
             and all(type(v) is int and v>=0 for v in accounting.values())
             and accounting["requests"]<=accounting["request_limit"] and accounting["bytes"]<=accounting["byte_limit"])
    if wire <= accounting.keys():_require(all(accounting[k]<=accounting[k+"_limit"] for k in ("outbound","raw","streams")))


def _validate_native(accounting):
    fields={"policy_sha256","backend","codec_input","codec_output","codec_input_limit","codec_output_limit",
            "managed_peak","managed_limit","native_peak","native_limit","generations","complete"}
    _require(type(accounting) is dict and set(accounting)==fields and _hex64(accounting["policy_sha256"])
             and accounting["backend"] in ("windows_job_commit","linux_cgroup_v2") and type(accounting["complete"]) is bool)
    numeric=fields-{"policy_sha256","backend","complete","native_peak"}
    _require(all(type(accounting[k]) is int and accounting[k]>=0 for k in numeric)
             and accounting["native_limit"]>0 and (accounting["native_peak"] is None or
                type(accounting["native_peak"]) is int and accounting["native_peak"]>=0)
             and accounting["codec_input"]<=accounting["codec_input_limit"] and accounting["codec_output"]<=accounting["codec_output_limit"]
             and accounting["managed_peak"]<=accounting["managed_limit"])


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

    def _decode(self, row) -> dict:
        try:
            record = json.loads(self.store.cipher.decrypt(bytes(row["payload"])))
        except (InvalidToken, ValueError, TypeError) as error:
            raise CheckpointDenied("checkpoint_store_integrity") from error
        # Stage-2 isolated store checkpoint format is still readable. Host
        # resume additionally requires an independently persisted accounting record.
        if set(record) == {"digest", "payload"}:
            record = dict(envelope=record, accounting=None, pending=False)
        fields={"envelope", "accounting", "pending"}
        _require(fields<=set(record)<=fields|{"pending_accounting","native_accounting"} and type(record["pending"]) is bool)
        if "native_accounting" in record:_validate_native(record["native_accounting"])
        if "pending_accounting" in record:
            pending=record["pending_accounting"]
            _require(record["pending"] and type(pending) is dict and set(pending)=={"charges","kind"}
                     and pending["kind"] in ("reserved_ceiling","settled"))
            _validate_accounting(pending["charges"])
        envelope = record["envelope"]
        _require(envelope.get("digest") == row["digest"]
                 and digest(envelope.get("payload")) == row["digest"]
                 and envelope["payload"]["expires"] == row["expires"])
        return record

    def read_record(self, *, now: float | None = None, allow_pending=False) -> dict | None:
        """Never recover after an uncommitted dispatch without independent proof."""
        try:
            row = self._row()
            if row is None:
                return None
            _require(not row["consumed"] and (time.time() if now is None else now) < row["expires"])
            record = self._decode(row)
            _require(not record["pending"] or (allow_pending is True and "pending_accounting" in record))
            return record
        finally:
            self.conn.rollback()

    def read(self, *, now: float | None = None) -> dict | None:
        record = self.read_record(now=now)
        return record["envelope"] if record is not None else None

    def _seal(self, envelope, accounting, pending=False, pending_accounting=None, native_accounting=None):
        record=dict(envelope=envelope,accounting=accounting,pending=pending)
        if pending_accounting is not None:record["pending_accounting"]=pending_accounting
        if native_accounting is not None:record["native_accounting"]=native_accounting
        return self.store.cipher.encrypt(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(",", ":")).encode())

    def fence_dispatch(self, expected_digest: str, *, accounting=None, settled=False) -> None:
        """Durably fence an uncertain next dispatch before releasing its reservation.

        Only the live holder can commit the next page or consume the checkpoint.
        Losing that holder before commit leaves recovery fail-closed.
        """
        try:
            row = self._row()
            _require(row is not None and not row["consumed"] and row["digest"] == expected_digest
                     and time.time() < row["expires"])
            record = self._decode(row)
            if accounting is not None:
                _validate_accounting(accounting)
                prior=record["accounting"]
                _validate_accounting(prior)
                _require(set(prior)==set(accounting))
                for k,v in prior.items():
                    _require(accounting[k]<=v if k.endswith("_limit") else accounting[k]>=v)
                if settled:
                    old=record.get("pending_accounting")
                    _require(record["pending"] and old is not None and old["kind"]=="reserved_ceiling")
                    _require(all(accounting[k]==old["charges"][k] for k in ("requests","outbound","streams")))
                    _require(all(accounting[k]<=old["charges"][k] for k in ("bytes","raw")))
                pending=dict(charges=accounting,kind="settled" if settled else "reserved_ceiling")
                self.conn.execute(update(checkpoints).where(checkpoints.c.context_key==self.key)
                    .values(payload=self._seal(record["envelope"],prior,True,pending,record.get("native_accounting"))))
            elif not record["pending"]:
                _require(not settled)
                self.conn.execute(update(checkpoints).where(checkpoints.c.context_key == self.key)
                    .values(payload=self._seal(record["envelope"], record["accounting"], True,native_accounting=record.get("native_accounting"))))
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise

    def commit(self, consumed_digest: str | None, envelope: dict | None, *, now: float | None = None,
               accounting: dict | None = None, native_accounting: dict | None = None) -> None:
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
                if accounting is not None:_validate_accounting(accounting)
                old_native=self._decode(row).get("native_accounting") if row is not None else None
                if native_accounting is not None:
                    _validate_native(native_accounting);_require(not native_accounting["complete"])
                    if old_native is not None:
                        variable={"complete","policy_sha256","codec_input_limit","codec_output_limit"}
                        _require({k:v for k,v in old_native.items() if k not in variable}=={k:v for k,v in native_accounting.items() if k not in variable})
                        _require(all(native_accounting[k]<=old_native[k] for k in ("codec_input_limit","codec_output_limit")))
                        if not old_native["complete"]:_require(all(native_accounting[k]==old_native[k] for k in variable-{"complete"}))
                else:_require(old_native is None)
                values = dict(digest=envelope["digest"], payload=self._seal(envelope, accounting,native_accounting=native_accounting),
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

    def settle_native(self, expected_digest, accounting):
        """Record only the independently reconciled close-flow native receipt."""
        try:
            _validate_native(accounting);_require(accounting["complete"])
            row=self._row();_require(row is not None and not row["consumed"] and row["digest"]==expected_digest and time.time()<row["expires"])
            record=self._decode(row);prior=record.get("native_accounting");_validate_native(prior)
            _require(not record["pending"] and not prior["complete"] and accounting["generations"]==prior["generations"]+1)
            for k in ("policy_sha256","backend","codec_input_limit","codec_output_limit","managed_limit","native_limit"):_require(accounting[k]==prior[k])
            for k in ("codec_input","codec_output","managed_peak"):_require(accounting[k]>=prior[k])
            if prior["native_peak"] is not None:_require(accounting["native_peak"] is not None and accounting["native_peak"]>=prior["native_peak"])
            self.conn.execute(update(checkpoints).where(checkpoints.c.context_key==self.key).values(
                payload=self._seal(record["envelope"],record["accounting"],native_accounting=accounting)))
            self.conn.commit()
        except BaseException:
            self.conn.rollback();raise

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
