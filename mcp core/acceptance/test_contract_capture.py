import json
import ast
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import contract_capture
import scenario_matrix


ROOT = Path(__file__).resolve().parent


class ContractCaptureTests(unittest.TestCase):
    def test_owner_distribution_names_do_not_overwrite_tool_inventory(self):
        tree = ast.parse((ROOT / "contract_capture.py").read_text(encoding="utf-8"))
        capture_fn = next(node for node in tree.body
                          if isinstance(node, ast.AsyncFunctionDef) and node.name == "capture")
        assigned = []
        for node in ast.walk(capture_fn):
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                assigned.extend(target.id for target in targets if isinstance(target, ast.Name))
        self.assertEqual(assigned.count("names"), 1, "profile tool inventory must not be reassigned")
        self.assertEqual(assigned.count("distribution_names"), 1, "package identities use a separate variable")

    def test_fixture_capture_is_tools_list_only_and_imports_offline(self):
        with tempfile.TemporaryDirectory() as temp:
            capture_path = Path(temp) / "contract.json"
            result = subprocess.run([sys.executable, str(ROOT / "contract_capture.py"), "discover",
                "--profile", str(ROOT / "profiles/fixture.json"), "--output", str(capture_path), "--fixture-only"],
                capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            capture = json.loads(capture_path.read_text(encoding="utf-8"))
            self.assertEqual((capture["tool_count"], capture["tool_calls"], capture["network_requests_by_harness"]), (15, 0, 0))
            self.assertEqual(capture["capture_kind"], "synthetic_fixture")
            self.assertEqual(contract_capture.validate_capture(capture_path, ROOT / "profiles/fixture.json")["status"], "VALID")
            with self.assertRaisesRegex(ValueError, "contract_profile_identity_mismatch"):
                scenario_matrix.build_matrix(capture_path)

    def test_contract_digest_and_profile_identity_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "contract.json"
            subprocess.run([sys.executable, str(ROOT / "contract_capture.py"), "discover",
                "--profile", str(ROOT / "profiles/fixture.json"), "--output", str(path), "--fixture-only"],
                check=True, capture_output=True, text=True, timeout=30)
            data = json.loads(path.read_text(encoding="utf-8")); data["tools"][0]["inputSchema"] = {"type": "nonsense"}
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "contract_digest_mismatch"):
                contract_capture.validate_capture(path, ROOT / "profiles/fixture.json")

    def test_live_capture_requires_external_egress_confirmation_before_start(self):
        result = subprocess.run([sys.executable, str(ROOT / "contract_capture.py"), "discover",
            "--profile", str(ROOT / "profiles/tourism-0.2.8.json"), "--output", "unused.json"],
            capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("owner_external_egress_block_confirmation_required", result.stderr)


if __name__ == "__main__":
    unittest.main()
