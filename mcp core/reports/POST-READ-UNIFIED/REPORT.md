# SHAHAB POST READ UNIFIED · 0.2.7.dev10

**PARTIAL · PENDING_INDEPENDENT_REVIEW · PENDING_OWNER_LIVE**

PR20 started this revision at `5f31cc4aa647822921a97ddbd2ad1f981adce7b1`. Build commit `ded5be67d6afea7cc9e2d115ce4b75f0f70493d8` contains the product, wheel, owner ZIP and candidate tests. Subsequent report changes include supplementary Linux TLS and registry probes. See [CI for the build](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/49551748843) and [job snapshot](v3/ci.json). All three workflows at ded5be6 succeeded. All four Core jobs passed, including both candidate SDK and historical steps on Windows and Ubuntu. Subsequent reporting commits have separate CI runs and no product, wheel or candidate suite changes. The build job cannot certify additional probes under reports.

The owner amendment authorizes development without a frozen executable contract. Q02 remains unassessed. There is no independent L1, L2 or L3 verdict, contract pin, PR21 release check or owner acceptance. PR21 stayed at `07f109b3b94479182326d40d4b2ebf292a47bf30`. The trusted validator SHA-256 was `ace4507e421d078f1b65f7f01034c171e126cb7437ae6c01632b8dce127a230f`. Nothing was merged, released, tagged, promoted to stable or sent to a bank.

## Scope and evidence

|Population|PASS|FAIL|PARTIAL|BLOCKED|NA|NOT_RUN|UNVERIFIED|
|---|---:|---:|---:|---:|---:|---:|---:|
|153 detailed|0|0|34|3|3|0|113|
|15 macro|0|0|13|0|0|0|2|

All 168 design body hashes matched the supplied inventory. The required denominator stays 165. Only C09.3–5 retain their historical exclusion. PARTIAL denotes targeted implementation or evidence with outstanding behavior checks. UNVERIFIED includes inherited methods with insufficient current trace. A related passing method does not establish all assertions, combinations, lanes or detection effectiveness. Zero FAIL at row level conveys no accepted verdict on unsuccessful executions. The table does not count missing individual behavior runs. C07 remains required.

- [Detailed matrix](COVERAGE_MATRIX.json), [macro matrix](v3/macro.json) and [human view](COVERAGE_MATRIX.md) preserve IDs, design hashes, paths, actual method IDs, raw line numbers, open boundaries, historical links and related source controls. Some historical implementation locations are legacy shorthand. [Inputs](v3/inputs.json) record the owner files and all six reference hashes. The original dev5 matrix, report and evidence remain in the base Git tree.
- [Linux candidate](v3/full10.txt) ran 177 methods in 201.516 s. [Historical](v3/reg10.txt) ran 147 in 124.255 s. Both exited 0 and all 324 method results were checked individually in [outcomes](v3/outcomes.json). [147 identities](v3/compare10.json) matched the historical list exactly, including order. [63 old test files](v3/historic-blobs.json) retained their Git blobs. Q07 still needs scope and runner review. The historic dev5 environment variable selects the existing test branch, which reads the current scripts/post_candidate.py. No stable selector changed.
- [Tool registry and ZIP](v3/registry10.json) compares all 15 installed ToolSpec names, descriptions and field schemas against the original dev5 Git object and dev5 wheel. The comparison includes defaults, nullability, types and required fields. SDK calls are exercised separately by test_unified_stdio. The rebuilt ZIP matched byte for byte. Each of its 65 unique members matched the build commit.
- The existing pair runner printed 1131 pairs and 252 cases. Its denominator has no independent approval for U09. This leaves the full compatibility matrix, high-risk interactions, seeded property inventory and platform evidence open.
- [Source controls](v3/fault10.json) contain isolated detached commits based on the build SHA, full diffs, SHA-256, commands, exit codes, unchanged test IDs and both logs. All 13 controls produced an assertion failure after a successful baseline. They cover gzip, CBOR order, cursor continuation, GraphQL error retention, record ordering, Thrift sequence, cookie slot selection, Burlap arguments, decimals, cookie order, partial range, owner completeness and connection reuse. Mutant commits were local only. Reproduce by applying each stored diff separately at the build SHA with the recorded PYTHONPATH and a dev10 Python environment. The prior dev8 cookie-order control raised a wrapped exception and receives no detection credit in [fault8b](v3/fault8b.json). The later direct cookie test is separate. Independent frozen fault coverage remains outstanding.
- [Supplementary codec probes](v3/probes10.txt) checked the RFC 8742 vector with system libcbor 0.10.2, every sequence prefix, ten canonical values, malformed data, 256 seeded exact decimals with 256 escaped duplicate keys, and all 696 proper prefixes of seven independent replies. [dev9](v3/probes9.txt) raised 35 unexpected TypeErrors inside Apache Thrift JSON. Dev10 checks complete JSON framing before typed decoding. The installed build passed the unchanged probes. [Java reference provenance](../../tests_candidate/reference/README.md) describes the SDK vectors.
- [Cookie evidence](v3/tls10.txt) covers 12 TLS 1.3 cases with Host accounting, a local HTTPX GET routed by the fixture, and a real read_wire POST to the same listener. Six POSTs had the exact expected header and body. Six rejected configurations produced GET only. [Setup error](v3/tls10setup.txt) records an initial invalid GET wire profile. This probe uses a test routing callback. It does not establish production DNS or browser context. [dev8](v3/scope8.txt) missed four path denials and rejected both default paths. [dev9](v3/scope9.txt) corrected these. Missing Secure is allowed for explicitly approved TLS-only host/path session slots. Both Secure and permitted legacy cookies reject downgrade. Older fixed contracts still require Secure.
- [Windows failure](v3/winfail8.txt) records two ConnectionAbortedError annotations during test_forward TLS handshakes. The dev9 fixture only recognizes new aborts in negative certificate cases. Success still requires fingerprint, tunnel, peer request bytes, no direct bypass and zero reservation. Negative cases require client rejection and no payload. Previous runs with stale intermediate build inputs are not final evidence. [Outstanding issues](BLOCKERS.md) remain.
- R16 verified 111 entries, POST indices 2, 38 and 75, 57 ordered pairs with 56 names, all lengths and 49 visible values per request, form name with null id and 21 rows including six headers. Of eight redactions, two have length zero. Six nonempty values remain unknown. Synthetic wire bytes and all six fields of 20 synthetic records are tested separately. Raw token equivalence, cookie necessity, actual results and total branches remain unresolved.

## Reproduction

Use Python 3.12 in the Core directory. The installation used uv, the candidate lock and three supplemental locks. The build and installer logs, original and published hashes are under [v3](v3/logs.json). Published logs normalize trailing whitespace and replace private home and checkout prefixes. The candidate build tool itself performs two builds. [Identity](v3/identity.json) lists pins and Git blobs. The wheel SHA-256 is `4d28babf8b9357aadfae039010613a737c51d16e209cec1b3089805ba384aadd`. [RECORD and installed version](v3/build10.txt) and [pip check](v3/check10.txt) succeeded.

```bash
uv venv --python 3.12 /tmp/post10
py=/tmp/post10/bin/python
uv pip install --python "$py" -r requirements-0.2.7.dev10.lock -r scripts/requirements-post-optional-v2.lock -r scripts/requirements-post-legacy.lock -r scripts/requirements-post-formats.lock pip setuptools==84.2.1 dist/*0.2.7.dev10*.whl
"$py" -I -m pip check
"$py" -I -B -m unittest discover -s tests_candidate -v
SHAHAB_TEST_POST_WHEEL=0.2.7.dev5 SHAHAB_PACKAGE3_REPORT_DIR=/tmp/reuse10 "$py" -B -m unittest discover -s tests -v
"$py" -I -B reports/POST-READ-UNIFIED/v3/probe_codecs.py
"$py" -I -B reports/POST-READ-UNIFIED/v3/probe_session.py
"$py" -I -B reports/POST-READ-UNIFIED/v3/verify_identity.py
"$py" -I -B reports/POST-READ-UNIFIED/v3/compare_reference.py "$REFERENCE_DIR" reports/POST-READ-UNIFIED/v3/reg10.txt
```

REFERENCE_DIR is the extracted reference subfolder from the owner's archive. The additional libcbor probe requires the Linux 0.10 shared library. Use a fresh path when reproducing the environment.

## U15 ownership and necessity

|Rows|Layer and change|Reuse and evidence|
|---|---|---|
|A01–05, E03|Toolkit source, read_wire and read_cookies enforce approved targets, lifecycle, compression and slots|Existing curl, TLS, httpx and cookie jar. Peer, policy, pool, tunnel and session tests|
|B02, B05–07, B09, C07|Toolkit read_binary, read_codec, read_payload, read_legacy and read_thrift implement typed adapters and framing|Existing parsers and optional SDKs with pinned Java vectors and probe_codecs|
|A02–04, C02, D01, E02, F02–03, G02–03|Toolkit read_flow, read_plan, read_protocol and read_result handle binding, continuation and projection|Existing plan and adapter entry points. Flow, status and catalogue tests. Source-specific selectors remain profile data|
|B07.1, U08|Host test provider scripts/test_host_authority.py admits zero bytes for an explicitly selected CBOR sequence|RFC 8742 empty sequence. Existing authority still grants and charges requests. This one-line Host delta needs independent review|
|G06, U12–14|Existing owner launcher, version pins, packaging, lock and workflow updates|No new production service. Reuse existing registry, approval and receipts|

[Delta](v3/delta.txt) records all paths changed through the build. No bank migration, skill, graph, reference validator or historical test file changed. Proposal only in [CHANGE_DELTA](CHANGE_DELTA.md).

## Owner kit

[owner-dev10.zip](owner-dev10.zip) SHA-256 `073483c599388dd3dfb22ec2bca130fda40bad155a3a9c030c601af50253dcb3`. Extract to a fresh folder. Owner.ps1 pins the wheel, manifest and locks and installs into a fresh E:\SHAHAB-MCP\G05-POST-LIVE-dev10. Windows PowerShell invocation has not been verified here. Linux extracted Python preflight passed [16 offline cases](v3/preflight10.txt). All four [draft sets](v3/kitlog10.txt) remained DRAFT and failed check. [Nine denials](v3/extra10.txt) cover unresolved stage attempts, bad pins and a false approval. No real approval was created.

Run from the extracted root. The source paths below refer to local owner files. Stage requires a reviewed draft with all unresolved items addressed. Check and ready require the corresponding reviewed bundle and independently supplied approval digest. Only the owner can authorize a separate one-time live launch. No live command was executed.

```powershell
$Owner = '.\mcp core\reports\POST-READ-UNIFIED\owner\Owner.ps1'
& $Owner -Action install
& $Owner -Action preflight
& $Owner -Action draft -Source '.\mcp core\reports\POST-READ-UNIFIED\owner\tourism' -OutDir '.\draft10'
& $Owner -Action inspect -Source '.\local.har'
& $Owner -Action stage -Source '.\draft10' -OutDir '.\stage10'
& $Owner -Action check -Source '.\reviewed10'
& $Owner -Action ready -Source '.\reviewed10' -Approval $ApprovedDigest
```

The other template directories are generic, graphql and rpc. A live call consumes the one-time marker. The launcher reports completeness and receipts for successful or partial results. There is no LIVE_PASS.
