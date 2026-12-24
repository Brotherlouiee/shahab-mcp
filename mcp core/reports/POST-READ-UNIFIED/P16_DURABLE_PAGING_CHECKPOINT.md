# P16 durable paging — mission checkpoint and evidence ledger

## Scope and fixed references

- Branch: `mission/p16-durable-paging`; base/head at mission start: `9580b30e83538d68298df96346471c43fe69b472`.
- Scope: R28 durable checkpoint/resume across separate authorized runs, explicit Host authorization, provenance, dedup and recovery/cancel behavior. No public API, protocol, cap, timeout, budget, Q02, P08 or legacy-path change.
- C09.2 SHA-256: `4206cd134de80ef9b80289a2e9ee81142b41cafc4ecb6ce14b3873dfb1db4290`.
- F03.4 SHA-256: `86a91ba6ca368f14234375cd41ae4c18da45fa1cfdaedd2338d0839bde9dd600`.
- Original denominator remains 165 required / 3 N/A (73 previously linked, 92 previously unlinked); no acceptance status changed at start.
- Existing R28 evidence: `IMPLEMENTATION_R17_CHECKPOINT_05.md`; P11 integrated source evidence is in the merged PR22 branch at the base above. PR22 remains an untouched open draft.

## Start and preflight

- Workspace preparation preceded timer start; this elapsed interval is not measured. Timer started at `2026-12-22T16:50:58.031618Z`, store `/tmp/shahab-p16-durable-paging-timer.json`, token recorded in the local execution state.
- Initial `git clone` failed with `SSL certificate problem: self-signed certificate in certificate chain`. KG gate: `.agents/skills/bank-mcp-builder/SKILL.md` §“بازیابی دانش و دروازه اجباری در لحظه خطا”; actual error classified as transport trust configuration, not repository/service denial. `lookup_knowledge.py "durable resume pagination checkpoint" --limit 5` returned `FALLBACK_TO_TEXT` because graph/source hashes mismatch. Per guide §4, the graph was not used for conclusions; the actual text of `BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md` §4 and `SHAHAB_MCP_ENGINEERING_LESSONS.md` §§5/8 was read. The repo fetch succeeded when the configured proxy CA bundle was supplied to Git; no TLS verification was disabled. The subsequent clone is clean on the authorized mission branch. A direct `git push` then failed because this workspace has no GitHub CLI username credential (`could not read Username`); no insecure or credential-bypassing retry was made. Use the connected GitHub contents API for the authorized mission branch after local validation.
- Current source inspection confirms the residual: `run_plan` keeps page, `seen`, `known`, `rows`, and parent response only in call-local memory. Existing pinned start/progression/cycle controls remain intact. Host provider currently exposes `open_flow`, `close_flow`, `bind_step`, and dispatch accounting; no durable paging checkpoint seam is present.
- No code, tests, Q02 data, denominator, P08 artifacts, or PR22 files have been changed at this checkpoint.


- A later `git fetch` updated the remote tracking ref but lazy blob hydration during `git reset --hard FETCH_HEAD` failed because `GIT_SSL_CAINFO` was scoped to `fetch` only, not the subsequent reset-triggered fetch. Root cause is confirmed command environment scope; next read-only retry will set the verified proxy CA for the entire compound command. No source or remote ref was altered by that failed reset.


- Targeted command `python -m unittest tests_candidate.test_r17_paging -v` failed at test-module import (`ModuleNotFoundError: shahab_mcp_core`) because it omitted the source path. Read `.github/workflows/post-r17-implementation-probes.yml`: its supported source-runner pattern prepends `src`, `scripts`, and `tests_candidate` to `sys.path`. Use that exact project pattern for the targeted run; no dependency install is needed for this correction.


- With the workflow path pattern, import advanced but targeted tests stopped on `ModuleNotFoundError: soupsieve`. This is a missing locked test dependency, not a code assertion. Before install/retry, check the selected Python environment and permitted cache/artifacts against the existing lock and workflow; do not install an unpinned package.

## Implementation checkpoint (local commit b2e5acf; CI not yet run)

- Added a Core checkpoint envelope bound to bank/session, operation, canonical filters, contract/rule digest, prior run, committed page/cursor sequence, dedup rows, source references, parent response digest and the existing run expiry. Resume is accepted only from a fresh Host grant marked explicit and approved; it is validated before dispatch. Invalid grant/checkpoint does not fall back to page one. The resumed result returns only newly collected rows; source evidence identifies the prior run, prior committed row count and parent response digest without exposing the cursor.
- Added the internal ReadFlowProvider.commit_read_checkpoint seam and a reference Host/Provider implementation. The reference Host keeps checkpoint state private and requires explicit per-context resume intent; the test harness implementation is process-memory only, so persistence across a Host-process restart and production Host wiring remain unproven.
- Resumption currently fails closed for multi-step plans because transient prerequisite bindings/cookies are not checkpointed. This is a deliberate recorded GAP; no secret state is serialized. Existing in-run and legacy behavior was not redesigned.
- Added targeted cases for separate authorized runs with an independent literal record oracle, no unapproved resume, tampered checkpoint denial before dispatch, and valid/invalid initial optional cursor behavior. git diff --check and Python syntax compilation passed locally.
- Runtime test attempt: the documented project source-runner command reached ModuleNotFoundError: soupsieve; the selected Python 3.12.16 environment lacks both soupsieve and beautifulsoup4, and its pip cache has no local wheel. Existing lock pins soupsieve==4.1.3; existing GitHub Actions workflows install the project lock and are the available Linux/Windows test route. No unpinned package was installed and no result is claimed for the tests yet.
- The current patch has not received Linux/Windows CI or independent L3 review. Keep C09.2/F03.4 and R28 open; no acceptance statuses or denominator changed.


- Decision before dependency install: target criterion is executable R28/P11 paging regression evidence; witness needed is the exact source and historical paging suite on this branch. Existing cache has no locked wheels, while the checked workflow’s dependency set is pinned and tested. Use one isolated temporary Python 3.12 environment with the existing four lock files and no package version substitutions; if unavailable, stop local retries and use CI/record the gap.


- Installed the exact existing four-lock test environment into isolated `/tmp/shahab-p16-venv` with Python 3.12.16; installation completed successfully and includes `soupsieve==4.1.3`. No repository dependency or lock changed. This removes the prior local environment blocker; the next action is the targeted paging suite on the local tree matching code commit `184d90f808820542ec32e3575b5e81b7add34e3f`.


- First targeted suite result on the isolated locked environment: 12 tests discovered; 7 existing cases passed, while 5 new checks exposed test-fixture defects (wire rows used `code` instead of the configured source key `id`, default page count remained 3 in two cases, one assertion referenced an unimported `FILTERS`, and the optional-cursor fixture tried to remove a non-required schema property). No production source assertion failed in that run. Before retest, correct only these fixtures/assertions using the existing test contract; retain the exact existing regression cases.


- Second targeted run: 10 of 12 cases passed. Cross-run resume failed before its third request with SourceError `blocked`; source tracing shows the fresh Host flow did not restore the committed parent-response binding. The nullable initial-cursor case failed validation (`invalid_read_flow`) because the fixture does not yet match the current schema/codec contract. Before the next correction, inspect the existing Host bind-step parent rule and `validate_plan`/`encode_step` handling; then update only those two paths/fixtures and rerun the same targeted suite.


- Third targeted run: 11 of 12 cases passed, including the two-run continuation and optional valid cursor. The remaining negative test correctly failed during Host preflight (`validate_plan` rejects an integer initial cursor before entering the exercise body); the test incorrectly placed `assertRaises` around the later tool call. Adjust the test to assert the preflight rejection at context creation, then rerun the same suite once.


- Existing Host/read-flow regression suite ran 16 tests: 15 passed, one failed because the suite was launched without Python isolated mode. The test deliberately patches isolated mode for one branch, then expects the real outer process to be isolated before checking a bad policy pin; the current command did not use `-I`. Source confirms this is an invocation mismatch. Run only that test under the project's required isolated mode; do not repeat the 15 passing cases.


## Targeted test results (local Linux)

- Isolated pinned environment `/tmp/shahab-p16-venv`, Python 3.12.16.
- `test_r17_paging`: 12/12 passed, including independent-oracle two-run resume, no fresh Host approval, tampered checkpoint denial, and valid/invalid initial cursor.
- `test_read_flow`: 15/16 passed when invoked without `-I`; its one isolation-policy case was then run alone with the mandated `python -I` mode and passed. Therefore all 16 read-flow tests have passing evidence across those two exact invocations.
- Remaining required evidence is a repeatable Windows/Linux CI run tied to the final branch commit. Existing workflows do not trigger this branch/path for these tests; add one narrow P16-only workflow to run these two modules under the existing four dependency locks on Ubuntu and Windows.

## Next checkpoint

Implement the minimal internal Host/Provider checkpoint seam and explicit fresh-run resume authorization, add only targeted R28 tests with an independent sequence oracle, run targeted regressions and existing Linux/Windows CI where available, then update this ledger with exact commit/test evidence and any remaining GAP. No PR merge.

### Final scoped local regression — 2026-12-22

- Exact workflow command (Linux, Python 3.12.16; pinned lock dependencies in isolated `/tmp/shahab-p16-venv`): `python -I -B -c "import sys,unittest; sys.path[:0]=['src','scripts','tests_candidate']; suite=unittest.defaultTestLoader.loadTestsFromNames(['test_r17_paging','test_read_flow']); result=unittest.TextTestRunner(verbosity=1).run(suite); sys.exit(not result.wasSuccessful())"` — **29/29 PASS** (4.667s).
- Coverage includes two independent provider/run instances with independent literal oracle and exact combined order, explicit fresh Host resume, no implicit read/dispatch, digest tamper, expired checkpoint, session/operation/contract/context/rule mismatch, optional initial cursor and invalid cursor preflight. Existing test_read_flow regressions are included.
- Static checks: `git diff --check` and `python -m py_compile` on changed Python modules/tests — PASS.
- Code/test/workflow commit on mission branch: `dbb67492d4f99641054cb83cd0de2cfc59a100f4`. Linux/Windows workflow run queued at time of this entry; no cross-OS conclusion yet.
- Status remains **PARTIAL**: production Host-process durable persistence/wiring is not present in the available repository; the test Host persists only in-process. Restore also deliberately denies multi-step plans because their transient prerequisite bindings are not checkpointed. These are explicit gaps, not criteria or scope changes.


### Cross-platform CI and PR — final evidence

- Workflow `P16 durable paging`, run **51121652892**, head `dbb67492d4f99641054cb83cd0de2cfc59a100f4`: Ubuntu and Windows jobs both completed successfully. Each ran the isolated R28 paging + Host flow suite: **29/29 PASS** (Ubuntu 4.701s; Windows 11.591s). Existing pinned dependency installation and `pip check` passed on both.
- Draft PR **#37**, `mission/p16-durable-paging` → `mission/post-r17-valid-domain-implementation`, open and unmerged. PR22 was not modified.
- Final disposition: **PARTIAL**. The test Host seam validates fresh explicit authorization and checkpoint integrity across separate Providers/runs, but production Host-process storage/wiring and restart durability are not evidenced. Multi-step continuation also remains fail-closed because prerequisite transient bindings are not serialized. No claim is made for full R28, production durability, or L3.


### P16 remaining-gaps closure trace — 2026-12-22

**Disposition: PARTIAL — DEPENDENCY GAP.** The one-time authorized Host trace did not find a production implementation of the P16 provider seam or a permitted durable checkpoint store in the available Core sources.

- Core seam: `mcp core/src/shahab_mcp_core/authorization.py:133-146` defines `ReadFlowProvider`; `commit_read_checkpoint` defaults to denial. `mcp core/src/shahab_mcp_core/read_flow.py:171-194` obtains the provider only from `client.budget_authority`; there is no production Host binding in this repository. Repository-wide Python implementation search found the only concrete P16 provider in `mcp core/scripts/test_host_authority.py:727-765`, a test harness. Its `Host` owns `read_checkpoints = {}` at line 187 and handles checkpoint commit/consume/delete at lines 386-417 in that same process. This demonstrates test seam behavior only, not Host restart durability.
- Shahab Demo was inspected at PR #269 head `9d01867b725347c14765845b120fd738fce69ad7`. `backend/app/application/mcp_session.py` creates a request-scoped Host via `get.authority.Host` (line 362) and runs a separate child MCP worker; `backend/app/application/tunnel_session.py` keeps `AdviserTunnel.pending` process-local and clears it when retrieval ends. The call path is `AdviserRead → AdviserTunnel.retrieve → retrieve_mcp(SessionV2) → SessionV2._start/_issue → get.authority.Host`; no `ReadFlowProvider` or P16 `commit_read_checkpoint` is installed in this path. This is not evidence that P16 checkpoints survive Host restart. PR #269 was not modified.
- Multi-step state in Core: `read_plan.capture` stores step bindings in the run-local `stored[(step,to,name)]` map with TTL (`read_plan.py:976-1001`). Binding classes are PUBLIC, SECRET, or INTERNAL; every non-PUBLIC non-query value is tracked as secret, and `read_flow.scope_for` marks non-PUBLIC bindings sensitive. Additional per-run state includes the HTTP cookie jar (`read_plan.py` local `jar`), provider-injected authorization values, reusable step results, and prerequisite provenance. No inspected Host contract/store authorizes persisting or restoring these values. The `len(rule["steps"]) == 1` restore guard remains; secret state is not serialized and no session cookie or policy was added.
- No code or test changed in this closure pass, so the existing CI evidence remains applicable to the unchanged code commit `dbb67492d4f99641054cb83cd0de2cfc59a100f4`: run `51121652892`, Ubuntu and Windows each 29/29 PASS. Q02 hashes, denominator, P08, PR22 and PR269 remain unchanged.
- No further in-scope Core change can establish production restart durability or safe multi-step secret-state persistence without an actual Host implementation/store and its applicable authorization/storage contract. This is the prompt's stopping condition; no Host, storage service, policy, or secret serialization was invented.

## v1.3 — isolated PostgreSQL precondition (stage 1, 2026-12-24)

Owner approved an isolated test-only cluster; no Phase 1 database, credentials, data, services, migrations, or active runtime are used. PR37 source baseline `323c60b6eab9ede51a3d23765707fa0b29304ddd` was independently confirmed against the remote. Linux cloud checkout is a new clean clone on the P16 branch. No Phase 1 checkout/database is attached to this isolated execution.

- Debian-signed snapshot packages extracted into the private P16 workspace only (no system installation): PostgreSQL 17.12, dedicated cluster, role and `p16_checkpoint` database, loopback-only port 25437, independently generated SCRAM credentials outside Git. Target identity checked by current database, data directory and server port before mutation.
- Initial server launch failed because the sandbox denied Unix-domain socket creation. This was an environment-specific boundary, not a Core failure. The repository knowledge gate (`.agents/skills/bank-mcp-builder/SKILL.md`, REA-AUDIT index and network/process separation guidance) supports a distinct local transport check. Disabling only the test cluster's UNIX socket directory retained authenticated loopback TCP; retry succeeded. No TLS or phase-one settings were changed.
- Independent PostgreSQL stop/start and a new psql process confirmed that the explicit test-only database marker survived (`SHAHAB-P16-v1.3-ISOLATED-TEST-ONLY`). Normal isolated cluster shutdown followed. The test marker is not a checkpoint and does not establish AC01/02/17 or PostgreSQL checkpoint durability.
- Linux infrastructure precondition: PASS for this isolated cluster. Windows infrastructure and Host/provider integration: UNKNOWN pending direct evidence; production database architecture and live-bank acceptance remain outside scope. No new resource ceilings, retention policy or product dependency were set.

- Local documentation commit passed `git diff --check`; direct Git push had no username credential. The already-documented contents-API publication path was used instead (no credential probing or bypass).

## v1.3 — isolated PostgreSQL store adapter (stage 2, 2026-12-24)

- Added test-Host candidate storage adapter `scripts/p16_checkpoint_store.py`, isolated SQLAlchemy/psycopg test lock, and direct `tests_candidate/test_p16_postgres_store.py`. No active Backend composition or Core public contract changed. It requires explicitly provided PostgreSQL engine/target identity and refuses mismatched database marker/port/data directory before limited schema creation; no ambient product database settings. PostgreSQL session advisory lock prevents concurrent leases and releases on connection/process death. Transactional digest compare-and-swap and consumed tombstone preserve expiry and reject stale/extended/tampered state. Payload encryption uses existing cryptography with independently provisioned test key (no key in Git); Host must validate semantic provenance and authorization prior to commit. This does not authorize storage of raw bank credentials or arbitrary sensitive prerequisite state.
- Real PostgreSQL Linux tests: first targeted run 3/3 PASS (0.474s); final after bounding subprocess readiness 3/3 PASS (0.424s). Independent writer subprocess killed while holding lease; second connection denied concurrent lease before kill, recovered exact checkpoint after termination, verified cursor absent in ciphertext, rejected stale CAS, consumed checkpoint and rejected replay. Wrong-target migration, expiration, tamper and expiry extension rejected.
- Supplementary actual PostgreSQL stop/start in same isolated cluster: separate Python process committed an encrypted synthetic checkpoint before shutdown; another Python process restored the expected page and consumed it after restart. PASS for the store adapter only. Test database shut down normally. SQLAlchemy 2.1.10, psycopg 3.3.11 and PostgreSQL 17.12. Test-only pins isolated from Core/product dependencies. No existing product SQL settings or data accessed.
- AC01/AC02/AC17 remain UNKNOWN for the actual Host/provider path until the store is composed with the real Host and live authorization. This milestone does not close R28 or establish production readiness. Windows tests remain pending.

## v1.3 — opt-in actual Host, single-step fresh-session continuation (stage 3)

- Independent `DurableHost` candidate subclasses the existing concrete `Host` and uses its actual `Provider`/IPC, route/bind/reserve/record/settle, and policy checks; no changes to the operational Backend or default Launcher. A trusted composition-only binding identifies actor, continuation and new session, and explicitly links the prior session/run. The Core's internal Host grant accepts this fresh-session link, retains the legacy same-session form, validates the old exact rule/content digest, and never extends the original checkpoint expiry. No public MCP inputs or tool schemas changed.
- Host-only encrypted accounting metadata pins prior consumed requests/bytes and caps to remaining cumulative resources, without resetting or changing generation receipts. Successful Host reservation is durably fenced before being released to the worker; loss before the next commit denies ambiguous replay. Known denied requests do not create a fence. Existing resource, authorization, settlement and response commitments remain active; a full product C02 binding and cumulative multi-step resource acceptance still require evidence.
- Actual Linux test with two independent Host processes, PostgreSQL and verified local TLS/wire peer: writer returned expected first two records, was forcibly killed, distinct new Host/run/session restored only record 3. Literal oracle matched [1,2,3], no duplicate/missing row, request counts 2 + 1 and both settled, continuation provenance retained. Missing fresh resume, other actor, reduced cumulative budget, and consumed replay denied with zero dispatch. No bank was contacted.
- First run: 16/16 PASS (1 actual Host test, 3 store tests, 12 existing paging cases automatically discovered through an import; 5.522s). Refined dispatch fence placement and explicit test discovery; final focused run 5/5 PASS (1 actual Host test, 4 store tests, 4.403s), including ambiguous-fence denial. Previous store restart test remains evidence for its then-tested adapter; final Host/database restart, multi-step PUBLIC/SECRET state, kill during commit, P08/P11 regression, and Windows evidence remain pending. A candidate is not the active product; no production readiness claimed.

## v1.3 — multi-step continuation with explicitly approved reconstruction (stage 4)

- Added narrowly scoped internal trusted Host `read_rebuild_v1` admission of the exact prerequisite step sequence. Only explicitly admitted read-only prerequisite shapes are reconstructed; ordinary/legacy flows are unchanged and unapproved recovery remains fail-closed. Fresh Host validates the exact prior rule and previous/new session. Core commits only the ordered prerequisite IDs and a commitment to explicitly PUBLIC captured values, never cookie/nonce/credential values or hashes of non-public bindings. Fresh prerequisites execute through existing Host policy, budget and response validation; mismatch in PUBLIC reconstruction denies before next page dispatch. The original checkpoint expiry remains a ceiling. Opaque cursor portability with changed secret state and unverified dynamic/transition shapes are not assumed or accepted.
- Actual local TLS/Host/PostgreSQL first multi-step run 0/3: fixture put POST-only wire on GET; existing `validate_plan` rightly rejected before network. Knowledge ledger and concrete validator inspected; changed only local peer fixture to use independently verified TLS GET while keeping POST wire unchanged. Second run 1/3: SECRET reacquisition PASS, PUBLIC fixture omitted the pre-existing enum allowlist; `read_plan.py` PUBLIC validation inspected, only fixture schema corrected (no control weakened). Third run 2/2 PASS: PUBLIC reacquisition and changed PUBLIC precondition cancellation; 5.008s. Expanded sensitive case to acquire both fresh synthetic nonce and secure cookie on second run, peer verifies current nonce/cookie and exact pages, checked decrypted checkpoint and all retained fixture files/result for absence of raw nonce. Focused sensitive case PASS (2.475s). All use distinct real Host processes, actual PostgreSQL, actual TLS peer, independent expected record order, no bank or operational Backend.
- Scope evidence: two-step PUBLIC and SECRET/Cookie reacquisition under exact admitted rule; missing reconstruction authorization blocked before dispatch, changed PUBLIC data blocked before the next page, resulting records exactly 1,2,3. Other complex/opaque sensitive state recovery paths remain unproven, not promoted. Final relevant regression and Windows/CI evidence remain pending; no product state storage policy or TTL/resource ceilings altered.
