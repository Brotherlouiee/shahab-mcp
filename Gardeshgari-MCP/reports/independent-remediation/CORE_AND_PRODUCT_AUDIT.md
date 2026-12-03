# Core and Tourism product audit (independent, offline)

**Baseline:** repository `main` `7a0cefbf64c8efc424abf4c8c5c08c1c7fb84628`; review baseline PR #1 head `7414c1d433268ada9a570360ac0f1058fa3259ad`. This report is an independent review; PR #1 remains open, draft, and unchanged. Core v0.2.4 remains the shared runtime.

## Findings

1. The project is currently a thin Core consumer: `src/bank_project/adapter.py` only subclasses `GenericBankAdapter`; the Profile is the source-specific behavior. This is a valid boundary for a profile-driven pilot, but means the package itself has no Tourism-specific parser/adapter logic.
2. The Profile explicitly configures public GET routes for home, service catalog, digital, contact, documents, news and FAQ. It has no `branches` or `rss` route. `loans`, `accounts`, and `deposits` all currently point at the same service catalog URL. This proves configuration, not that page contents support all those classifications.
3. Core's registered tool set is 15. It exposes explicit status values, source references and warnings. “Tool returned” must not be conflated with “bank data recovered”: `partial`, `not_found`, `not_supported`, and `blocked` are distinct non-success outcomes.
4. Existing historical live evidence records 15 calls: 6 `ok`, 2 `partial`, 5 `not_found`, 2 `not_supported`; 37 service results. Those are historical observations only. They are not re-run in this mission and do not establish current availability.
5. The previous all-tools script had a fixed, already-expired deadline and seeded page/category/service/document IDs with literal `unresolved` placeholders. It could not establish successful dynamic list-to-detail chains; it also lacked semantic acceptance scoring. The runner is now explicit opt-in and uses IDs observed during the same run. No live call was made here.
6. The prior exact 20-question acceptance text could not be located. The tracked file contains headings/arguments marked `HISTORICAL_HEADINGS_ONLY_EXACT_TEXT_UNVERIFIED`; those are not an authoritative questionnaire and cannot support an acceptance score. Any future replacement needs owner approval.
7. The existing recorded Core regression summary says 43 tests passed, but this mission does not treat that historical report as a fresh run. Fresh offline verification is reported separately.

## Boundary / source evidence

Core contracts and behavior were inspected in `mcp core/src/shahab_mcp_core/contracts.py`, `catalog.py`, `content.py`, `parsers.py`, `profile.py`, `registry.py`, and `source.py`. Project-specific facts were read from the Tourism Profile, adapter, live runner and prior sanitized acceptance artifacts. Shared Core files and other bank folders were not modified. No browser crawler, recursive link traversal, POST, login, banking action, REA operation, or live Tourism request was performed.

## Third-party and privacy

The package declares the shared Core dependency and otherwise uses Python/MCP SDK dependencies. No Tourism project/Core license file or third-party notices were present in the inspected tree. Installed metadata identifies several direct dependencies as MIT/BSD, but no complete dependency license inventory exists; ownership and redistribution rights for project/Core content remain unverified. Existing reports are sanitized versions; this work adds no credentials, personal data or raw network captures. License review remains a release gate.
