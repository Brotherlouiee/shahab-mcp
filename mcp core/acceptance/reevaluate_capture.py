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
    raw_tools = capture.get("tools") or capture.get("tool_results") or capture.get("calls") or []
    scenario_steps: dict[str, list[dict]] = {}
    for scenario in capture.get("content_scenarios", []) + capture.get("scenarios", []):
        for step in scenario.get("steps", []):
            name = step.get("tool") or step.get("tool_name")
            if name:
                scenario_steps.setdefault(name, []).append({"scenario_id":scenario.get("id", scenario.get("family")),
                                                              "status":step.get("status"), "coverage":step.get("coverage")})
    results = []
    for tool in raw_tools:
        name = tool.get("tool") or tool.get("tool_name") or tool.get("name") or ""
        records = by_tool.get(name, [])
        states = [evaluate_gold_record(record, snapshot_root, capture.get("official_domains", [])) for record in records]
        assertions = []
        response = tool.get("response", tool.get("result"))
        if isinstance(response, dict) and "structuredContent" not in response and "content" not in response:
            response = {"structuredContent": response, "content": [], "isError": bool(tool.get("is_error", False))}
        if response is not None:
            assertions = evaluate_assertions(response, [
                {"id": row["criterion_id"], **row["expected"], "severity": row.get("severity", "major")}
                for row, (state, _) in zip(records, states) if state == "READY"
            ])
        response_is_error = bool(response.get("isError", response.get("is_error", False))) if isinstance(response, dict) else False
        results.append({"tool": name, "gold_records": len(records), "gold_statuses": states,
                        "assertions": assertions,
                        "historical_scenario_evidence":scenario_steps.get(name, []),
                        "raw_response_available":response is not None,
                        "response_is_error":response_is_error,
                        "replay_status":"REPLAYED_OFFLINE" if response is not None else "NO_RAW_RESPONSE_CAPTURE",
                        "semantic_status": ("FAIL" if response_is_error or any(not item["passed"] for item in assertions)
                                            else "GOLD_PENDING" if not response or not records or any(state != "READY" for state, _ in states)
                                            else "PASS")})
    assertion_counts = {"passed":0,"total":0}
    for scenario in capture.get("content_scenarios", []):
        for assertion in scenario.get("content_assertions", []):
            assertion_counts["total"] += 1
            assertion_counts["passed"] += bool(assertion.get("passed"))
    reported_summary = capture.get("summary", {})
    assertion_reconciliation = {"stored_assertion_rows":assertion_counts["total"],
                                "reported_assertion_total":reported_summary.get("content_assertions_total"),
                                "reported_assertion_passed":reported_summary.get("content_assertions_passed"),
                                "consistent":(reported_summary.get("content_assertions_total") == assertion_counts["total"] and
                                              reported_summary.get("content_assertions_passed") == assertion_counts["passed"])}
    return {"capture": str(capture_path), "capture_run_id": capture.get("run_id"),
            "gold_dataset": str(gold_path), "gold_dataset_sha256": __import__("hashlib").sha256(gold_path.read_bytes()).hexdigest(),
            "network_requests": 0, "registered_tools":len(raw_tools), "historical_content_scenarios":len(capture.get("content_scenarios", [])),
            "historical_content_assertions":assertion_counts,
            "historical_reported_summary":reported_summary,
            "historical_assertion_reconciliation":assertion_reconciliation,
            "historical_negative_cases":capture.get("negative_cases", []),
            "historical_limitations":capture.get("limitations", []),
            "replayability":"REPORT_ONLY; original per-call response payloads are absent, so historical assertions are reported as claims and were not rerun",
            "tools": results}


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
