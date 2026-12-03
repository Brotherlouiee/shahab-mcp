# Mission delivery manifest

- Product/profile tested at commit `2f1804e3b0c925bfe71bc36360f03b879bd2d9c9`.
- `config/bank_profile.json`: source profile; `src/bank_project/`: generated adapter and MCP entry point.
- `acceptance/historical_20q_plan.json`: 20 historical headings and 37 tool arguments; exact wording unverified.
- `tests/live_all_tools.py`: actual STDIO tool-call capture.
- `reports/all_tools_live_sanitized.json`: 15 tool calls, statuses, source metadata, bounded samples, SHA-256 of local raw result.
- `reports/rea_targeted_analysis.json`: REA static analysis summary and explicit raw-evidence limitation.
- `reports/core_regression_summary.txt`: 43 unittest results and limitations.
- `reports/ACCEPTANCE_REPORT.md` and `mission_checkpoint.json`: final PARTIAL status and outstanding work.
- Bank wheel and complete REA/raw page results are not retrievable from GitHub; the delivery criterion for all raw evidence and artifact is therefore not met.
