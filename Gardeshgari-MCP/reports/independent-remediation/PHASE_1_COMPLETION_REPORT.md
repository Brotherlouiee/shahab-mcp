# Phase 1 completion report — Tourism MCP independent remediation

## Completed

- Audited Core v0.2.4, all 15 tool contracts and implementations, Core tests and knowledge references, Tourism Profile/adapter/package, sanitized acceptance evidence and PR #1 artifacts.
- Used `lookup_knowledge.py` for targeted recall and checked retrieved claims against the actual lesson/playbook and implementation. Both graph-input SHA-256 values match the existing graph manifest. Graph content was not modified or regenerated.
- Produced a 15-tool defect matrix, four-layer architecture audit, Core-only change proposals, exact-20-question baseline status and REA dependency register.
- Repaired Tourism's explicit live runner: historical deadline and seeded placeholder IDs removed; strict opt-in; required tool list/schema capture; same-run IDs for dependent calls; honest skip state when no ID is available; response status/provenance capture; configurable time budget and call timeout.
- Added independent setup/build scripts, exact dependency lock, project README, offline tests, candidate Wheel and SHA-256 manifest. Root README records the Tourism project; root ignore rules preserve the Wheel artifact while excluding generated `dist` and local environments.
- Created and installed the package in a fresh Python 3.12 Linux virtual environment; `pip check` passed. MCP SDK/STDIO started twice and reported the exact 15 tools on both restarts. Final security-pattern scan found zero credential, personal-email, or local-user-path matches in project text.
- Tests: Tourism offline suite 8/8 passed; Core regression suite 43/43 passed. No live Tourism request or bank tool call was made.
- Candidate package `0.1.0` was built as an initial development artifact, not final operational acceptance. The 20-question draft is explicitly unapproved and non-equivalent to history.

## Not done by design / remaining gates

- No REA installation or analysis, new site investigation, selectors, Tourism-specific classification, branch route, or feed route was created.
- No live tool or 20-question run occurred. The historic score 146/200 is not validated/comparable in this work.
- No Core code, Core skill/docs/graph/Wheel, Saman files, or old Tourism archive were changed or copied.
- The exact historic questionnaire and license/ownership evidence for all published project material were not available. Review project licensing before calling the package an operational public release.
- Windows PowerShell setup was reviewed but not executed; only Linux/Python 3.12 was verified.

## Owner decisions / inputs before mission 2

1. Approve or replace `acceptance/proposed_20q_v1.json`; provide the exact historic test if it exists elsewhere.
2. Review the Core proposals in `CORE_CHANGE_PROPOSALS.md`; no Core changes are included here.
3. Provide authorized REA/site evidence for each entry in `REA_DEPENDENCY_REGISTER.json`, especially services/categories, branches, feed, document relations and digital-service evidence.
4. Confirm the license/redistribution terms for Tourism source and public package metadata.
5. Authorize a separate bounded live acceptance after review; no live request is implied by this PR.

## GitHub state

All deliverables are published on `mission/gardeshgari-independent-remediation`. PR #3 is open and unmerged: https://github.com/Brotherlouiee/shahab-mcp/pull/3. PR #1 remains open, draft, unmerged and unchanged. The PR base is `main`; the branch starts at PR #1's final experiment commit, as required, so the PR comparison includes that unmerged baseline as ancestry. The final remote head is `b3ca6446bf822792cc7e027ea53ba0f571652e68`. The GitHub-retrieved Tourism tree matched the local tree; all 39 Manifest entries verified with zero mismatches, and the retrieved Wheel SHA-256 matched the candidate. PR #3 remains open and unmerged. Review the PR's displayed file delta with that dependency in mind.
