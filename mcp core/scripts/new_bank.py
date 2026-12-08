from __future__ import annotations

import argparse
import hashlib
import json
import re
import tomllib
import zipfile
from email.parser import Parser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
TEMPLATE = ROOT / "template" / "bank_project"
PACKAGE2_FREEZE = ROOT / "acceptance" / "PACKAGE2_EVALUATION_FREEZE_V2.json"
CORE_DISTRIBUTION = "shahab-mcp-core"
CORE_SDK = "2.3.0"


def _approved_candidate() -> dict[str, object]:
    freeze = json.loads(PACKAGE2_FREEZE.read_text(encoding="utf-8"))
    candidate = freeze["accepted_package1_candidate"]
    if freeze.get("repository") != "Brotherlouiee/shahab-mcp":
        raise ValueError("package2_freeze_repository_mismatch")
    if candidate.get("version") != "0.2.5.dev13" or candidate.get("wheel_sha256") != "c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9":
        raise ValueError("accepted_candidate_does_not_match_package2_freeze")
    if candidate.get("mcp_sdk") != CORE_SDK:
        raise ValueError("accepted_sdk_does_not_match_package2_freeze")
    return candidate


CORE_VERSION = str(_approved_candidate()["version"])


def _verify_wheel(path: Path, candidate: dict[str, object]) -> dict[str, str]:
    wheel = path.resolve()
    if not wheel.is_file() or wheel.suffix != ".whl":
        raise FileNotFoundError("approved_core_wheel_missing_or_invalid")
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if digest != candidate["wheel_sha256"]:
        raise ValueError("approved_core_wheel_sha256_mismatch")
    with zipfile.ZipFile(wheel) as archive:
        metadata_paths = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
        if len(metadata_paths) != 1:
            raise ValueError("core_wheel_metadata_count_invalid")
        metadata = Parser().parsestr(archive.read(metadata_paths[0]).decode("utf-8"))
    name = re.sub(r"[-_.]+", "-", metadata.get("Name", "")).lower()
    version = metadata.get("Version", "")
    if name != CORE_DISTRIBUTION or version != candidate["version"]:
        raise ValueError("core_wheel_metadata_mismatch")
    filename = f"shahab_mcp_core-{version}-py3-none-any.whl"
    if wheel.name != filename:
        raise ValueError("core_wheel_filename_mismatch")
    return {"distribution": name, "version": version, "sha256": digest}


def _replace_template(source: Path, target: Path, values: dict[str, str]) -> None:
    text = source.read_text(encoding="utf-8-sig")
    rendered = re.sub(r"\{\{([A-Z0-9_]+)\}\}", lambda match: values[match.group(1)], text)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered, encoding="utf-8", newline="\n")


def generate(name: str, bank_id: str, domain: str, destination: Path, *, core_wheel: Path | None = None) -> Path:
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,31}", bank_id):
        raise ValueError("bank_id must be lowercase snake_case")
    host = domain.strip().lower()
    if not re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))+", host):
        raise ValueError("domain must be an exact DNS hostname")
    if not name.strip() or len(name) > 120 or any(ord(char) < 32 for char in name):
        raise ValueError("bank name is invalid")

    candidate = _approved_candidate()
    reference = str(candidate["wheel_path"])
    selected_wheel = core_wheel or (REPO_ROOT / reference)
    verified = _verify_wheel(selected_wheel, candidate)

    destination = destination.resolve()
    if destination == ROOT or ROOT in destination.parents:
        raise ValueError("destination must be outside Core")
    if destination.exists() and any(destination.iterdir()):
        raise FileExistsError("destination must be new or empty")

    package = "bank_" + bank_id + "_mcp"
    tool_prefix = bank_id.replace("_", "")[:8]
    values = {
        "BANK_ID": bank_id,
        "BANK_NAME": json.dumps(name.strip(), ensure_ascii=False)[1:-1],
        "BANK_NAME_TEXT": name.strip(),
        "TOOL_PREFIX": tool_prefix,
        "DOMAIN": host,
        "PACKAGE_NAME": package.replace("_", "-"),
        "CORE_VERSION": verified["version"],
        "CORE_SHA256": verified["sha256"],
        "CORE_WHEEL_REFERENCE": reference,
        "CORE_SDK_VERSION": CORE_SDK,
    }

    destination.mkdir(parents=True, exist_ok=True)
    for source in TEMPLATE.rglob("*"):
        if source.is_dir() or "__pycache__" in source.parts or source.suffix == ".pyc":
            continue
        target = destination / source.relative_to(TEMPLATE)
        _replace_template(source, target, values)

    artifact = json.loads((destination / "core_artifact.json").read_text(encoding="utf-8"))
    if artifact != {
        "distribution": CORE_DISTRIBUTION,
        "version": verified["version"],
        "wheel_sha256": verified["sha256"],
        "repository_reference": reference,
        "mcp_sdk": CORE_SDK,
    }:
        raise RuntimeError("generated_core_artifact_record_mismatch")

    profile = json.loads((destination / "config" / "bank_profile.json").read_text(encoding="utf-8"))
    if profile["official_domains"] != [host] or profile["source_routes"] or profile["category_routes"] or profile["selectors"]:
        raise RuntimeError("generated_profile_contains_unapproved_routes")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--core-wheel", type=Path, help="Optional path to the exact package-2 approved Wheel; version and SHA must match the freeze.")
    args = parser.parse_args()
    path = generate(args.name, args.id, args.domain, Path(args.output), core_wheel=args.core_wheel)
    print(path)


if __name__ == "__main__":
    main()
