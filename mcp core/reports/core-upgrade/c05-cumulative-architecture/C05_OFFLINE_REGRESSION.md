# C05 offline regression and package validation

## Source and package under test

- PR4 baseline source: `d8cb89b1009617800aa2886fa545370b8a12aad1`.
- Candidate source in this PR6 commit: changes to `banking.py`, `content.py`, tests, and the two C05 helper scripts; PR6 remains based on PR4.
- Runtime metadata: `0.2.5.dev7` (new candidate). Stable `0.2.4` SHA-256 remains `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`; prior `0.2.5.dev6` SHA-256 remains `22ae932ed6e66b67c53639056472db09afeae59319a6182d92d0c8dc4efb46c3`.
- New Wheel: `shahab_mcp_core-0.2.5.dev7-py3-none-any.whl`, 44,314 bytes, SHA-256 `7e19ee7164940666f575f1d405938e47a0912e953bb06d234a545fb515e3758e`.
- Python 3.12.16, MCP SDK 2.3.0, Linux x86_64, disposable copy of the already prepared environment. The original prepared Tourism environment and PR3 source/Profile were not modified. Its copied bank package distribution was removed from the disposable clone because it pinned stable 0.2.4 while the candidate Wheel was intentionally 0.2.5.dev7; no dependency pin or lock was changed. `pip check` then passed.

## Executed commands and results

Working directory: `mcp core/` in a temporary PR4 source snapshot. Executed with the isolated environment interpreter (the path is relative to `mcp core/`):

```bash
../.venv/bin/python -m pip check
../.venv/bin/python -I -c "import importlib.metadata as m, shahab_mcp_core; print(m.version('shahab-mcp-core')); print(shahab_mcp_core.__version__); print(shahab_mcp_core.__file__)"
../.venv/bin/python -B scripts/verify_wheel.py
SOURCE_DATE_EPOCH=0 ../.venv/bin/python -B scripts/build_core_wheel.py
SOURCE_DATE_EPOCH=0 ../.venv/bin/python -B scripts/build_core_wheel.py
../.venv/bin/python -B scripts/c05_regression_runner.py
```

Recorded durations (UTC, 2026-12-04):

| Stage | Start–end UTC | Duration | Result |
|---|---|---:|---|
| `pip check` | 18:11:52.167–18:11:52.592 | 0.424 s | 0 broken requirements |
| isolated import-origin/version | 18:11:52.592–18:11:52.675 | 0.084 s | metadata/runtime both 0.2.5.dev7; import from disposable venv site-packages |
| Wheel verifier | 18:11:52.675–18:11:56.425 | 3.750 s | PASS; 15 source modules match; metadata, RECORD, isolated install/import checked |
| deterministic build 1 | 18:11:56.425–18:11:58.340 | 1.915 s | PASS; SHA above |
| deterministic build 2 | 18:11:58.340–18:12:00.452 | 2.112 s | PASS; byte-identical, same SHA |
| complete Core unittest suite | 18:12:00.452–18:12:16.404 | 15.952 s | 78 run, 0 failures, 0 errors, 0 skipped; 30 subtests, 0 subtest failures |

The full suite includes C01–C09 tests, HTTP/TLS/GET/allowlist/redirect and size limits, cache/freshness/provenance, registry and restart, generator, all-tool SDK/STDIO, relation rules, the new candidate and collector regressions. The all-tool STDIO scenario lists and calls all 15 tools across two server starts. All HTTP responses in synthetic tests are from test transports, not bank sites.

## Focused acceptance evidence

- Candidate classifier test: four contextual positive labels (Persian/ZWNJ, Arabic character variants, and English aliases) and seven negatives (generic term, FAQ/news/guide, insufficient context, nonofficial target, English FAQ). Results 4/4 candidate-only and 7/7 rejected.
- Minimal Profile integration: one candidate annotation; no verified system and no destination call. The only mock GET is the configured source page.
- Three synthetic bank Profiles reuse shared classification without bank-specific digital-system rules; each has isolated state.
- Service relation: exact Profile service URL plus source context creates a witnessed edge; URL mismatch leaves the edge absent.
- SDK collector regression uses real `mcp` 2.3.0 `Tool` and `CallToolResult` model objects. Python attributes are `input_schema`, `is_error`, and `structured_content`; output JSON aliases are `inputSchema`, `isError`, and `structuredContent`. Persian success content and an error result both round-trip. Provenance is explicit (`offline_mocktransport`/`live_tls_get`/`unknown`), never inferred from the SDK result.
- Identical archived Tourism replay before/after used the same two body hashes: `4bdd5a447b5845867e73e0d2bdf591e7d46bb1a6313b839cd754333db6939f21` and `16f806453efa466f3542a056dd9c8f7edd2c45a2b456ec646f131ddc8baad32f`. Both runs used SDK 2.3.0/STDIO, exposed 15 tools, returned 0 systems and 116 references (94 official-page links, 22 unverified external references), and performed exactly two HTTPX MockTransport GETs. Candidate count remained 0. The after-record's response-level `freshness=live` is not live provenance: harness mode is `offline_mocktransport`; the mismatch is called out rather than accepted as live data.

## CI

The PR6-specific Windows workflow installed the exact dev7 Wheel, passed `pip check`, confirmed import version/origin, ran the Wheel verifier, and executed the complete suite. GitHub Actions run #31 (`47399027615`) passed on source commit `72f6c701512b6490188ceedd207d767e7a8b526d`: Windows Server 2025, Python 3.12.10, 78 passed, 30 subtests passed, zero failures/errors/skips; run duration 75 seconds (18:33:39–18:34:54 UTC), with pytest completing in 19.13 seconds. The Linux results above independently passed 78 tests and 30 subtests. This evidence covers offline CI only; it does not establish live bank acceptance. No live bank request was made.
