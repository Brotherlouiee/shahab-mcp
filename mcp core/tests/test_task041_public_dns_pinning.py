from __future__ import annotations

import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from shahab_mcp_core.source import SourceClient, SourceError, _PublicAddressBackend, _UnsafeDestinationError


class _Stream:
    def __init__(self, peer):
        self.peer = peer
        self.closed = False

    def get_extra_info(self, name):
        return self.peer if name == "server_addr" else None

    def close(self):
        self.closed = True


class _Dialer:
    def __init__(self, peer="93.184.216.34"):
        self.calls = []
        self.peer = peer
        self.streams = []

    def connect_tcp(self, host, port, **kwargs):
        self.calls.append((host, port))
        stream = _Stream((self.peer, port))
        self.streams.append(stream)
        return stream


def _answer(ip):
    family = 10 if ":" in ip else 2
    sockaddr = (ip, 443, 0, 0) if family == 10 else (ip, 443)
    return [(family, 1, 6, "", sockaddr)]


class PublicDNSPinningTests(unittest.TestCase):
    def test_public_address_is_pinned_as_literal_and_peer_is_checked(self):
        dialer = _Dialer()
        backend = _PublicAddressBackend(dialer, resolver=lambda *a, **k: _answer("93.184.216.34"))
        stream = backend.connect_tcp("bank.example.test", 443)
        self.assertEqual(dialer.calls, [("93.184.216.34", 443)])
        self.assertFalse(stream.closed)

    def test_nonpublic_only_answers_are_rejected_before_dial(self):
        for answers in ([], ["127.0.0.1"], ["10.20.30.40"], ["169.254.1.2"], ["::1"],
                        ["10.1.2.3", "192.168.1.9"], ["100.64.0.1"], ["::ffff:10.1.2.3"],
                        ["224.0.0.1"], ["fe80::1%12"], ["64:ff9b::a00:1"], ["not-an-ip"], ["0.0.0.0"]):
            with self.subTest(answers=answers):
                dialer = _Dialer()
                backend = _PublicAddressBackend(dialer,
                    resolver=lambda *a, **k: [row for ip in answers for row in _answer(ip)])
                with self.assertRaises(Exception) as raised:
                    backend.connect_tcp("bank.example.test", 443)
                self.assertEqual(dialer.calls, [])
                cause = raised.exception
                causes = set()
                while cause is not None and id(cause) not in causes:
                    causes.add(id(cause))
                    if isinstance(cause, _UnsafeDestinationError):
                        break
                    cause = cause.__cause__ or cause.__context__
                self.assertIsInstance(cause, _UnsafeDestinationError)

    def test_mixed_answers_pin_only_first_public_literal_once(self):
        for answers in (["10.1.2.3", "93.184.216.34", "169.254.1.2"],
                        ["93.184.216.34", "192.168.1.9", "8.8.8.8"],
                        ["::ffff:10.1.2.3", "93.184.216.34", "fe80::1%12"],
                        ["not-an-ip", "93.184.216.34", "127.0.0.1"]):
            with self.subTest(answers=answers):
                dialer = _Dialer()
                calls = []
                def resolve(host, port, **kwargs):
                    calls.append((host, port))
                    return [row for ip in answers for row in _answer(ip)]
                backend = _PublicAddressBackend(dialer, resolver=resolve)
                stream = backend.connect_tcp("bank.example.test", 443)
                self.assertEqual(calls, [("bank.example.test", 443)])
                self.assertEqual(dialer.calls, [("93.184.216.34", 443)])
                self.assertFalse(stream.closed)

    def test_public_ipv6_literal_is_pinned(self):
        dialer = _Dialer(peer="2606:4700:4700::1111")
        backend = _PublicAddressBackend(dialer, resolver=lambda *a, **k:
            _answer("::1") + _answer("2606:4700:4700:0:0:0:0:1111"))
        backend.connect_tcp("bank.example.test", 443)
        self.assertEqual(dialer.calls, [("2606:4700:4700::1111", 443)])

    def test_dns_change_between_requests_cannot_reuse_the_prior_public_grant(self):
        answers = iter(("93.184.216.34", "127.0.0.1"))
        dialer = _Dialer()
        backend = _PublicAddressBackend(dialer,
            resolver=lambda *a, **k: _answer(next(answers)))
        backend.connect_tcp("bank.example.test", 443)
        with self.assertRaises(Exception):
            backend.connect_tcp("bank.example.test", 443)
        self.assertEqual(dialer.calls, [("93.184.216.34", 443)])

    def test_peer_mismatch_closes_stream_and_fails_closed(self):
        for peer in ("1.1.1.1", "10.1.2.3", "not-an-ip"):
            with self.subTest(peer=peer):
                dialer = _Dialer(peer=peer)
                backend = _PublicAddressBackend(dialer, resolver=lambda *a, **k:
                    _answer("10.1.2.3") + _answer("93.184.216.34"))
                with self.assertRaises(Exception):
                    backend.connect_tcp("bank.example.test", 443)
                self.assertEqual(dialer.calls, [("93.184.216.34", 443)])
                self.assertTrue(dialer.streams[0].closed)

    def test_real_sourceclient_transport_blocks_private_dns_before_socket_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            runtime = SimpleNamespace(timeout_seconds=2, connect_timeout_seconds=1,
                cache_ttl_seconds=0, max_response_bytes=1024, max_redirects=2,
                replay_directory=None, evidence_dir="evidence")
            loaded = SimpleNamespace(profile=SimpleNamespace(official_domains=["bank.example.test"],
                runtime=runtime, bank_id="fixture"),
                resolve_project_path=lambda value: Path(td) / value)
            client = SourceClient(loaded)
            with patch("shahab_mcp_core.source.socket.getaddrinfo",
                       return_value=_answer("127.0.0.1")), \
                 patch("shahab_mcp_core.source.socket.create_connection") as dial:
                with self.assertRaises(SourceError) as raised:
                    client.fetch("https://bank.example.test/seed")
            self.assertEqual(raised.exception.code, "blocked_destination")
            dial.assert_not_called()
            client.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
