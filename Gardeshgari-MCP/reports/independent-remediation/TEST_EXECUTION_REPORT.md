# Test execution report

No Tourism live test or HTTP request was made in this mission.

| Test | Result | Evidence / limit |
|---|---:|---|
| Tourism offline unit tests | **8 passed, 0 failed** | `python -m unittest discover -s Gardeshgari-MCP/tests -p 'test_*.py' -v`; includes explicit-live guard, no expired/placeholder IDs, MCP SDK stdio listing and schema validation for all 15 tools, dynamic category ID → list_pages, invalid argument rejection, and correct `not_supported` / `not_found` status checks. |
| Shared Core regression suite | **43 passed, 0 failed** | Same Python 3.12 venv; `python -m unittest discover -s 'mcp core/tests' -p 'test_*.py' -v`. This was read-only execution; Core files were not edited. |
| Dependency consistency | **PASS** | Fresh venv; `pip check`: no broken requirements. |
| Tourism wheel build | **PASS** | Candidate wheel built and copied to `Gardeshgari-MCP/artifacts/`; size/hash in reproducibility report. |
| Install and import | **PASS** | Installed package metadata and actual import paths resolved inside isolated `.venv`. |
| MCP SDK / STDIO startup | **PASS** | Started twice as separate processes; both listed the exact same 15 Tourism tools. No bank tool was invoked during this restart check. |
| Live semantic tools | **NOT RUN** | Intentionally excluded by mission scope. Script now requires `TOURISM_LIVE_TEST_ACK=YES`, validates the tool contract, uses only same-run IDs, distinguishes statuses, and has configurable call timeout/budget. |
| Historical 20-question score | **NOT MEASURED** | Exact historical text unavailable; reconstructed draft needs owner approval; no live acceptance. |

The 43 Core regression results are fresh for this run; historical claims elsewhere were not reused as current results. `TOOL_DEFECT_MATRIX.json` records the historic 15-call outcomes separately and labels them historical.
