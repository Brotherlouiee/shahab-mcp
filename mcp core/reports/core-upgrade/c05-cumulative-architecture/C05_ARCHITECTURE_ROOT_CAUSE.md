# C05 cumulative architecture review — evidence-bounded handoff

Date: 2026-12-04. Offline review only; no bank network calls were made.

## Integrity and provenance
- Local-capture RAR SHA-256: ccfed7f9bc1f50808aa505d9f86d46d77b43c2df7540ff10c93e2049cadabadc (116,860 bytes); inner ZIP matched 3676fd9dc0e2409a9225f6cb025bfab2d9cee28be87520b231d42bfce568ad5b; its 16-entry manifest matched.
- Live-acceptance RAR SHA-256: fb956d4ed79043c6e00811c51d9e9b3cdce41a689f9891d89b53d998269f11e5 (4,983,453 bytes); inner ZIP matched 4f569920538b388c4aa801978178c8b31edddf8227932525e8a691d6af9a84bf; delivery manifest matched 57/57, 904,549 expanded bytes. No archive scripts were executed; raw payloads and venv were not published.
- Package captures differ; counts 83,116,136 are not joinable. Stale BLOCKED report header is followed by successful continuation; structured result: 3 PASS, 6 PARTIAL, 1 NOT_SUPPORTED_EVIDENCED.
- Baselines: PR4 d8cb89b1009617800aa2886fa545370b8a12aad1; PR3 59768dd94d186ee09b270f7a95525f74644cd3f8 (differs from historical), PR2 2a2ccdd743f6d7312e7af02ea5023fd5ff4a6438; main 7a0cefbf64c8efc424abf4c8c5c08c1c7fb84628. PR5 untouched.
- Wheel 0.2.5.dev6 SHA-256 verified: 22ae932ed6e66b67c53639056472db09afeae59319a6182d92d0c8dc4efb46c3; checked source copies matched.

## Root cause and layers
In `src/shahab_mcp_core/banking.py`, `BankingConfig.digital_system_rules` defaults to empty. In `src/shahab_mcp_core/content.py`, `_digital_systems` creates a system entity only when explicit Profile anchor/context rules match. No configured banking rules therefore yields zero system entities by design; links remain unverified. It does not prove the bank has no system.

Captured candidates do not support naming a real system: 131/136 anchors had no explicit system term; the five remaining included generic “بانکداری الکترونیک”, a public third-party information portal and a card FAQ page. A generic “سامانه” cannot establish ownership, destination or capability. No captured item supports a positive identity claim.

The service-system relation needs an existing service, matching Profile rule, exact configured service URL and required terms in source context. With no valid system/source evidence, missing relation is not itself a defect. The recorded same-host 302 was not followed; destination/capability unknown.

| Layer | Evidence-bounded responsibility |
|---|---|
| Core | Shared transport, parsing, evidence records, registry/relation mechanics |
| Shared banking contracts | Profile schemas and conservative rule application; generic candidate vocabulary absent in inspected path |
| Profile | Bank-specific routes, labels, system names/types, evidence terms |
| Adapter | No adapter defect proven |

A shared candidate-only stage is an architecture gap relative to the new goal, distinct from conservative verified-entity behavior. No code change is included because A01–A17 regressions were not completed.

## Collector/freshness
Supplied collector uses camelCase `isError`/`structuredContent`; companion replay/current Core tests use Python SDK `is_error`/`structured_content`. Payload loss is attributable to supplied collector, not established as Core defect. Correct serialization and test before live use.

Fixture freshness “live” describes mocked HTTP success, not test provenance. Record provenance in harness metadata; no compatible Core defect proven. HTTPX interception is not OS-wide egress assurance, a proof limitation, not evidence of unauthorized traffic. The execution ledger has a line with concatenated JSON objects; do not silently repair or cite as valid JSONL.
