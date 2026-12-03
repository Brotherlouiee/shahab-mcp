# Architecture audit

## Current layers

| Layer | Observed state | Finding |
|---|---|---|
| Universal Core | Core v0.2.4: MCP server/contracts, HTTPS source, generic parsers, registry, evidence/cache | Mostly shared and reusable. Some bank-shaped contracts and service defaults live here; keep stable until approved Core proposal. |
| Banking Domain Extension | No separate package/layer exists. Some bank vocabulary/classification is embedded in Core. | This is the main architecture gap for multi-bank scale: shared banking relations/classification should be reusable but separately governed from universal transport/parser mechanics. |
| Bank Profile | `config/bank_profile.json` | Correct home for official domains, explicit routes, runtime limits and observed selectors. Current multiple category labels on one URL expose the Core identity collision. |
| Bank Adapter | `src/bank_project/adapter.py` | Empty extension subclass. Correct future home for Tourism-specific parsing only after source-backed fixtures exist. |
| Package / runtime | `src/bank_project/__main__.py`, `pyproject.toml` | Correct thin entrypoint; external profile preserves Core/package separation. |
| Evidence / acceptance | sanitized reports, historical 20-question plan, scripts | Historical data is not a fresh acceptance run; exact 20-question wording is missing. Test harness needed stronger ID, status and provenance controls. |

## Verified architectural gaps

- `branches` and `rss` are not configured in the Tourism Profile; Core therefore cannot provide positive source-backed results through those routes.
- `digital_systems` returns published links as unverified references, not verified platform identities or live service capabilities.
- `documents` associates documents with a service only when the corresponding Core support exists; the inspected Core implementation reports this association as unsupported. Supported formats are extension-based; MIME/content validation is a Core proposal, not changed here.
- Search operates over registered content; `whole_site_search=false` is consistent with the no-crawler boundary. It is not a web-wide search.
- Categories seeded from one identical URL can collide in the Core URL-keyed registry when represented with different semantic category keys. This is a shared-Core design issue; recorded as a proposal only.
- A valid detail/read test must use an ID returned from a preceding listing in the same isolated run and must verify source provenance and semantic fields.

## Rules for next implementation

Keep Core as the only knowledge/engineering reference. Keep project-specific rules in the Tourism Profile/adapter and project docs. Never vendor Core, duplicate its skill/knowledge graph, import the old tourism project/archive, or broaden routes by guessing. Resolve the 20-question baseline and source-backed category/selector facts before live acceptance. The independent PR contains project-scoped test/reproducibility changes and proposals only.


## Four-layer assessment

Responsibility separation and Core reuse are strong for transport, HTTPS allowlists, bounded responses, provenance, parsers and the MCP server. Dependencies flow Profile → Core runtime and Adapter → Core abstractions; no second graph or copied Core exists. The missing Bank Domain Extension means banking classifications/relations have no first-class shared home, while domain terms/defaults partly sit in universal Core. This creates a multi-bank change-coordination risk. It does not justify moving unverified Tourism logic into Core. Registry/state is bank-scoped, JSON-atomic and restart-aware; evidence/cache is bounded. Tool contracts are explicit and SDK registration verified. The packaging dependency is now reproducible in the tested Linux environment. The main scale risks are category identity coupled to URL and missing typed entity relations.

## Coverage scope

Core's 43-test suite exercises profile/allowlist/TLS redirect policy, source/evidence/cache/replay, registry isolation/restart/concurrency, parser fixtures for services/documents/FAQ/RSS/news/contacts, generator, acceptance workflow and MCP stdio. This mission re-ran all 43 successfully. Tourism before this branch had no committed offline test suite; its previous live runner made all 15 calls but included unresolved IDs and did not provide semantic scoring. New Tourism tests cover runner safety and offline SDK/schema/status behavior, not bank content. No line-coverage percentage was collected.
