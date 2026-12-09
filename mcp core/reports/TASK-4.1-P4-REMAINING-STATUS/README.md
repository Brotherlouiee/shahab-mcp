# TASK-4.1 Package 4 remaining work — status

**Status: PARTIAL / BLOCKED_INPUT.** This is an independent preflight record for PR #15. It does not claim Package 4 acceptance, a new test result, a new knowledge revision, a regenerated graph, or a stable `0.2.5` Wheel.

## Verified baseline

- Repository: `Brotherlouiee/shahab-mcp`.
- PR #14 is merged at `30161663d420aeb547db62fe3c92002369ef3caf`; both that SHA and PR #15's reported head are ancestors of the current checkout.
- PR #15 remains OPEN and draft, base `main`, branch `evidence/task4-1-r4-status-scope-20261208`, head `dd0847560604f91d6cbf1d0787c103e3a3fdeeab`. No merge, force push, or parallel PR was made.
- Execution environment: Linux, Python 3.12.14.
- Existing Wheel candidates: `0.2.5.dev13`, SHA-256 `c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9`; stable rollback Wheel `0.2.4`, SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`. No `0.2.5` stable candidate is present in the checked source metadata.

## Graphify

Graphify CLI `0.9.125` is already installed in the selected workspace at `/workspace/.tools/graphify/bin/graphify`; invoking `--version` succeeded. The package is `graphifyy==0.9.125` and its local cache is under `/workspace/.tools/graphify`. The executable directory is not on the default `PATH`, so invoke it by absolute path or prepend `/workspace/.tools/graphify/bin` for a command. Reinstallation was unnecessary.

The tracked graph manifest records `graphify_command: null`; it records Playbook input SHA-256 `9c1ef86943c151e4135a3438acdbc96b2b5aad312fda06c589152b2407ef3968`, while the current tracked Playbook hashes to `1af7cf87e4121b08aa6c457b24b616d0709eac3443b0cd8fac31ba486d0dd712`. The engineering-lessons hash matches (`0e4ce7652623684e28687f06eb44fa8ee96cba5fecad53e85fadf96fae442581`). The graph and manifest were left untouched.

The mission prompt requires the *final, approved* versions of both parent knowledge documents before regenerating the graph; those final handoff inputs were not attached. The current graph build also requires the configured semantic backend described by Graphify's extraction process. No supported Graphify backend credential is present in this environment. Historical records already document a missing `OPENAI_API_KEY`; no installation or extraction retry was made. CLI availability is therefore resolved, while semantic extraction remains blocked.

## Gate matrix

| Gate | Status | Direct basis / open dependency |
|---|---|---|
| P4-G1 baseline and stage 3 | PARTIAL | PR14/main/PR15 ancestry confirmed. Historical matrix remains frozen; ST-G4 requires a fresh final-skill invocation in writable state and is not newly evidenced here. |
| P4-G2 knowledge integrity | BLOCKED | Approved final canonical inputs for `SHAHAB_MCP_ENGINEERING_LESSONS.md` and `BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md` were not supplied. Existing files were preserved; this agent did not rewrite them. |
| P4-G3 MCP graph | BLOCKED | Graphify CLI is installed, but final source inputs and semantic backend are unavailable. Existing graph/manifest mismatch stays open; no hand-built or substitute graph was created. |
| P4-G4 skill and retrieval | BLOCKED | Requires the final approved skill revision plus the final parent documents and graph; none can be inferred from historical files. |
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

Read-only verification covered PR15/PR14/main state, the frozen evidence bundle and matrices, the repository-wide dev13 search, knowledge-source hashes, the graph manifest/hash mismatch, Wheel hashes, Graphify's installed version and CLI help, and environment backend presence. No tests, extraction, wheel build, application or canonical-source edit, bank request, artifact download retry, release, or merge were run. Existing work remains preserved.

## چه کنیم؟

P4-G2 through P4-G4 and P4-G6 await the approved final knowledge files and final skill package in the task workspace; semantic graph extraction additionally needs the Graphify backend authorized for this environment. Once those inputs are supplied, continue this PR branch, regenerate and validate only through Graphify CLI, then run the frozen acceptance and candidate-wheel sequence. Keep P4-G1/ST-G4 and P4-G5/GOLD explicitly open until direct evidence exists. PR15 must remain draft until technical acceptance; P4-G7 remains owner-controlled.
