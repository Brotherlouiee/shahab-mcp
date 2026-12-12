# TASK-4.1 Package 4 — current closure status

## Current — ready for final owner acceptance (2026-12-12)

P4-G1/G2/G3/G5/G6 PASS; P4-G4 PARTIAL technical with approved NONBLOCKING ST-G4 exception; P4-G7 NOT_EVALUATED pending owner final acceptance/merge/release. Cloud readiness DEP 15/15 across prior preflight and owner-supplied fresh session audit; Windows basic live GET retrieval PASS for both Saman and Tourism, with source hashes checked by owner. Raw local files not transferred to ChatGPT; no claim of independent execution, full online 15-tool/20Q acceptance or semantic Gold. Offline EV 8/8, 62 assignments and 53 unique test IDs preserved. See [final report](TASK-4.1-P4-FINAL-MIGRATION-AND-CLOSURE-FA.md), [fresh session](fresh-primary-session-audit-2026-12-12.json), [Windows evidence](windows-live-core-0.2.5-evidence-2026-12-12.json), [deployment matrix](deployment-primary-session-checks.json), [gate matrix](gate-matrix.json). GOLD_PENDING remains independent. PR #15 open/draft; no merge/tag/release. **All following sections are historical and superseded for current status.**

## Historical — stable acceptance evidence reconciled (2026-12-12)

**8/8 EV groups, 62 criterion-to-test assignments, 53 unique IDs** reconciled against actual CI at `8a566dfb31bf72a1c2a0bb84007810f26b3bb1dd`. See [test-ID evidence](stable-0.2.5-ci-criterion-reconciliation.json), [crosswalk](integrated-acceptance-crosswalk-current.json), [gates](gate-matrix.json). No official frozen runner invocation on stable claimed. ST-G4 technically NOT_EVALUATED, accepted owner exception NONBLOCKING. Only Cloud persistence (correct ref, publish, fresh primary session) remains technically open. Final owner acceptance and merge/tag/release pending; GOLD_PENDING separate. **All sections below are historical snapshots superseded for current status by this section.**

**Status: GRAPH_AND_LOOKUP_OWNER_ACCEPTED_ST_G4_OPEN / PARTIAL.** PR #15 remains OPEN and draft. Final package acceptance, merge, Tag and product release remain pending. The material below “Historical preflight snapshot” is retained for audit only.


## Owner acceptance and documentary reconciliation — 2026-12-12

The owner explicitly accepted the final graph, operational lookup (Q45/46, A39/40, N52/52), and current S09 mapping (Lessons 89/107 and Playbook 129; historical line 87 and oracle bytes unchanged). P4-G3 is PASS. The earlier zero-field statement was incorrect: 147 stale current witness labels were individually matched to unique final directed relations with exact source locators, resulting in 146 EXTRACTED and 1 INFERRED; historical labels retained, zero obsolete current labels remain. The original 26 rows remain unchanged; six explicit frozen Package 2 aggregate gate records EV-G1–EV-G6 are added separately (32 displayed rows, no double-counting). Their offline statuses are supported by the pinned runner exit contract and successful Linux/Windows CI at a293273; raw per-gate CI artifacts were not independently downloaded. GOLD_PENDING is separate. ST-G4 remains BLOCKED until real fresh-session activation is evidenced. P4-G1/G4/G5 remain PARTIAL; P4-G2/G3/G6 PASS; P4-G7 NOT_EVALUATED. No final package acceptance, merge, Tag or release. The previous report/ZIP is an immutable historical snapshot; the current gate matrix, crosswalk and audit supersede its affected assertions.

## Historical closure evidence (tested head `8081c9c5b9b16c07041be5adb6d1b23cd434e8ef`)

- **P4-G1:** PARTIAL; canonical skill structure passes; ST-G4 fresh runtime activation is blocked by read-only Codex state.
- **P4-G2:** PASS; both approved parent documents are unchanged and exact manifest hashes match.
- **P4-G3:** READY_FOR_OWNER_REVIEW; final graph has 170 nodes / 200 directed relations / 3 hyperedges, preserving baseline 87/82/1. Final operational lookup: Q 45/46, A 39/40, N 52/52; all 46 CLI runs exited 0 with `VERIFIED_FILES_LOOKUP`; zero item-level regressions. Graph semantic acceptance and S09 mapping remain owner decisions.
- **P4-G4:** PARTIAL; revision-13 skill synchronized and structurally validated at SHA-256 `b611d5d4a4b24ae99945ecb120ce894f0819803f897fdeafd2d752ac4a88dc94`; fresh-session activation is BLOCKED.
- **P4-G5:** PARTIAL; current 26-row crosswalk covers TK01–TK08, EV01–EV08, ST-G1–ST-G6 and Package 1 aggregate G1–G4. related final-head CI is green; ST-G4 remains open.
- **P4-G6:** PASS for technical candidate `0.2.5`, SHA-256 `4cd098be9cb949653ca207fe4e3f2345320b52ecab1fbd87f637a26b7e8ed391`. Historical `0.2.5.dev13` stays frozen for replay and `0.2.4` stays rollback. No Wheel input, lock or listed consumer changed in this closure.
- **P4-G7:** NOT_EVALUATED; owner acceptance and separate merge/Tag/release approval are pending.

GitHub Actions readback at `8081c9c`: Core run [48871769521](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/48871769521), Package 3 run [48871769483](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/48871769483), acceptance harness [48871769425](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/48871769425), all successful. These runs are for the exact skill/manifest synchronization head; ST-G6 current-head CI is PASS.

Canonical evidence: [gate matrix](gate-matrix.json), [26-row integrated acceptance crosswalk](integrated-acceptance-crosswalk-current.json), [skill sync record](skill-sync-change-log.json), [Wheel impact inventory](wheel-impact-inventory.json), [ST-G4 blocker evidence](st-g4-final-status.json), [retrieval smoke evidence](graph-audit/skill-knowledge-smoke.json), [validator and CI results](closure-validation-results.json), and [immutable evidence index](closure-evidence-index.json). Final RCFIX raw/score and graph hashes remain unchanged and are listed in the gate matrix.

**ST-G4:** Codex CLI `0.172.0-alpha.2` exists, but this executor's Codex home is not writable. Only `codex --version` was run; no fresh Codex session or skill invocation occurred. Preserve `BLOCKED_CODEX_RUNTIME_STATE_DB_READONLY`. Owner's next test is a genuinely fresh authorized session with writable managed state, explicit activation of the exact skill SHA above, and frozen behavioral evidence linked to PR15.

**Open owner decisions:** semantic acceptance of the final graph; acceptance of the S09 locator mapping (current Lessons 89/107 and Playbook 129, historical line 87 retained); whether to accept the package with ST-G4 open; skill-to-plugin conversion if desired; final acceptance; merge/Tag/product release. `GOLD_PENDING` remains a separate live-bank semantic status; no bank calls were made.

## Historical preflight snapshot (superseded; preserved for audit)


- Repository: `Brotherlouiee/shahab-mcp`.
- PR #14 is merged at `30161663d420aeb547db62fe3c92002369ef3caf`; both that SHA and PR #15's reported head are ancestors of the current checkout.
- PR #15 remains OPEN and draft, base `main`, branch `evidence/task4-1-r4-status-scope-20261208`, head `b1bccd27b32fb0ac9da13f3b81e7d1979b7e9005` (verified from GitHub before this correction commit). No merge, force push, or parallel PR was made.
- Execution environment: Linux, Python 3.12.14.
- Existing Wheel candidates: `0.2.5.dev13`, SHA-256 `c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9`; stable rollback Wheel `0.2.4`, SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`. No `0.2.5` stable candidate is present in the checked source metadata.

## Graphify

Graphify CLI `0.9.125` is already installed in the selected workspace at `/workspace/.tools/graphify/bin/graphify`; invoking `--version` succeeded. The package is `graphifyy==0.9.125` and its local cache is under `/workspace/.tools/graphify`. The executable directory is not on the default `PATH`, so invoke it by absolute path or prepend `/workspace/.tools/graphify/bin` for a command. Reinstallation was unnecessary.

The tracked graph manifest records `graphify_command: null`; it records Playbook input SHA-256 `9c1ef86943c151e4135a3438acdbc96b2b5aad312fda06c589152b2407ef3968`, while the current tracked Playbook hashes to `1af7cf87e4121b08aa6c457b24b616d0709eac3443b0cd8fac31ba486d0dd712`. The engineering-lessons hash matches (`0e4ce7652623684e28687f06eb44fa8ee96cba5fecad53e85fadf96fae442581`). The graph and manifest were left untouched.

Correction: the parent documents are available in the workspace. The latest `main` copies are in `mcp core/docs/`, and byte-identical copies are in the Stage 1 evidence handoff. Their current hashes were checked above. The Stage 1 checkpoint nevertheless records that owner-approved final master versions were still pending. Thus the issue is not file access; the workspace evidence does not designate which available copy is the final approved handoff. I previously described this as the files not being supplied, which was inaccurate.

Correction: the installed Graphify Codex guide and its extraction specification were read. They explicitly allow the host agent to perform semantic extraction when no API key is configured; Bedrock is not required. The CLI is installed and callable, and the host-agent extraction path is available. An isolated temporary extraction/build was used to confirm the workflow, but it is not a deliverable: the mission requires the owner-designated final approved revisions of both source documents, and the checkpoint does not designate those revisions. The tracked graph and manifest remain unchanged. No AWS/Bedrock setup is needed for Graphify.

## Gate matrix

| Gate | Status | Direct basis / open dependency |
|---|---|---|
| P4-G1 baseline and stage 3 | PARTIAL | PR14/main/PR15 ancestry confirmed. Historical matrix remains frozen; ST-G4 requires a fresh final-skill invocation in writable state and is not newly evidenced here. |
| P4-G2 knowledge integrity | BLOCKED | Both current canonical files are accessible and their hashes match the Stage 1 repository snapshot. The checkpoint says approved final master versions remain pending; no approval designation or replacement version is recorded. Existing files were preserved; no rewrite was made. |
| P4-G3 MCP graph | BLOCKED | Graphify CLI and host-agent semantic extraction are available. The approved final input revision is not designated in the checkpoint, so the temporary exploratory result was not promoted. Existing graph/manifest mismatch stays open; no hand-built or substitute graph was created. |
| P4-G4 skill and retrieval | BLOCKED | The final approved skill/source pairing and validated current graph are prerequisites for retrieval acceptance. Fresh-session activation criterion ST-G4 and current graph retrieval remain unevidenced. |
| P4-G5 integrated acceptance | PARTIAL | The frozen `TK01–TK08`, `EV01–EV08`, `ST-G1–ST-G6` history is available in the PR15 evidence bundle, but it was not reclassified as fresh execution. Current Linux/Windows and PowerShell 5.1/7 acceptance remains unevaluated; ST-G4 and GOLD remain open. No live bank requests were made. |
| P4-G6 stable Wheel 0.2.5 | BLOCKED | Current source remains `0.2.5.dev13`; stable `0.2.5` requires the final docs/graph and pinned source before reproducibility, manifest, consumer migration, and cross-platform install checks can be validly run. `0.2.4` remains intact. |
| P4-G7 owner release/merge | NOT_EVALUATED | Owner approval is required; PR15 remains a draft and was not merged or released. |

## Consumer inventory (current dev13 references)

The repository-wide search found dev13/hash consumers in:

- `mcp core/scripts/new_bank.py`, `mcp core/template/acceptance_20q_plan.json`, `mcp core/acceptance/package2_runner.py`;
- `.github/workflows/package3-template-reuse.yml`, `.github/workflows/acceptance-harness.yml`, `.github/workflows/core-step04-windows.yml`;
- `mcp core/tests/test_package3_template_reuse.py`, `mcp core/tests/test_package2_real_wheel.py`, `mcp core/tests/test_generator.py`, `mcp core/tests/test_task041_selected_destination_stdio.py`;
- `mcp core/acceptance/PACKAGE2_EVALUATION_FREEZE.json`, `mcp core/acceptance/PACKAGE2_EVALUATION_FREEZE_V2.json`, `mcp core/acceptance/PACKAGE2_RESULT.schema.json`, `mcp core/acceptance/README.md`;
- `mcp core/pyproject.toml`, the existing project manifest, package checkpoint/traceability files, and historical acceptance/evidence records.

References to stable `0.2.4` remain separate and must not be downgraded or rewritten as current `0.2.5` consumers. This inventory records the current graph of references only; it does not migrate consumers.

## What was and was not done

Verification covered PR15/PR14/main state, the frozen evidence bundle and matrices, the repository-wide dev13 search, knowledge-source hashes, the graph manifest/hash mismatch, Wheel hashes, and Graphify's installed guide, extraction specification, version, and CLI. A temporary exploratory semantic extraction/build was run outside the repository; it was not promoted or treated as accepted graph evidence because the final approved source designation is unresolved. No tests, wheel build, application or canonical-source edit, bank request, artifact download retry, release, or merge were run. Existing tracked work remains preserved.

## چه کنیم؟

P4-G2 through P4-G4 and P4-G6 need the owner-designated final source revisions identified; the files themselves are present. Graphify requires no API key here: its installed guide permits host-agent semantic extraction. Once the approved source revisions are designated, regenerate the graph with Graphify CLI and update its manifest, then proceed with the frozen acceptance and candidate-wheel sequence. Keep P4-G1/ST-G4 and P4-G5/GOLD explicitly open until direct evidence exists. PR15 must remain draft until technical acceptance; P4-G7 remains owner-controlled.

- `GRAPH-SEMANTIC-AUDIT-AND-RETRIEVAL-2026-12-09.md`: گراف candidate، حفظ baseline، تطبیق معنایی و قیاس retrieval؛ P4-G3 باز است.

- بستهٔ قابل دانلود از Shahab Artifact: [گراف و شواهد ممیزی](https://github.com/Brotherlouiee/shahab-artifact-exchange/releases/download/shahab-artifact/TASK-4.1-P4-GRAPH-AUDIT-2026-12-09/74067722-2692-55c9-bf30-331fbdfb06da/TASK-4.1-P4-GRAPH-AUDIT-2026-12-09.zip). اندازه، SHA-256 و رسید: `artifact-delivery-receipt.json`.
