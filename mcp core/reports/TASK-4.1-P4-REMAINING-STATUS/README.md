# TASK-4.1 Package 4 remaining work — status

**وضعیت فعلی: P4-G3 از نظر فنی آمادهٔ بازبینی و پذیرش مالک است؛ پذیرش مالک هنوز pending است.** PR15 باز و draft باقی مانده است.

> **یادداشت تاریخچه:** متن پیش‌پروازِ زیر پیش از اصلاح معنایی نهایی نوشته شده بود. موارد `BLOCKED_INPUT`، گراف دست‌نخورده، هش گراف قدیمی و وضعیت artifact آن، snapshot تاریخی همان مرحله‌اند و با گزارش نهایی زیر تکمیل/جایگزین شده‌اند؛ سوابق قبلی حذف نشده‌اند.

- گزارش اصلاح نهایی: `P4-G3-FINAL-SEMANTIC-CORRECTION-2026-12-11-fa.md`.
- گراف نهایی SHA-256: `42c514009eb5639837bcb3caf6f45fe0b29cfe8d713a017a6e22661bb7c53f7d`.
- validator: `PASS`; ۶۱/۶۱ شاهد گره و ۱۵۸/۱۵۸ شاهد رابطه تعیین‌تکلیف شده‌اند؛ baseline ۸۷/۸۲/۱ حفظ شده است.
- بستهٔ فعلی روی Shahab Artifact: [دانلود گراف و شواهد نهایی](https://github.com/Brotherlouiee/shahab-artifact-exchange/releases/download/shahab-artifact/TASK-4.1-P4-G3-SCOPE-CLOSURE/214a3d53-a36c-5aef-bccb-4821ed008985/TASK-4.1-P4-G3-FINAL-SEMANTIC-CORRECTION.zip), Asset ID `866491918`, size `538042`, SHA-256 `ed5a7b15a85c5c8e286b5901fe944a8256c5174942ddf5cb938f35721f29306f`, `hold=true`.
- ادغام، Tag و انتشار انجام نشده‌اند و به تأیید مالک نیاز دارند.

**تاریخی: PARTIAL / BLOCKED_INPUT.** متن زیر snapshot پیش‌پرواز همان مرحله است.

## Verified baseline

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
