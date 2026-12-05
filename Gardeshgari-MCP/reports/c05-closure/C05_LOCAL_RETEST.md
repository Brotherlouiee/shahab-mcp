# C05 local retest protocol

Use the already prepared compatible Tourism environment; do not reinstall dependencies or change pins. No fixed drive path is assumed.

## Preconditions
- Obtain explicit official authorization for any network test and use the approved signed-in-user proxy bridge documented by T08; do not export or print proxy credentials.
- Confirm TLS verification remains enabled, redirects are not automatically followed, and requests are GET-only.
- Checkout PR3 branch `mission/gardeshgari-independent-remediation` at reviewed head `9deeb027413c101370dd2460f5f7a26477cc1438` plus the C05 closure commit from this branch. PR4 reference Wheel: `mcp-core==0.2.5.dev6`, SHA-256 `22ae932ed6e66b67c53639056472db09afeae59319a6182d92d0c8dc4efb46c3`. Do not modify dependency pins as part of this retest.
- Use only the 10 source IDs L01–L10 and their criteria in `C05_TEST_MATRIX.json`; no new live-bank scope.

## Commands
```powershell
python --version
python -m pip show mcp mcp-core
python -m pip check
python -m pytest -q Gardeshgari-MCP/tests/test_stdio_offline.py
python Gardeshgari-MCP/tests/live_stdio_smoke.py
```
Run the live smoke only after the preconditions above and with the test's documented read-only safeguards. Do not run `live_all_tools.py` unless its exact source list and GET-only behavior have been reviewed and the acceptance scope authorizes it.

For each required L02/L03/L04/L05/L07/L08/L09 gap, record UTC timestamp, test ID, exact tool/arguments (redacting free text only if personal), cache freshness, source URL, method, TLS verification, status, elapsed time, redirect decision, evidence hash, and result. For L02, preserve only sanitized, rights-compatible HTML evidence needed to evaluate each candidate's visible name and href; do not collect cookies, authorization headers, browser state, or unrelated page data. Never follow the 302 destination without a separate approved criterion.

L09 requires process-scoped egress capture (destination host, method, timestamp and status only; redact IP if unnecessary; never capture credentials/body). Assert only approved configured GETs and zero POST/login. If capture is incomplete, report PARTIAL, not PASS.

Expected results: verified positive capabilities require direct official evidence; `not_found` from cache remains inconclusive; unsupported Profile platform does not prove bank absence; no system/service edge without a verified target and same-witness relation evidence; restart retains stable IDs; no unverified destination is fetched. Publish sanitized results and hashes to GitHub only. Time cap for this retest: 20 minutes; stop on first blocked authorization/network/security condition and record it rather than retrying broadly.