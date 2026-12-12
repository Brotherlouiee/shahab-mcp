# P4-G3 final graph review — technical status

**Status: PARTIAL; P4-G3 remains OPEN.** This package is prepared for independent owner audit. It is not a final acceptance, merge, tag, or release approval.

## Candidate and approved-source identity

- Branch/PR scope: PR15 continuation; draft remains required until the technical and owner gates close.
- Graphify: CLI `0.9.125`; no install/update or backend change during this work.
- Candidate graph SHA-256: `dfb5ec803cc697eee068a9ed1fd6f6c719c33ee7dc0c6b8dd49b944dfef496a9`.
- Approved lessons source SHA-256: `50be67fa94713df28c3d56b671434dd1a73b7b5f80d70110101d3bbb41d9a089`.
- Approved Playbook SHA-256: `ed214c8e49ebc70182f27ca4ff8c0b1afafdbafc3d502c0b2b103fccf376aa86`.
- Neither parent document was edited.

The pre-correction candidate manifest contained stale `preservation.candidate_graph_sha256` `c8717ba5a8c62b840d134bd3857e103b54722b26fe07355433905bf46e344c24`; the active manifest now matches the candidate JSON's actual SHA-256. The previous 150-node candidate and its original manifest are retained separately in the audit package.

The candidate has 170 nodes, 200 directed relation records, and 3 hyperedges. It preserves every historical baseline node ID (87), every historical directed relation signature (82), and the baseline hyperedge. The old `public_mcp_tool_surface` source anchor was rebased to the current Playbook table (`7,109-125`); the historical anchor `7,84,86,90-104` remains recorded. The two new synthesized hyperedges have source anchors and are explicitly marked `INFERRED` at 0.85 confidence, with their synthesis rationale retained.

The G1/G2/G3 distinction node was corrected from a misleading Lessons locator (`251-253`) to the actual proposition at line `254`; its old locator remains in `historical_source_location`. Its `distinguishes` relation now cites lines `249,254`. The sitemap tool node's current Playbook source locator is line `111`; the prior `L106` evidence locator is retained as historical.

## Source extraction and semantic review

The document extractions now contain 116 concepts, 77 directed relations, and 2 source hyperedges. The complete crosswalk has 195 records covering every extracted concept, relation, and hyperedge. Exact synonyms map to historical IDs; similar concepts remain separate. Three additional extracted concepts merge into existing IDs only where the proposition is an exact synonym.

The source-line census accounts for all 504 lines: 264 lines cite candidate graph propositions, 239 are structural or non-propositional lines, and 1 is source revision metadata. This is a locator census, not a semantic pass. The claim-by-claim support review remains open; every referenced proposition, directional relation, and crosswalk classification still needs independent comparison to the cited source. The audit explicitly records this limitation.

The frozen S09 oracle expects current line 87 for “failure vs absence.” In the current lessons document line 87 concerns conflicting financial fields; the relevant current locator is line 89, alongside lines 107 and Playbook line 129. The historical query and oracle were left unchanged. This stale anchor is recorded for owner review rather than silently rewritten.

## Preservation and graph structure

- All 87 historical node IDs and all 82 directed relationship signatures remain present.
- No dangling or missing endpoints, no hyperedge member errors, and no self-loops remain.
- Five endpoint pairs intentionally retain distinct relation types in the JSON source graph. Graphify’s installed query projection is a `DiGraph`, so its traversal collapses those 5 relation variants to one adjacency per pair. The JSON retains all relation records and provenance. This CLI projection is an open acceptance limitation; the Graphify backend was not modified.
- The source audit distinguishes locator presence from semantic support; the previous `unverified source anchors: 0` measure only describes mechanical locator resolution.

## Retrieval results

The same 28 frozen natural queries were run at depth 1 and budget 1800 through the installed Graphify CLI on the recorded baseline, prior candidate, and final candidate:

The raw CLI output, query, expected and matched source anchors, return code, output hash, and budget decision for all 84 graph runs are retained in `graph-audit/historical-retrieval-comparison.json`. The exact prior candidate JSON and its original manifest are included so the run can be independently repeated.

| Graph | Queries with ≥1 expected source hit | Queries covering all expected anchors | Anchors matched | Over-budget queries | Mean nodes |
|---|---:|---:|---:|---:|---:|
| Baseline (87 nodes) | 28/28 | 26/28 | 38/40 | 13/28 | 19.64 |
| Prior candidate (150 nodes) | 28/28 | 25/28 | 37/40 | 16/28 | 27.75 |
| Final candidate (170 nodes) | 28/28 | 25/28 | 37/40 | 17/28 | 30.54 |

Every final native query returns at least one expected source anchor, but only 25/28 queries cover all of their expected anchors (37/40 anchors), equal to the prior candidate and below the baseline's 26/28 (38/40). The final graph is broader and exceeds the budget one more time than the prior candidate (17 versus 16), with a higher mean node count (30.54 versus 27.75). This source-completeness and budget gap blocks P4-G3.

A separate operational helper was tested with only natural query text. It first uses native Graphify ranking, then reduces seeds/depth if the native output exceeds the CLI budget. It normalizes Persian/English terms, uses graph-derived vocabulary plus generic bilingual synonyms, deduplicates by stable node ID while keeping provenance, and falls back to direct reads of the two approved documents when graph evidence is ambiguous or too small. It contains no hard-coded test questions or expected IDs, and does not alter Graphify.

- 28 historical cases: 27/28 cases satisfy all frozen source anchors; the remaining S09 oracle contains an obsolete Lessons line 87. The current relevant locations (Lessons 89, 107 and Playbook 129) are documented separately; the frozen suite itself was not changed.
- 10 GQ scenarios: 10/10 essential-target coverage; GQ09 covers all 4 required targets.
- 8 additional paraphrase, combined, negative, ambiguous, Persian/English, and multi-hop scenarios: 8/8 essential-target coverage, including the DNS/TLS plus quota case and the frozen-package/Wheel/Gold distinctions.
- No helper Graphify query exceeded the 1800-token CLI budget; compound queries use a 1200-token Graphify sub-budget to reserve room for cited source excerpts. This is a CLI estimate/cap; model token telemetry is `NOT_MEASURED`.
- Across the 46 helper runs, compact JSON responses total 487,371 characters and the largest response is 12,883 characters. These measured output lengths are not model-token counts. The 1800-token operational acceptance limit cannot be independently certified without token telemetry, so no claim is made that the combined Graphify-plus-source response is below 1800 model tokens.
- A native query can still return broad, duplicate-adjacent neighborhoods and the helper can miss targets in two new scenarios. Those are recorded in the raw suite, not hidden by a larger budget.

The main repetition causes found were (1) broad native seed selection that unions large neighborhoods and may exceed budget, (2) highly connected concepts and repeated neighborhood overlap, and (3) relation-variant collapse in Graphify’s DiGraph projection. The helper tests show complete essential-target coverage for the GQ and new scenario sets, but native budget regression, unmeasured total model-token cost, and unresolved semantic audit prevent closure.

## Required before P4-G3 can close

1. Complete independent proposition-level review for all graph nodes, directed relationships, hyperedges, and synonym/synthesis mappings against both approved documents; correct any unsupported, stale, or mislocated claim.
2. Resolve the S09 stale anchor in a separate semantic oracle/reconciliation record while leaving the frozen historical suite byte-for-byte unchanged.
3. Resolve the native final retrieval budget regression and the 5 same-endpoint relation-variant projection collapses without increasing the 1800-token budget or altering the Graphify backend.
4. Re-run native baseline/prior/final and helper suites on the adjudicated final graph; require source coverage, essential target coverage, no unnecessary duplicates, and no over-budget results.
5. Independently validate graph and package manifests and review the downloadable package. Owner review/acknowledgment remains pending.

The review package includes the graph JSON/Markdown/manifest, extraction files, complete crosswalk, source-line audit, preservation matrix, raw helper suite, native comparison, helper source, usage command, and a proposed standalone skill patch. The canonical skill and source parents remain unchanged.
