import base64
import hashlib
import json
import os
import subprocess
import unittest
import urllib.request
from unittest.mock import patch

from shahab_mcp_core.read_extensions import (
    manifest_sha256, parse_manifest, resolve, serialize_manifest,
)
from shahab_mcp_core.read_payload import mime, pack, unpack


def manifest(extension_id="codec.opaque", implementation="builtin.codec.opaque.v1",
             media_types=None, kind="codec", capabilities=None):
    return serialize_manifest([{
        "id": extension_id,
        "kind": kind,
        "contract_version": 1,
        "media_types": media_types if media_types is not None else (["application/octet-stream"] if kind == "codec" else []),
        "capabilities": capabilities if capabilities is not None else (["decode", "encode"] if kind == "codec" else ["unary"]),
        "implementation": implementation,
    }])


class TrustedExtensions(unittest.TestCase):
    def test_canonical_parse_serialization_and_receipt(self):
        raw = manifest(extension_id="codec.json", implementation="builtin.codec.json.v1",
                       media_types=["application/json"])
        parsed = parse_manifest(raw)
        self.assertEqual(raw, parsed.canonical)
        self.assertEqual(manifest_sha256(raw), hashlib.sha256(raw).hexdigest())
        # Key order and whitespace in source data do not change canonical bytes.
        alternate = json.dumps(json.loads(raw), indent=2).encode()
        self.assertEqual(parse_manifest(alternate).canonical, raw)
        self.assertEqual(parse_manifest(alternate.decode()).canonical, raw)
        self.assertEqual(manifest_sha256(alternate), manifest_sha256(raw))

    def test_json_vertical_slice_matches_independent_wire_oracle(self):
        raw = manifest(extension_id="codec.json", implementation="builtin.codec.json.v1",
                       media_types=["application/json"])
        options = {"extension_manifest": raw, "extension_id": "codec.json", "media_type": "application/json"}
        self.assertEqual(mime({"format": "json", "media": "application/json; charset=utf-8", "options": options}),
                         "application/json; charset=utf-8")
        wire = pack("json", {"answer": 42}, options)
        self.assertEqual(wire, b'{"answer":42}')
        self.assertEqual(unpack("json", wire, options), {"answer": 42})
        self.assertEqual(pack("json", {"answer": 42}, {}), wire)
        self.assertEqual(unpack("json", wire, {}), {"answer": 42})

    def test_existing_read_consumer_uses_manifest_selected_decoder(self):
        import httpx
        from test_payload import payload_plan
        from test_read_flow import exercise, search

        raw = manifest(extension_id="codec.json", implementation="builtin.codec.json.v1",
                       media_types=["application/json"]).decode()
        options = {"extension_manifest": raw, "extension_id": "codec.json", "media_type": "application/json"}

        def change(plan):
            return payload_plan(plan, "json", "application/json", [{"name": {"$field": "q"}}], options,
                                {"format": "json", "media": "application/json", "options": options})

        def respond(_request):
            return httpx.Response(200, headers={"Content-Type": "application/json"},
                                  content=b'[{"name":"Ada"}]')

        with exercise(respond, change=change) as (adapter, _host, sent):
            self.assertEqual(search(adapter).data["items"], [{"name": "Ada"}])
            self.assertEqual(len(sent), 1)

    def test_opaque_bytes_are_preserved_exactly_by_installed_handler(self):
        raw = manifest()
        options = {"extension_manifest": raw, "extension_id": "codec.opaque",
                   "media_type": "application/octet-stream"}
        opaque = bytes.fromhex("00 ff 0d 0a 80 53 48 41 48 41 42 00")
        # Literal bytes are independent of the product encoder/decoder.
        wire = pack("opaque", base64.b64encode(opaque).decode("ascii"), options)
        self.assertEqual(wire, opaque)
        self.assertEqual(unpack("opaque", wire, options),
                         {"size": len(opaque), "sha256": hashlib.sha256(opaque).hexdigest()})
        with self.assertRaises(ValueError):
            pack("opaque", "%%%", options)

    def test_fail_closed_ids_aliases_and_contract_conflicts(self):
        raw = manifest()
        options = {"extension_manifest": raw, "extension_id": "missing.codec",
                   "media_type": "application/octet-stream"}
        with self.assertRaises(ValueError):
            pack("opaque", "AA==", options)
        options["extension_id"] = "codec.opaque"
        options["media_type"] = "application/x-unknown"
        with self.assertRaises(ValueError):
            pack("opaque", "AA==", options)
        with self.assertRaises(ValueError):
            mime({"format": "opaque", "media": "application/octet-stream", "options": options})
        options["media_type"] = "application/octet-stream"
        with self.assertRaises(ValueError):
            pack("json", "{}", options)
        with self.assertRaises(ValueError):
            parse_manifest(manifest(media_types=["application/json", "application/json"]))

    def test_duplicate_ids_alias_conflicts_and_malformed_json_rejected(self):
        entry = json.loads(manifest())["extensions"][0]
        with self.assertRaises(ValueError):
            parse_manifest(serialize_manifest([entry, entry]))
        other = dict(entry, id="codec.json", implementation="builtin.codec.json.v1",
                     media_types=["application/octet-stream"])
        with self.assertRaises(ValueError):
            parse_manifest(serialize_manifest([entry, other]))
        with self.assertRaises(ValueError):
            parse_manifest(b'{"contract_version":1,"contract_version":1,"extensions":[]}')
        with self.assertRaises(ValueError):
            parse_manifest(b'{"contract_version":2,"extensions":[]}')
        invalid_version = dict(entry, contract_version=2)
        with self.assertRaises(ValueError):
            parse_manifest(serialize_manifest([invalid_version]))
        invalid_capability = dict(entry, capabilities=["decode", "execute"])
        with self.assertRaises(ValueError):
            parse_manifest(serialize_manifest([invalid_capability]))

    def test_malicious_code_fields_are_data_rejected_without_import_or_io(self):
        attacks = [
            {"module": "os", "class": "system"},
            {"path": "/tmp/payload.py"},
            {"url": "https://example.invalid/plugin.py"},
            {"command": "touch /tmp/p13-side-effect"},
            {"callback": "__import__('os').system('id')"},
        ]
        for attack in attacks:
            with self.subTest(attack=attack):
                document = json.loads(manifest())
                document["extensions"][0].update(attack)
                raw = json.dumps(document).encode()
                with patch("builtins.__import__", side_effect=AssertionError("dynamic import")), \
                     patch("builtins.open", side_effect=AssertionError("filesystem access")), \
                     patch("os.system", side_effect=AssertionError("command execution")), \
                     patch("subprocess.Popen", side_effect=AssertionError("process execution")), \
                     patch("urllib.request.urlopen", side_effect=AssertionError("network access")):
                    with self.assertRaises(ValueError):
                        parse_manifest(raw)

        uninstalled = manifest(implementation="evil.module.v1")
        with patch("builtins.__import__", side_effect=AssertionError("dynamic import")), \
             patch("builtins.open", side_effect=AssertionError("filesystem access")), \
             patch("os.system", side_effect=AssertionError("command execution")), \
             patch("subprocess.Popen", side_effect=AssertionError("process execution")), \
             patch("urllib.request.urlopen", side_effect=AssertionError("network access")):
            with self.assertRaisesRegex(ValueError, "unsupported_extension"):
                resolve(uninstalled, "codec.opaque", "application/octet-stream")

    def test_protocol_declaration_is_not_executable(self):
        raw = manifest(extension_id="protocol.grpc", implementation="grpc.native.v1", kind="protocol")
        parsed = parse_manifest(raw)
        self.assertEqual(parsed.extensions[0].kind, "protocol")
        with self.assertRaisesRegex(ValueError, "unsupported_extension"):
            resolve(raw, "protocol.grpc", "", kind="protocol")


if __name__ == "__main__":
    unittest.main()
