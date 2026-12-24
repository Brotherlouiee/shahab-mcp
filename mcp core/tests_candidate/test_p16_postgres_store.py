"""P16 isolated PostgreSQL store checks; no live bank or operational Backend.

Refuses to run without explicit identity of a separately provisioned test DB.
Child commands use the actual adapter, not an in-memory stand-in.
"""
from __future__ import annotations

import os
import pathlib
import queue
import subprocess
import sys
import time
import threading
import unittest
import uuid

from sqlalchemy import create_engine, event, select, update
from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool

from p16_checkpoint_store import CheckpointDenied, CheckpointStore, checkpoints
from shahab_mcp_core.read_checkpoint import digest


def settings():
    return dict(database=os.environ["P16_TEST_DATABASE"],
                marker=os.environ["P16_TEST_MARKER"],
                port=int(os.environ["P16_TEST_PORT"]),
                data_directory=os.environ["P16_TEST_DATA_DIRECTORY"],
                encryption_key=pathlib.Path(os.environ["P16_TEST_KEY_FILE"]).read_bytes())


def make_store(**changes):
    cfg = settings()
    cfg.update(changes)
    engine = create_engine(URL.create("postgresql+psycopg", username=os.environ["P16_TEST_USER"],
                                     host="127.0.0.1", port=cfg["port"], database=cfg["database"]),
                           poolclass=NullPool, hide_parameters=True)
    return CheckpointStore(engine, **cfg)


def envelope(expiry, page):
    # Synthetic test-only value, never a real credential/cookie/token.
    payload = dict(expires=expiry, page=page, marker="P16_TEST_ONLY")
    return dict(payload=payload, digest=digest(payload))


def child(key, expiry):
    store = make_store()
    with store.acquire(key) as lease:
        lease.commit(None, envelope(float(expiry), "synthetic_opaque_cursor"))
        print("P16_CHILD_COMMITTED", flush=True)
        # Held lock must be released by process termination, not a clean close.
        sys.stdin.read()


def atomic_child(key, expiry, action):
    with make_store().acquire(key) as lease:
        item=lease.read()
        @event.listens_for(lease.conn, "commit")
        def stop_before_commit(conn):
            # This callback occurs after the real transactional UPDATE, but
            # before database commit. Parent cuts this worker at that boundary.
            print("P16_ATOMIC_COMMIT_BOUNDARY",flush=True)
            sys.stdin.read()
        lease.commit(item["digest"], envelope(float(expiry), "next") if action=="write" else None)


class PostgreSQLStoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = make_store()
        cls.store.migrate()

    def setUp(self):
        self.key = digest(uuid.uuid4().hex)
        self.expiry = time.time() + 120  # isolated test fixture only, no product limit

    def test_persistence_after_independent_writer_is_killed_and_lock_release(self):
        cmd = [sys.executable, str(pathlib.Path(__file__).resolve()), "child", self.key, str(self.expiry)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as proc:
            try:
                ready = queue.Queue(maxsize=1)
                reader = threading.Thread(target=lambda: ready.put(proc.stdout.readline().strip()), daemon=True)
                reader.start()
                self.assertEqual(ready.get(timeout=10), "P16_CHILD_COMMITTED")
                # Independent DB connection cannot acquire the same context while writer lives.
                with self.assertRaises(CheckpointDenied):
                    self.store.acquire(self.key)
                proc.kill()
                proc.wait(timeout=10)
                self.assertNotEqual(proc.returncode, 0)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=10)
        with self.store.acquire(self.key) as lease:
            item = lease.read()
            self.assertEqual(item, envelope(self.expiry, "synthetic_opaque_cursor"))
            with self.store.engine.connect() as conn:
                ciphertext = conn.execute(select(checkpoints.c.payload).where(
                    checkpoints.c.context_key == self.key)).scalar_one()
            self.assertNotIn(b"synthetic_opaque_cursor", bytes(ciphertext))
            next_item = envelope(self.expiry, "next_cursor")
            with self.assertRaises(CheckpointDenied):
                lease.commit("0" * 64, next_item)
            lease.commit(item["digest"], next_item)
            lease.commit(next_item["digest"], None)
            with self.assertRaises(CheckpointDenied):
                lease.read()
            with self.assertRaises(CheckpointDenied):
                lease.commit(None, item)

    def test_durable_fence_denies_ambiguous_continuation(self):
        item = envelope(self.expiry, "first")
        with self.store.acquire(self.key) as lease:
            lease.commit(None, item)
            lease.fence_dispatch(item["digest"])
        with self.store.acquire(self.key) as lease:
            with self.assertRaises(CheckpointDenied):
                lease.read()

    def test_kill_during_update_and_consumption_rolls_back(self):
        for action in ("write", "consume"):
            with self.subTest(action=action):
                key=digest(uuid.uuid4().hex)
                prior=envelope(self.expiry,"before")
                with self.store.acquire(key) as lease:lease.commit(None,prior)
                cmd=[sys.executable,str(pathlib.Path(__file__).resolve()),"atomic",key,str(self.expiry),action]
                with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
                    try:
                        ready=queue.Queue(maxsize=1)
                        reader=threading.Thread(target=lambda:ready.put(proc.stdout.readline().strip()),daemon=True)
                        reader.start();self.assertEqual(ready.get(timeout=10),"P16_ATOMIC_COMMIT_BOUNDARY")
                        proc.kill();proc.wait(timeout=10);self.assertNotEqual(proc.returncode,0)
                    finally:
                        if proc.poll() is None:proc.kill();proc.wait(timeout=10)
                with self.store.acquire(key) as lease:self.assertEqual(lease.read(),prior)

    def test_wrong_target_denies_before_schema_work(self):
        with self.assertRaises(CheckpointDenied):
            make_store(marker="intentionally_wrong_target").migrate()

    def test_expiry_tamper_and_no_extension(self):
        item = envelope(self.expiry, "first")
        with self.store.acquire(self.key) as lease:
            lease.commit(None, item)
            with self.assertRaises(CheckpointDenied):
                lease.commit(item["digest"], envelope(self.expiry + 1, "next"))
            with self.assertRaises(CheckpointDenied):
                lease.read(now=self.expiry + 1)
            self.assertEqual(lease.read(), item)
        with self.store.engine.begin() as conn:
            conn.execute(update(checkpoints).where(checkpoints.c.context_key == self.key)
                         .values(payload=b"tampered-test-only"))
        with self.store.acquire(self.key) as lease:
            with self.assertRaises(CheckpointDenied):
                lease.read()


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "child":
        child(sys.argv[2], sys.argv[3])
    elif len(sys.argv)==5 and sys.argv[1]=="atomic":
        atomic_child(*sys.argv[2:])
    else:
        unittest.main()
