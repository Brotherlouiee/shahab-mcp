# C05 local retest plan — only the remaining live gates

## Purpose and safety boundary

This is a bounded, read-only retest plan for the live items that remain unresolved in cloud evidence. It does not authorize crawling, POST, login, bank operations, TLS changes, bypassing controls, or following redirects. This cloud mission did not send a live bank request. Use the approved local network/proxy context only after the owner grants the existing official-network permission. Record process-level egress telemetry separately; the HTTPX guard alone is not OS-wide proof.

## Exact inputs

- PR6 source/ref to retrieve: `mission/c05-cumulative-architecture` at the published SHA stated in the PR6 delivery manifest.
- Tourism Profile/source only, read-only: PR3 `mission/gardeshgari-independent-remediation` SHA `59768dd94d186ee09b270f7a95525f74644cd3f8`, `Gardeshgari-MCP/config/bank_profile.json` and `Gardeshgari-MCP/src/bank_project/`.
- Candidate shared Core Wheel: `mcp core/dist/shahab_mcp_core-0.2.5.dev7-py3-none-any.whl`, SHA-256 `7e19ee7164940666f575f1d405938e47a0912e953bb06d234a545fb515e3758e` (44,314 bytes). Stable 0.2.4 and dev6 are not substitutes.
- C05 previously observed official source URLs (maximum two):
  - `https://www.tourismbank.ir/fa/general_content/45609.html`
  - `https://www.tourismbank.ir/fa/page/50904.html`
- HTTP method GET only; TLS verification true; automatic redirect following false; one request per exact URL for the first pass; no other host or path. Stop on any unexpected URL/method, TLS error, 3xx, auth wall, rate limit, or guard rejection. Never fetch the link destination from L07.

## Prepared environment and collector

Reuse an already prepared isolated Python 3.12 environment and exact locked third-party versions; do not recreate/download dependencies unless that environment is demonstrably unavailable. In a temporary copy/worktree, do not install the Tourism distribution metadata that pins Core 0.2.4; run its `src` package with `PYTHONPATH` from the copy and install only the candidate Wheel with `--no-deps`. This avoids changing PR3 or its published dependency pin. If a disposable clone of the prepared environment already contains the `bank-tourism-mcp` distribution pin, remove only that distribution from the disposable clone (never the original environment), then run `pip check`; do not alter any lock or pyproject. Confirm import metadata/version/path.

The earlier collector's failure was caused by JSON aliases being used as Python model attributes. Use the tested helper from PR6: `from scripts.c05_sdk_collector import serialize_call_result`; then `captured = serialize_call_result(result, provenance=mode)`. The Python fields are `result.is_error` and `result.structured_content`. Set `mode="live_tls_get"` only after the same run's HTTPX guard log confirms exact allowed GETs, TLS verification true, and response status; otherwise use `unknown`. For replay pass `offline_mocktransport`. This collector tag is application-level evidence only, not process-wide egress proof.

Use `mcp core/scripts/c05_sdk_collector.py` for the Python SDK field mapping. In the prior archived runner, replace `getattr(result, "isError", ...)` and `getattr(result, "structuredContent", ...)` with `serialize_call_result(result, provenance=...)`; use `offline_mocktransport` only for replay and `live_tls_get` only when the same run's egress log proves the allowed HTTPS GET and TLS. Keep output JSON UTF-8. Do not infer freshness from the Core response alone.

The existing archived harness design can be used in a disposable copy: its child process wraps `httpx.Client`, permits only the two exact GETs above, caps each URL at one request, uses `verify=True`, disables redirect following, rejects injected transports, and writes a request log. This guard controls HTTPX only. Add OS-level process-isolated egress capture in the authorized local environment; if unavailable, record L09 as UNVERIFIED and do not claim no other process traffic.

## Commands and assertions

From a new temporary checkout/worktree (no fixed drive/path):

```powershell
# Resolve an unused temporary directory and add read-only source worktrees at exact refs.
# Install only the already-locked requirements into the prepared isolated environment if absent.
python -m pip install --no-deps "<PR6 worktree>\mcp core\dist\shahab_mcp_core-0.2.5.dev7-py3-none-any.whl"
python -m pip check
python -I -c "import importlib.metadata as m, shahab_mcp_core; print(m.version('shahab-mcp-core')); print(shahab_mcp_core.__file__)"
python -B "<PR6 worktree>\mcp core\scripts\verify_wheel.py"
python -B "<local C05 evidence copy>\run_mcp_capture.py" "<new output directory>" "<Tourism copy>\config\bank_profile.json" "<Tourism copy>" "<PR6 worktree>\mcp core\src"
```

The captured run must report SDK 2.3.0 over real STDIO, exactly 15 tools, and correct Python SDK model fields. The first current-page calls are the two exact GETs. Then, within a separately bounded same-run MCP session and without refetching the source, call only the impacted controls: `tb_digital_systems` without filter; `tb_digital_systems(platform=mobile)` to preserve configured/unsupported semantics; `tb_search(query="چک صیادی")`; `tb_services` then `tb_service_details` using only the returned ID; a negative `tb_search` query; and `tb_digital_systems` after one server restart. Do not add guessed names/URLs. Keep exact call inputs, SDK results, response code points, source hashes/timestamps and egress log. On any cache result, classify it as cache/index evidence, not live absence.

Acceptance: candidate annotations may appear only when the explicit generic label + independent banking context + official allowlisted host conditions pass; every candidate remains `unverified_candidate`, no candidate destination fetch occurs, and no system/service relation is created without the exact Profile identity and relation witness. A new live result must be based on the observed response body and semantic assertions, not HTTP 200 alone. If no qualifying official anchor exists, zero candidate is acceptable and no system absence claim follows.

## Stop and return

Save UTF-8 sanitized tool output, SDK serialization, exact SHA-256 of captured bodies (not the raw body in a public report), source times, final URL/status/TLS, and both application-level and OS/process-level egress evidence. Remove user/device paths, proxy URL/userinfo, tokens, cookies, private bank data, and raw body from the public summary. Keep raw material local under the approved retention policy. Return only the sanitized evidence to PR6 or a separate authorized evidence update. C05 live acceptance remains PARTIAL until L02/L03/L04/L05/L07/L08 are resolved with valid positive/negative evidence and L09 has process-level coverage; this plan does not claim completion.
