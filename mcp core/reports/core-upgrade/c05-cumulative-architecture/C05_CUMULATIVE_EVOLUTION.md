# C05 cumulative evolution and handoff

## Cumulative state

This PR6 update continues from the PR4 stable Core baseline and earlier C05 reports. It does not modify PR4/main, PR2, PR3/Tourism, Saman, the skill, master knowledge documents, knowledge graph, stable 0.2.4 Wheel, or prior dev6 Wheel. PR6 stays Draft/open and targets PR4. The dev6 Wheel was used as the before-package reference; new candidate source is versioned as dev7 and packaged separately.

## Changes in this checkpoint

- Shared `banking.py`: versioned generic candidate classifier for contextual mobile/internet banking labels, returning only unverified candidate metadata.
- Shared `content.py`: annotate an existing public link only when no configured named Profile rule already determines or conflicts with identity; preserve source evidence; no destination fetch or registry system/relation creation from candidate.
- Tests: multilingual positive/negative set, minimal Profile, official-host/context requirements, no destination request, rule conflicts, three isolated synthetic Profiles, service relation positive/negative, real SDK fields/Unicode/error, and all-15 SDK STDIO behavior over two restarts.
- `scripts/c05_sdk_collector.py`: corrected transfer helper reading SDK Python attributes (`is_error`, `structured_content`) and writing explicit transport provenance. This does not modify Core SDK wire contracts.
- `scripts/c05_regression_runner.py`: deterministic full-suite runner with passed/failed/skipped/subtest counts.
- Version advanced only to `0.2.5.dev7`; stable 0.2.4 and dev6 remain unchanged; deterministic dev7 Wheel added.
- Windows workflow updated only on the PR6 branch to install dev7 and execute on PR6 push.
- `AGENTS.md` is copied byte-for-byte from PR5 revision 10; no competing knowledge-gate text was introduced.

## Measured outcomes and limits

- Synthetic fixtures: 4/4 positives and 7/7 negatives behaved as expected. Three toy Profiles reused the general classifier without bank-specific system-rule copies. These are not real-bank benchmark metrics.
- Same two archived Tourism bodies before/after: 15 MCP tools, 116 refs (94/22 split), 0 verified systems, 0 candidates in both runs; exact hashes unchanged. The candidate rule did not produce new assertions from non-qualifying evidence.
- Full Linux suite: 78 tests, 0 failed/errors/skipped, 30 subtests, 0 failures. Wheel builds twice were byte-identical; verifier, installed version/import origin, and `pip check` passed.
- Actual customization time, real-world precision/recall, and saved bank-specific code are NOT_MEASURED.
- Process-wide egress capture is incomplete in the cloud environment. A real network namespace could not be created because the host rejected `unshare --net` with `Operation not permitted`. HTTPX MockTransport is not OS-wide isolation.
- C05 live acceptance remains PARTIAL. This mission made zero live bank requests and did not run the 70-minute Tourism development test or KG-A01..14.

## Review and next gates

1. Review the additive candidate field and dev7 Wheel in PR6; do not merge automatically.
2. Windows CI run 47399027615 (#31) passed on exact source SHA `72f6c701512b6490188ceedd207d767e7a8b526d` (78 tests, 30 subtests; 0 failed/errors/skipped). The workflow now watches code, test, build, lock and workflow inputs, so reports-only closeout does not create redundant test runs.
3. Perform the bounded, owner-authorized local C05 retest in `C05_LOCAL_RETEST.md`, with exact Wheel SHA and process-level egress evidence. Keep the run GET-only and do not follow redirects.
4. Update the two knowledge source documents and regenerate the graph only in a separate owner-authorized knowledge-maintenance task. Proposed sections and graph lifecycle direction are in `C05_ARCHITECTURE_ROOT_CAUSE.md`; this PR does not write master knowledge/graph files.
