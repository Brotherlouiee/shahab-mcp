from __future__ import annotations

import hashlib
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]
REPO = CORE.parent
FROZEN_FILES = {
    "mcp core/acceptance/PACKAGE2_EVALUATION_FREEZE.json": "dbfd22943de1568dcfe6cab6a2b94cef0229fc2a1a69a2359712306f8481ec9c",
    "mcp core/acceptance/PACKAGE2_EVALUATION_FREEZE_V2.json": "6e2429eab58f452491469fa449e7ffd7f5474f9ae4551b523e40511dc41bb3ac",
    "mcp core/acceptance/package2_runner.py": "f61ff64371b7b78bbf7bcc3abac28c3b22174d30ff8faf8e62959aa9341e5d21",
    "mcp core/acceptance/test_package2_real_wheel.py": "ec1b31541eefe8a08676e5712f9fb34fe7c47eda025290450e2ed4c524d5b4fa",
    "mcp core/acceptance/test_package2_runner_integrity.py": "d0a5d8a52d0fd6988af3e509296ced5162a12704fd93ece4d80e21b8ffca3d1e",
    "mcp core/acceptance/PACKAGE2_RESULT.schema.json": "a8c340cc69c484081cd0af923d34a9f70ddd39154001c767b8212f06db7be213",
    "mcp core/acceptance/PACKAGE2_FREEZE_MIGRATION.json": "93f5fc51efcba7aab65a5c00c29e30f29d4aa52e7924a68f4261d9ac00975ba8",
    "mcp core/requirements.lock": "37294d602fe5b50dde5fea39a2cce2009a01e29b77776934d9a99b17d083570e",
    "mcp core/acceptance/requirements.lock": "f719705f4851cca64e37f2cd1c89cb90322fb018f2b7bbfb5b7c041afeb5c4cd",
}
STABLE_WHEEL = CORE / "dist" / "shahab_mcp_core-0.2.4-py3-none-any.whl"
STABLE_SHA256 = "c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db"


class Package3InvariantTests(unittest.TestCase):
    def test_package2_freeze_runner_and_locks_retain_frozen_hashes(self) -> None:
        for relative, expected_hash in FROZEN_FILES.items():
            with self.subTest(path=relative):
                current = (REPO / relative).read_bytes()
                self.assertEqual(hashlib.sha256(current).hexdigest(), expected_hash)

    def test_stable_wheel_024_is_unchanged(self) -> None:
        self.assertEqual(hashlib.sha256(STABLE_WHEEL.read_bytes()).hexdigest(), STABLE_SHA256)


if __name__ == "__main__":
    unittest.main(verbosity=2)
