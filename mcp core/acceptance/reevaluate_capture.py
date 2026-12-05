"""Re-evaluate saved MCP result JSON without issuing network or MCP requests."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from runner import evaluate_assertions, evaluate_gold_record


def evaluate(capture_path: Path, gold_path: Path, snapshot_root: Path) -> dict:
    capture = json.loads(capture_path.read_text(encoding="utf-8"))
    dataset = json.loads(gold_path.read_text(encoding="utf-8"))
    by_tool: dict[str, list[dict]] = {}
    for record in dataset.get("records", []):
        by_tool.setdefault(record.get("tool", ""), []).append(record)
    results = []
    for tool in capture.get("tools", []):
        name = tool.get("tool", "")
        records = by_tool.get(name, [])
        states = [evaluate_gold_record(record, snapshot_root) for record in records]
        assertions = []
        response = tool.get("response")
        if response is not None:
            assertions = evaluate_assertions(response, [
                {"id": row["criterion_id"], **row["expected"], "severity": row.get("severity", "major")}
                for row, (state, _) in zip(records, states) if state == "READY"
            ])
        results.append({"tool": name, "gold_records": len(records), "gold_statuses": states,
                        "assertions": assertions,
                        "semantic_status": ("FAIL" if any(not item["passed"] for item in assertions)
                                            else "GOLD_PENDING" if not records or any(state != "READY" for state, _ in states)
                                            else "PASS")})
    return {"capture": str(capture_path), "capture_run_id": capture.get("run_id"),
            "gold_dataset": str(gold_path), "gold_dataset_sha256": __import__("hashlib").sha256(gold_path.read_bytes()).hexdigest(),
            "network_requests": 0, "tools": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--snapshot-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.capture, args.gold, args.snapshot_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "network_requests": 0,
                      "tools": len(result["tools"]), "gold_pending": sum(x["semantic_status"] == "GOLD_PENDING" for x in result["tools"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
