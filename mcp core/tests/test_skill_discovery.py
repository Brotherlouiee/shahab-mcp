from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class SkillDiscoveryPreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.core = Path(__file__).resolve().parents[1]
        cls.repo = cls.core.parent
        cls.runner = cls.core / "scripts" / "validate_skill_discovery.py"

    def _fixture(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temp = tempfile.TemporaryDirectory(prefix="skill-discovery-")
        root = Path(temp.name) / "repo"
        (root / ".agents" / "skills" / "bank-mcp-builder").mkdir(parents=True)
        shutil.copy2(self.repo / ".agents/skills/bank-mcp-builder/SKILL.md", root / ".agents/skills/bank-mcp-builder/SKILL.md")
        shutil.copy2(self.repo / ".gitattributes", root / ".gitattributes")
        shutil.copy2(self.repo / "AGENTS.md", root / "AGENTS.md")
        shutil.copy2(self.repo / "README.md", root / "README.md")
        (root / "mcp core").mkdir()
        for name in ("README.md", "STATE.md", "PROJECT_FILE_MANIFEST.csv"):
            shutil.copy2(self.core / name, root / "mcp core" / name)
        shutil.copytree(self.core / "docs/rea-audit", root / "mcp core/docs/rea-audit")
        return temp, root

    def _run(self, root: Path) -> tuple[subprocess.CompletedProcess[str], dict[str, object] | None]:
        result = subprocess.run(
            [sys.executable, "-B", str(self.runner), "--repo-root", str(root)],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        try:
            payload = result.stdout.strip() or result.stderr.strip()
            return result, json.loads(payload)
        except json.JSONDecodeError:
            return result, None

    def test_v14_read_only_post_exception_has_no_blanket_bank_post_ban(self) -> None:
        skill = (self.repo / ".agents/skills/bank-mcp-builder/SKILL.md").read_text(encoding="utf-8")
        operative = next(line for line in skill.splitlines() if "خطاهای جدول §۴ را پیش از کد کنترل کن" in line)
        self.assertIn("POST برای login، تراکنش یا تغییر وضعیت", operative)
        self.assertIn("POST خواندنی فقط به‌صورت استثنای محدود SD-D02", operative)
        self.assertNotIn("POST بانکی، login بانکی", operative)
        network_observation = next(line for line in skill.splitlines() if "روش پیش‌فرض مشاهدهٔ شبکه" in line)
        self.assertIn("POST خواندنی فقط در استثنای محدود SD-D02", network_observation)
        self.assertIn("POST برای ورود، عملیات بانکی یا تغییر وضعیت ممنوع است", network_observation)
        self.assertNotIn("HTTPS GET، allowlist و TLS معتبر، بدون login، POST", network_observation)

    def test_clean_checkout_detects_one_v17_skill_and_valid_r4(self) -> None:
        temp, root = self._fixture()
        with temp:
            result, report = self._run(root)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["skill_copy_count"], 1)
            self.assertEqual(report["revision"], 17)
            self.assertEqual(report["r4_manifest_payloads_verified"], 36)

    def test_missing_skill_is_rejected(self) -> None:
        temp, root = self._fixture()
        with temp:
            (root / ".agents/skills/bank-mcp-builder/SKILL.md").unlink()
            result, report = self._run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(report["reason"], "missing_or_multiple_bank_mcp_builder_skills")

    def test_duplicate_skill_is_rejected(self) -> None:
        temp, root = self._fixture()
        with temp:
            duplicate = root / ".agents/skills/duplicate/bank-mcp-builder/SKILL.md"
            duplicate.parent.mkdir(parents=True)
            shutil.copy2(root / ".agents/skills/bank-mcp-builder/SKILL.md", duplicate)
            result, report = self._run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(report["reason"], "missing_or_multiple_bank_mcp_builder_skills")

    def test_missing_lf_checkout_policy_is_rejected(self) -> None:
        temp, root = self._fixture()
        with temp:
            path = root / ".gitattributes"
            path.write_text("*.whl binary\n", encoding="utf-8")
            result, report = self._run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(report["reason"], "canonical_skill_lf_policy_missing")

    def test_wrong_revision_and_hash_are_rejected(self) -> None:
        temp, root = self._fixture()
        with temp:
            path = root / ".agents/skills/bank-mcp-builder/SKILL.md"
            path.write_text(path.read_text(encoding="utf-8").replace("بازنگری ۱۷", "بازنگری ۱۶", 1), encoding="utf-8")
            result, report = self._run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(report["reason"], "skill_revision_17_not_detected")
        temp, root = self._fixture()
        with temp:
            path = root / ".agents/skills/bank-mcp-builder/SKILL.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            result, report = self._run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(report["reason"], "skill_hash_mismatch")

    def test_old_path_machine_path_and_missing_r4_are_rejected(self) -> None:
        temp, root = self._fixture()
        with temp:
            old = root / "mcp core/.agents/skills/bank-mcp-builder/SKILL.md"
            old.parent.mkdir(parents=True)
            shutil.copy2(root / ".agents/skills/bank-mcp-builder/SKILL.md", old)
            result, report = self._run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(report["reason"], "canonical_path_missing_symlinked_or_old_copy_remains")
        temp, root = self._fixture()
        with temp:
            path = root / "AGENTS.md"
            path.write_text(path.read_text(encoding="utf-8") + "\nC:\\Users\\local\\project\n", encoding="utf-8")
            result, report = self._run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(report["reason"].startswith("machine_specific_path_in_active_reference"))
        temp, root = self._fixture()
        with temp:
            shutil.rmtree(root / "mcp core/docs/rea-audit")
            result, report = self._run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(report["reason"], "r4_knowledge_index_or_manifest_missing")


if __name__ == "__main__":
    unittest.main()

