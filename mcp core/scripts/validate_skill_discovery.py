"""Validate the single repository-scoped bank skill and its R4 knowledge inputs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

SKILL_REL = Path(".agents/skills/bank-mcp-builder/SKILL.md")
EXPECTED_SHA256 = "aacf70515aea553bb6a69a7d55db8c296234f83066e951a67a7b65e76f8d157a"


def fail(message: str) -> None:
    raise SystemExit(json.dumps({"status": "FAIL", "reason": message}, ensure_ascii=False))


def _frontmatter_name(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8")
        parts = text.split("---", 2)
        return len(parts) == 3 and bool(re.search(r"(?m)^name:\s*bank-mcp-builder\s*$", parts[1]))
    except (OSError, UnicodeError):
        return False


def validate(repo: Path) -> dict[str, object]:
    repo = repo.resolve()
    core = repo / "mcp core"
    skill = repo / SKILL_REL
    old_skill = core / SKILL_REL

    attributes = repo / ".gitattributes"
    if not attributes.is_file() or not re.search(
        r"(?m)^/?\.agents/skills/bank-mcp-builder/SKILL\.md\s+text\s+eol=lf\s*$",
        attributes.read_text(encoding="utf-8"),
    ):
        fail("canonical_skill_lf_policy_missing")

    all_skills = [p for p in repo.rglob("SKILL.md") if ".git" not in p.parts]
    named = [p for p in all_skills if _frontmatter_name(p)]
    if old_skill.exists():
        fail("canonical_path_missing_symlinked_or_old_copy_remains")
    if named != [skill]:
        fail("missing_or_multiple_bank_mcp_builder_skills")
    if not skill.is_file() or skill.is_symlink():
        fail("canonical_path_missing_symlinked_or_old_copy_remains")

    data = skill.read_bytes()
    text = data.decode("utf-8")
    if "بازنگری ۱۵" not in text[:1000]:
        fail("skill_revision_15_not_detected")
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        fail("skill_hash_mismatch")

    for rel in ("AGENTS.md", "README.md", "mcp core/README.md", "mcp core/STATE.md"):
        p = repo / rel
        if not p.is_file() or ".agents/skills/bank-mcp-builder/SKILL.md" not in p.read_text(encoding="utf-8"):
            fail("active_skill_reference_missing:" + rel)
        if re.search(r"(?i)(?:[A-Z]:\\Users\\|/Users/|/home/[^/]+/)", p.read_text(encoding="utf-8")):
            fail("machine_specific_path_in_active_reference:" + rel)

    r4_dir = core / "docs" / "rea-audit"
    r4_readme = r4_dir / "README.md"
    manifest_path = r4_dir / "MANIFEST.json"
    if not r4_readme.is_file() or not manifest_path.is_file():
        fail("r4_knowledge_index_or_manifest_missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verified = 0
    for item in manifest.get("published_files", []):
        p = r4_dir / item["path"]
        if not p.is_file():
            fail("r4_file_missing:" + item["path"])
        content = p.read_bytes()
        if len(content) != item["size_bytes"] or hashlib.sha256(content).hexdigest() != item["sha256"]:
            fail("r4_hash_mismatch:" + item["path"])
        verified += 1
    if verified != 36:
        fail("r4_manifest_entry_count_unexpected")

    manifest_rows = {}
    with (core / "PROJECT_FILE_MANIFEST.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            manifest_rows[row["relative_path"]] = row
    entry = manifest_rows.get("../" + SKILL_REL.as_posix())
    if not entry or int(entry["size_bytes"]) != len(data) or entry["sha256"] != digest:
        fail("core_project_manifest_does_not_track_canonical_skill")

    return {
        "status": "PASS",
        "canonical_path": SKILL_REL.as_posix(),
        "skill_sha256": digest,
        "revision": 15,
        "skill_copy_count": 1,
        "r4_manifest_payloads_verified": verified,
        "machine_specific_path": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    print(json.dumps(validate(args.repo_root), ensure_ascii=False))


if __name__ == "__main__":
    main()

