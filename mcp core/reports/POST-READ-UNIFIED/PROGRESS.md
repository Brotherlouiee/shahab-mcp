# SHAHAB-POST-READ-UNIFIED · PR20
Start 2026-12-14 14:15:39 UTC. Base 6049610a75f0a25f1de26aba26a8300e61dd5cfc verified with PR and wheel, manifest, lock. Resolve the checkpoint itself with git log -1 -- reports/POST-READ-UNIFIED/PROGRESS.md. Resume only from current branch head.

Reviewed shahab-demo 18be0669 ADR-RAG-04, blueprint 471–490, R02 requirements and handoff 6291–6333 and AC 6347–6356. Host owns permissions, quota and receipts. SourceClient owns destination and transport. Adapter owns mappings. No agent, knowledge state, new service or bank changes. dev2 witnesses for four codecs, bounded v3, Host and 15 tools remain historical.

|Scope|Reuse and smallest delta|Estimate, dependencies|Exit|
|---|---|---|---|
|D E G|read_plan, Host, bs4, urllib, configurable ordered bindings|15–30 min, existing|57 pairs, 20 rows, large negative budgets|
|B C|read_codec, stdlib, optional pinned serializers|45–120 min, optional packages|vectors, malformed and Host integration|
|A|SourceClient, TLS library, bounded transport|30–90 min, optional protocols|loopback versions, denial, quotas|
|F|read_result and existing SDK runner|15–35 min, D/E|projection, typed errors, pagination|
|G owner|existing launcher, offline drafts|15–30 min, F|pins, denial and scripts|
|U01–15|existing CI, build and verification|15–30 min, frozen code|two builds, installed tests, Windows/Linux|

No new spend authorized. Stop each row at verified evidence or explicit blocker, at most two unsuccessful correction cycles per issue. No real target calls. Full gate once after freeze. Pending owner live. Next implement common request binding and observed fixture. Matrix contains initial gaps, no inferred acceptance.
- 14:16:59 UTC · parent 6049610 · scope and recovery checkpoint · git status, gh pr view, sha256sum passed. Next D/E/G.
- 14:18:50 UTC · parent ea67872 · ordered contract and sanitized 57-pair catalogue · test_unified 2 pass, 207 pairs with >64 KiB, 20 records, invalid token/size denied. Next codecs and quotas.
- 14:21:41 UTC · parent b61d249 · pinned optional payload codecs and framed extension · test_payload 3 pass. Fixture KG engineering lessons PR9: ff is valid MessagePack -1. Used truncated map 81 after schema rejection differed from parser error. Next protocol validation.
- 14:23:25 UTC · parent 2674b84 · validate query ASTs and correlate read batches · test_protocol 11 cases positive and negative. KG PR8/9: generic error key rejects valid RPC1 null. Protocol-specific parser fixed, focused pass. Next bounded encoding and TLS.
- 14:26:27 UTC · parent 0420cdc · exact HTTP 1.0 to QUIC via Host with bounded content coding · test_wire 4 focused tests pass. KG T08/T17: 1.0 EOF and missing Persian key corrected via Content-Length and UTF-8 fixture. No verification downgrade. Next registry, scope and projection.
- 14:27:58 UTC · parent 9fac046 · dispatch registered tool inputs and exercise fourteen synthetic SDK scenarios · Source-only SDK smoke pass using test worker source import before freeze. Next typed projection, scope checks, optional transport integration.
- 14:29:36 UTC · parent 65420a3 · typed public output, merged table headers and policy resource ceilings · test_unified projection, extraction, expanded limits passed. Next transport integrity and client scope.
- 14:31:02 UTC · parent 4c6e085 · validate bounded gRPC, gRPC-Web and Connect envelopes · test_rpc_stream 2 pass TLS bidi and web fixtures. Optional wheels resolved win_amd64 and installed Linux. Next codecs and composition.
- 14:31:56 UTC · parent 734e6c1 · use optional Thrift, FlatBuffers and Capn Proto record codecs · BinarySchemas five formats roundtrip pass. Next typed form handling and owner kit.
- 14:33:27 UTC · parent 5f6d321 · offline owner draft generator and HAR structure inspector · test_owner 3 pass, generic GraphQL RPC staging, redaction and approval denial. Next cross-language forms and security.
- 14:36:05 UTC · parent 6a7ddbe · validate submit overrides and external form ownership · test_submitter pass. Chromium local reference BLOCKED. KG T08 and browser lesson: sandbox, then blank stdout and fontconfig/DBus after bounded local attempts. No target traffic. Next combined matrix.
- 14:37:21 UTC · parent 920bf9b · scope cookies by origin and path and authorize explicit handshakes · test_scoped_origins and 7 control cases pass. Next bounded redirects, protocol and composition.
- 14:38:12 UTC · parent 409e0da · bind explicit redirect and repeat-safe response transitions · 14 transition cases pass. Next compound fixture and parser checks.
- 14:39:19 UTC · parent 1299ec2 · measure 264 compatible representation pairs across 144 Host flows · test_composition seed 6049610, 64 property examples, 128 malformed; pairwise pass after KG PR9 correction. Header-only sample originally emitted unapproved cookies, rejected by jar. Next complex payload fixtures.
- 14:40:37 UTC · parent b546ec6 · validate local RDF, typed XML and binary MIME parts · test_payload.Structured 4 pass. Next security and charset integration.
- 14:41:37 UTC · parent c6f10e0 · scope local provider injection, charset declarations and private response commitments · test_encoding 7 round trips and test_provider 6 synthetic interface cases passed. Next composition and receipt budget checks.
- 14:42:21 UTC · parent 90be91c · exercise rotated session GraphQL and JSON-RPC over local TLS HTTP2 · test_compound 2 pass including MIME related XOP. Next endpoint and page validation.
- 14:43:17 UTC · parent f49e40e · pin page URLs and deduplicate by approved record key · Four Link and OData scenarios passed, including denial before page 2. Next byte budgets and streaming.
- 14:44:04 UTC · parent 39daa33 · charge per-flow stream, request and encoded response budgets · Three denial points assert exact dispatch counts and clean settlement, compound regressions pass. Next extension proof and owner validation.
- 16:47:18 UTC · parent be3e541 · exercise 36 wire formats through SDK and sanitize CI diagnostics · 36 SDK cases passed on source, next build dev3
- 16:47:47 UTC · parent abadfde · freeze reproducible dev3 candidate and optional CI dependencies · verify_wheel and pip check passed, installed suite running
- 16:49:55 UTC · parent 6374e44 · dev3 regression 147 OK, 2/78 XML-RPC errors. Reviewed isolation lesson 199 and traced premature text projection. Fixed protocol ordering, 6 focused tests OK. Added missing current_wheel_manifest to standalone kit and observed offline preflight. Preserved immutable dev3 and verified two builds of dev4. Next installed gates and CI.
- 16:53:45 UTC · code 8ff23cdb083e28b7b0ca28958bdd1ade803ccfe6 · dev4 78/78 + 147/147 local. Extracted owner preflight 16/35. Windows test_pairs failed in close_flow. See job 151831944221. Next inspect Host timing and IPC.
- 16:55:00 UTC · Windows jobs 151831943468 test_grants/test_local and 151831944221 test_pairs. Reviewed T16/T17 and Host sequence, worker failure masks initial cause. Windows sharing contention remains a hypothesis. Retry only failed Windows unlink/replace under existing deadline. No RPC retry. Added safe IPC diagnostics and permanent denial/timeout tests. test_read_flow + test_composition 18 OK. Repacked kit. Final gate next.
- 16:56:19 UTC · parent 835306b · historical test_corrupt needs two-argument publish. Restored default without retries for legacy calls, all 11 Host Contract cases passed. Host changed during SDK wire-toml, invalidating the pinned run. Repack and repeat on fixed tree. Matched all 40 optional pins to metadata.
- 17:00:20 UTC · code 2fc729062dd7c8851875e2d08e61a35114805850 · unittest discover -s tests_candidate 79 OK, -s tests 147 OK, kit 61 files checked against Git + preflight 16/35. CI 4/8 complete, remaining jobs pending on same code. Next finish evidence from commit check-runs.
- 17:01:35 UTC · job 151836896492 on 2fc7290 diagnosed PermissionError at reply.read_bytes in close_flow, seq 6, 59.89 seconds left, no unsettled reservations. Second IPC correction covers transient Windows open failures, bounded by deadline. Injected failures on both opens and verified one dispatch. MailboxTests 2 + test_wire 4 OK. Next final gates.
- 17:06:12 UTC · code 7c58de5b871dabb18ad78dd48bbc2cb9f8c8051a · installed 80/80 + 147/147, preflight and Git/ZIP comparison OK. CI 6/8 succeeded on code, waiting Windows candidate and harness.
- 17:10:49 UTC · parent acc6f7b · 8/8 checks confirmed by check-runs on 7c58de5b871dabb18ad78dd48bbc2cb9f8c8051a. 61 archived files and full changed paths verified. PARTIAL / PENDING_OWNER_LIVE. Open work in COVERAGE_MATRIX, no dispatch, publication or merge.

## Continuation from 5bc3a063edbfd1176ae05db59dff851faa7bdb76
17:14 UTC. Local and remote equal. Same closed matrix and estimates above. Scope 106 GAP + 5 BLOCKED. Targeted source tests only until development ends. No owner live or wheel build. Baseline evidence.json describes 7c58de5 only. Use git log -1 -- reports/POST-READ-UNIFIED/PROGRESS.md for recovery.
- 17:15:47 UTC · parent 5bc3a06 · compare form controls and overrides to offline Chromium and document five blockers · D03.1 and D03.2 test_submitter passed, C07.1–3 remain blocked. Next wire and payload vectors.
- 17:17:03 UTC · parent 3c3ab83 · harden numeric, YAML, charset and binary codecs and verify golden vectors · 14 targeted tests OK including incremental record boundaries. Next protocol and file projections.
- 17:18:03 UTC · parent 0a61f17 · bind opaque responses to MIME disposition and digest and validate JSON templates · 3 tests OK including 20 attachment cases. No file parsing or untrusted filename use. Next extraction.
- 17:19:33 UTC · parent 92ab245 · bind ordered image coordinates and typed fields and extract approved intermediate values · 17 tests OK including six seed formats, malformed stops and session composition. Next GraphQL and status handling.
- 17:20:33 UTC · parent 708abd3 · authorize exact APQ fallback and reject ambiguous partial search results · 6 protocol tests OK including single and double dispatch. Next transport.
- 17:21:44 UTC · parent 97751c4 · verify TLS rejection and negotiated chunking, continue and response trailers · 3 TLS tests OK. HTTP server logged a peer disconnect during untrusted TLS. Next conditional responses and keyset.
- 17:22:31 UTC · parent 42bfbba · gate planned GET conditions by status range digest and entity tag · 8 status variants passed. Invalid prerequisites stop before POST. Next keyset and cursor.
- 17:23:04 UTC · parent f335fa5 · resume from approved numeric keysets and verify monotonic progress · 6 targeted tests OK including both directions, forged cursor and no leakage of paging into seed steps.
- 17:23:50 UTC · parent 8e0419d · verify nested MIME and SOAP XOP attachment references in both directions · 7 tests OK including CID substitution, duplicate and truncation. Next pinned SOAP contracts.
- 17:24:46 UTC · parent d300b25 · pin WSDL binding action and address before serializing WS-Addressing · 6 tests OK. Initial duplicate check in run_plan caused NameError, traced then removed after isolation review. Next cookie policy.
- 17:25:26 UTC · parent 9e3612f · pin cookie partition to the first approved host and validate SameSite attributes · 4 focused tests OK including origin scope, expiry and isolation. Next approved transport settings.
- 17:27:05 UTC · parent 656dd74 · pin HTTP CONNECT and SOCKS destinations and inject local mTLS settings · Local TLS and both proxy handshakes passed. PycURL optional v2 lock, Linux installed, Windows wheel resolved. Next projection safety.
- 17:28:24 UTC · parent c830dfe · normalize approved headers and distinguish transport failures and secret provenance · 8 focused plus 4 classification and legacy cases OK. Next SDK and typed payload support.
- 17:29:26 UTC · parent 33c9aa5 · exercise all fifteen registered tools and four framed protocols over SDK · 19 source SDK scenarios passed on synthetic transport. Next Flight DoGet loopback.
- 17:30:06 UTC · parent c824257 · decode pinned Flight DoGet through the existing gRPC Host path · TLS PyArrow reference returned two records, DoPut and ticket change blocked. Next streaming response controls.
- 17:31:38 UTC · parent dba14f8 · parse response chunks under budget and enforce GraphQL stream completion · 8 focused tests passed including 3-byte boundaries and early termination. Next cancellation and resume.
- 17:32:49 UTC · parent d27c532 · stop cancelled HTTP and native gRPC reads and check SSE resume progress · 7 targeted plus real gRPC cancellation OK, zero unsettled reservation. Next charset and endpoint cases.
- 17:33:37 UTC · parent 89ac596 · verify IDNA wire paths, charset precedence and technical login denials · 6 tests passed covering Unicode URL, corrupt escapes, metadata, login and HTTP conditions. Next batch envelopes.
- 17:34:35 UTC · parent 5a0cdf1 · bind vendor framing manifest to transport request validation and projection · 4 tests passed including independent reference bytes and wrong tag. Next batch parsing.
- 17:35:32 UTC · parent 5759d39 · correlate embedded HTTP read batches and validate OData query terms · 5 focused tests passed including denial of DELETE and incomplete embedded HTTP. Next SPARQL responses.
- 17:36:12 UTC · parent b5d32e9 · parse standard SPARQL result documents and support query form encoding · ASK false, SELECT binding, CONSTRUCT and DESCRIBE passed. Next shared Host and browser fixture.
- 17:36:52 UTC · parent eb3f664 · verify dependent browser controls and concurrent reads sharing one Host · Independent Chromium synthetic form and shared Host two-contract budget passed. Audit dispositions before freeze.
- 17:39:56 UTC · parent 5a42555 · verify six axes across 252 Host scenarios · Corrected incomplete version rotation after initial assertion. test_v2_pairs 1131/1131 modeled pairs. Next review optional dependencies and freeze.
- 17:40:28 UTC · parent c362c47 · trace 106 gaps and five blockers to baseline · Reviewed codec prerequisites. Portable buffered SOCKS handshake, seven transport tests passed. Development complete for scoped profiles.
- 17:40:49 UTC · dev5 two identical builds after development, installed and checked. Final offline regression starting.

## SHAHAB-POST-READ-UNIFIED v3.0 · 2026-12-15T08:07:39Z
BLOCKED_Q02 — APPROVED_EXECUTABLE_CONTRACT_MISSING

- PR20 mission/g05-post-read-p01 dev5 5f31cc4aa647822921a97ddbd2ad1f981adce7b1 and PR21 07f109b3b94479182326d40d4b2ebf292a47bf30 matched remote refs in separate detached worktrees. Local objects initially absent, fetched both refs after checking repository KG and REA index.
- PR21 mission_gate.py blob ac04860ccbac663b68c9e034f21949384aca732c SHA256 ace4507e421d078f1b65f7f01034c171e126cb7437ae6c01632b8dce127a230f matched. Q02 requires independently approved inputs.
- No approved schema v2 contract path, owner pin or approval supplied. No frozen_files key found in PR20 tracked JSON. Missing scope, baseline and reference attachments. Exact 165 REQUIRED + 3 NA IDs unverified.
- Preflight, development, tests, builds and live NOT_RUN. No acceptance claim. Resume only with approved contract commit/path, independent pin, approval, frozen suite and annexes.

## v3 owner amendment · development authorized · PENDING_INDEPENDENT_REVIEW
PR20 remote still 5f31cc4. Previous Q02 development stop superseded. Final independent checks outstanding. No owner time allocation supplied, requested with missing annexes. Preserve all historical IDs and results as baseline only. First inspect RFC 1952 A05.1 and A05.5 with independent member bytes, boundaries, malformed streams and Host path. Reserve regression and evidence before handoff. KG checked repository skill, REA index and local cache guidance. Windows run 49350722273 failed, log and artifact downloads forbidden. Local uv cache read-only, isolated temporary cache succeeded. dev5 wheel SHA matched.

08:58:50 UTC · owner supplied scope, inventory, acceptance design and 20 minutes (deadline 09:18:50 UTC). Plan 3 min reconciliation, 11 min targeted gaps and 6 min verification/handoff overlapping full CI. Scope SHA and dev5 matrix blob match inventory. No scope reduction. A05.1/A05.5 baseline installed dev5 three errors, source four tests OK. A01.6 Windows annotations 151870944188 two TLS EOF, two SourceError. Changed tunnel to use the direct TLS backend with pinned CONNECT_TO. Seven source transport tests OK Linux. Mixed source/dev5 suite interrupted after failures, excluded. Both dev6 builds identical, fresh pip check clean, installed suites running. Historical environment switch remains dev5 solely to enter unchanged opt-in in test_task041_selected_destination_stdio which reads VERSION from scripts.post_candidate (now dev6). No Windows result yet.

09:01 UTC · All 168 design body hashes matched inventory after trimming surrounding whitespace. Exact 153 detailed IDs in dev5 order plus U01–U15. Only C09.3/4/5 NA. At e966bef Linux installed dev6 candidate 130/130 and historical 147/147 passed. A01.6–7 new separate forwarding fixture tested 13 cases Linux. Initial untrusted-CA peer BrokenPipe was not propagated by socketserver. After consulting KG and REA socket evidence, record peer close, require tls_error at client and propagate unexpected listener errors. All 13 then passed. No direct bypass observed. Next address R08 empty sequence, R01 wire target and R02 explicit application schema. All results partial.

09:04 UTC · Owner confirmed R18 public per-step name/type/destination with transport and credentials reserved, and explicit TLS-only host/path/session legacy cookie without downgrade. R08 dev6 rejected empty sequence and lacked pull parser. KG consulted, inspected pinned cbor2 interface and historical cancellation fixture. Initial class patch did not signal Provider's instance Event. Using actual instance signal, source tests 5/5 incl. cancellation, overflow and truncated fourth item. No partial success claimed. Next verify independent peer capture R01/R02, cookie negatives, historical suite on new immutable build.

09:06 UTC · R01/R02/R18 implementation and six source tests. HTTPS peer originally defaulted to HTTP/1.0 and product rejected it. After checking KG, peer declares required HTTP/1.1. Exact target, public headers including zero integer and ordered list, Host tampering, cookie session, invalid forms and URL checks passed on Linux. Earlier dev6 e966bef CI workflow 49502832414 candidate jobs Linux and Windows succeeded. That run predates the new forwarding tests and recent source changes. Next R05/06/07/10 vectors.

09:07 UTC · Owner extended by 30 minutes, deadline 09:48:50 UTC. Add reference availability and compatibility checks for C07 within existing mission, continue byte and protocol fixes, reserve full build/installed suites/CI and evidence. No changes to acceptance ownership or scope.

09:12 UTC · C07 prerequisite. No cached Caucho or BlazeDS SDK. Reviewed REA download guidance, ADR-RAG-04 boundaries and scope reuse. Maven Central artifact digests checked, OpenJDK 21 generated 15 synthetic samples. Corrected duplicate Hessian 1 fault envelope after reading Caucho writeFault. Reviewed Py3AMF 0.9.1 and python-hessian 1.2.0 wheel sources and hashes. Unrestricted SDK object activation unsuitable. Isolated adapter probe matched four calls and decoded four reference replies. No runtime or CI coverage claim yet. C07 remains BLOCKED pending integration, safety and completeness.

09:14 UTC · dev7. Added data-only Py3AMF and python-hessian adapters, XML typed Burlap wrapper over existing XML guard and new supplemental lock. Owner legacy cookie decision rechecked directly for HTTPS vs HTTP, path, host and session isolation. Four request bytes and typed replies matched independent Java samples, malformed vectors and faults exercised. 12 source tests passed. Two dev7 builds d3684380d5d277fb5e5dab7d2e9855cbd5180fcb312123f33abedb157665f701, isolated installation and original lanes started. Hessian 2, wider typed profiles and independent review outstanding. No product acceptance. Next R05–R10.

09:18 UTC · R05/R06/R07/R10. Installed dev7 failed exact decimal, XML BOM variants, vendor key/value and inert HTML. Added exact_decimal opt-in using Decimal/simplejson, reused lxml docinfo and C14N, contract escape table for ordered key/value, inert selector via BeautifulSoup. Seven tests plus existing payload/vector tests 30/30 on source. Independent iconv vectors for 44 encoding names. Legacy installed SDK scenario passed four subcases. Next R09. Existing thriftpy2 all-required strings, sequential fields, non-Apache JSON. Official Thrift 0.25.0 wheels exist on Linux/Windows CPython 3.12. Plan a schema adapter over the protocol API, compared with independently generated Java reference messages and malformed cases.

09:21 UTC · dev7 installed Linux 149/149 and regression 147/147. B07.7 source used Apache Thrift 0.25.0 over data-only pinned schemas, 21 independent Java fixtures, three protocols, 4 methods covering exact bytes, optional fields, malformed and mismatched messages, unknown policy, pre-dispatch and Host. New optional format lock includes RFC9535 for E02.1. Typed Thrift currently covers the tested top-level success shape and does not establish every IDL feature. Original string-only adapter untouched. Next R11–13 and second installed build.

09:25 UTC · R03/R11/R12/R13 partial. Source 60 tests OK incl. final POST 204/205/206, prior same-flow ETag reuse, malformed metadata and range denial, cursor loop/empty middle page, GraphQL append patch errors, JSONPath vs pointer, repeated header binding and quoted Link. Incomplete coverage of nested parent cursors, batch and other incremental variants. GitHub candidate Windows job 152406974812 for e83db0f succeeded. Earlier synthetic catalogue tests assert only the last row identifier and derive expected pairs from the input fixture. Add independent six-field and order checks using supplied scope. Pin assessment for R16 remains open.

09:32 UTC · dev8 built twice with matching SHA256. Added explicit v4 same-flow reuse, owner receipt checks, CSS table selection and uniqueness and independent synthetic catalogue form. Six supplied reference hashes verified. New installation and full suites underway. PENDING_INDEPENDENT_REVIEW.

13:27 UTC · Environment resumed after 09:35 UTC with 13 minutes of active time authorized (target 13:40:25 UTC). Dev8 Linux 174/174 and 147/147, ordered IDs identical to supplied file. Candidate Windows job 152417631906 failed twice inside the peer TLS handshake with ConnectionAbortedError. KG TLS lesson §2, REA and peer transcript reviewed. Limit newly handled abort to untrusted/wrong-client fixtures, preserve client rejection and zero payload assertions. Strict success path. E03.1 read_cookies.receive/outgoing previously lacked default path and accepted an identical pair from a different path. New dev8 tests showed two errors and four missed rejections. Derive RFC default from request and verify each slot against raw path. Source dev9 focused 10 OK. Two dev9 builds identical. Run both installed suites, offline kit, fault controls and publish matrix.

13:31 UTC · R08/09/14/16. Supplied 111-entry witness matched all 57 positions in each of three requests. Seven comparison controls rejected. Dev9 historical IDs matched, offline kit and pip check completed. Independent libcbor 0.10.2 and 256 seeded exact decimals checked. Exhaustive proper-prefix probes on seven reference replies exposed 35 Apache Thrift JSON EOF TypeErrors. KG framing lesson lines 53–56 and peer evidence consulted. Validate complete JSON before typed decoding. Same probe and all five Thrift tests successful on source. Dev10 Linux and CI next. Deadline still 13:40:25 UTC.

13:35 UTC · ded5be6 Linux Python 3.12 isolated dev10, pip check clean, candidate 177/177, historical 147/147 ordered exact IDs. All 63 pre-existing files in tests and tests_candidate unchanged. Supplemental codec probes 4/4 with 696 proper prefixes, TLS 1.3 peer 12 cases (GET uses HTTPX through test routing, POST uses read_wire). Initial fixture requested a POST-only wire profile on GET. Reviewed KG and corrected routing without changing acceptance. All 13 local source faults detected by assertion on identical tests. These are developer controls. 168 design hashes matched, all in-scope rows linked to at least one related method. No acceptance asserted. Windows and Linux CI at build SHA still pending.

13:38 UTC · The owner authorized up to five additional minutes strictly for CI and evidence after 13:40:25 UTC. Candidate Linux CI, both stable jobs and Windows candidate SDK step succeeded. Windows historical stage was still running. Verified 15 exact ToolSpecs against dev5 Git and wheel, rebuilt ZIP identically and matched every member to build Git. Nine extra offline denials succeeded. No live, approval, merge, release, stable changes or PR21 execution. Publish the evidence snapshot, then record CI conclusion or deadline state.

13:39 UTC · Build ded5be67d6afea7cc9e2d115ce4b75f0f70493d8 succeeded in all three GitHub workflows. Core 49551748843 had four successful jobs. Windows 152567567891 and Ubuntu 152567568380 completed both isolated SDK and historical steps. The later diff is limited to this report directory, including two Linux-only probes. This is the time-boxed partial delivery. Full independent scope and fault verification, C07 and the remaining matrix are open. Final acceptance PENDING_INDEPENDENT_REVIEW. Owner live pending.

14:11:03 UTC · Owner requested 10 minutes, stop by 14:21:03 UTC. Highest priority is a local public branch HAR, one PowerShell command, strict owner consent and receipt. No real dispatch by Codex. Reviewed PR10 read authority, KG and REA. Dev10 tourism draft contained null destinations, placeholder fields and incomplete pin chain. 14:15 UTC · New owner-local branch profile builder, interactive scope review and one-time authorization, independent offline SDK peer and deterministic kit packager. Initial rehearsal could not import r01_fixture. Reused the preflight import path. Synthetic SDK matched 57 pairs and 20 six-field records. PowerShell fresh extraction underway. Previous ZIP and historical tests preserved.

14:19 UTC · 887bede first branch checkpoint. Second kit supports offline HAR projection, exact public search matching, owner review and staged diagnostics. PowerShell 7.4.19 Linux installed from extracted kit with synthetic local HAR. Exact Node golden and six fields of 20 rows verified in SDK. Tampered policy rejected before setup. Interactive owner consent declined after 16 preflight cases without a marker. Five focused tests successful. No bank requests. See branches/README.md. CI for previous builds does not cover this change.

14:35 UTC · Owner reported HAR_CONFLICT, HAR_NO_UNIQUE_MATCH and offline_branch_sdk. Read PR10, HAR evidence and related lessons. Semantic comparison accepts URL encoded HAR params beside decoded application/x-www-form-urlencoded text, keeps ordered duplicates and takes text as sent value source; contradictory city still raises HAR_CONFLICT. Updated owner tourism profile category to observed ALL and now rejects stale 100930 fixture assumption. Offline peer independently reuses golden request vector with ALL substituted. Six targeted tests passed after template update. Full Linux candidate suite 183/183. Two generated standalone bundles byte identical. Freshly extracted PowerShell 7.4 passed offline SDK rehearsal, HAR shape/projection (57 pairs; 20 records, six columns) and 16 case preflight. Interactive owner declined, no marker. No bank request. Full tests/cross-platform CI required on new commit.

## Session and cookie priority — preflight checkpoint

PR20 OPEN Draft, mission/g05-post-read-p01. Local and remote HEAD 512404b93c459833a890aa3009b604cfb86f6b46 match the supplied baseline. Clean before checkpoint. dev10-d SHA256 bfbdc7c1cb309d283f498092b9704b63c4af88d3ffcfbb8abe13355341e082b2 matches.
COVERAGE_MATRIX.md lines 5–164 and 165 onward counted separately. Detail 34 PARTIAL, 113 UNVERIFIED, 3 BLOCKED, 3 NA. Macro 13 PARTIAL, 2 UNVERIFIED. Required 165, accepted 0. No status changes.
PR21 ccc870273b038e719021d1c598e2353ddb3b86d6 skill revision 16 and acceptance/README.md lines 170–180. Existing verifier checkout 07f109b is older. Preflight NOT_RUN pending independent contract, approved pin, verifier confirmation and active budget. PENDING_INDEPENDENT_REVIEW. No correction cycles, live requests or candidate changes.
KG cookie lookup FALLBACK_TO_TEXT. Candidate docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md lines 70–74 and docs/SHAHAB_MCP_ENGINEERING_LESSONS.md lines 68 and 143 distinguish historical evidence from execution. Owner mission sections 3.2–3.7. src/shahab_mcp_core/read_cookies.py lines 27–29, 43–44 and 77–83 exclude persistent or Domain legacy cookies. scripts/owner_branches.py lines 40–53 use intersecting decode variants. Review against E cases required.

Preliminary routing only, subject to independent review. R01–R03 A/B/C/L → E03.1–3, E01.5, U06/U08. R04 D → D01.1, D03.1–2, E01.1, E02.3–4, E04.1, U05/U06. R05 E → G01.1, U03/U10/U12. R06 F → E05.1–2, F01.2, U08/U12. I01/I02 → U05–U09, F02.1, U12/U15. M cases are fault probes, not additional original requirements. U13/U14 remain regression and packaging obligations.

Source inventory from SHAHAB_POST_SESSION_COOKIE_PRIORITY_MISSION.md, not an approved machine contract. All listed scenarios NOT_RUN.

| Source line | Local ID | Scenario | Owner criterion where tabulated |
|---|---|---|---|
| 301 | A01 | کوکی امن نشست | پذیرش مطابق سیاست و تطبیق Jar |
| 302 | A02 | کوکی امن بدون Path صریح | محاسبه دقیق Default Path مطابق URL |
| 303 | A03 | کوکی مشخص‌شده برای نادیده‌گیری | حذف از Jar و ادامه؛ عدم ارسال بعدی |
| 304 | A04 | کوکی ناشناخته تحت سیاست سخت‌گیرانه | توقف امن با کد مشخص، بدون ارسال وابسته |
| 305 | A05 | ترکیب کوکی مجاز و قابل نادیده‌گیری | نگهداری دقیق کوکی‌های مجاز |
| 306 | A06 | چهار کوکی مشابه شاهد گردشگری، سیاست انتخابی | پذیرش دو کوکی امن و حذف دو کوکی فاقد Secure |
| 307 | A07 | Domain بیگانه یا خارج از محدوده مصوب | عدم پذیرش و ارسال |
| 308 | A08 | Path ناسازگار با اسلات مصوب | رد یا حذف طبق سیاست، بدون ارسال |
| 309 | A09 | ناسازگاری ویژگی امنیتی با سیاست | رد کنترل‌شده |
| 310 | A10 | کوکی بدشکل و ویژگی تکراری یا مبهم | رد بدون نشت داده |
| 311 | A11 | غیبت کوکی ضروری | توقف پیش از درخواست وابسته |
| 312 | A12 | غیبت کوکی اختیاری | ادامه بدون تزریق کوکی |
| 313 | A13 | چهار کوکی مشابه شاهد گردشگری، سیاست کامل | پذیرش هر چهار کوکی در اسلات‌های صریح، حفظ دقیق ویژگی‌ها و محدودیت‌ها |
| 321 | L01 | Session، Host-only، فاقد Secure، مجوز صریح | پذیرش و ارسال فقط روی HTTPS به میزبان و مسیر مجاز |
| 322 | L02 | Session، Domain صریح، فاقد Secure، مجوز صریح | پذیرش با حفظ Domain صریح و ارسال فقط در محدوده مجاز |
| 323 | L03 | Persistent، Host-only، فاقد Secure، Expires معتبر | پذیرش و ارسال تا مهلت مؤثر، سپس عدم ارسال |
| 324 | L04 | Persistent، Host-only، فاقد Secure، Max-Age معتبر | پذیرش، ارسال و انقضای دقیق با ساعت آزمون کنترل‌شده |
| 325 | L05 | Persistent، Domain صریح، فاقد Secure | پذیرش هر دو نوع Expires و Max-Age در زیرسناریوهای مستقل؛ ارسال محدود |
| 326 | L06 | چهار ترکیب فوق بدون opt-in صریح | رد هر چهار ترکیب؛ رفتار قبلی حفظ شود |
| 327 | L07 | ویژگی Secure الزامی در پروفایل اما غایب در پاسخ | رد؛ opt-in اسلات دیگر مجوز این اسلات نیست |
| 328 | L08 | کوکی فاقد Secure در HTTPS با گواهی نامعتبر | عدم پذیرش/ارسال؛ اعتبارسنجی TLS غیرفعال نشود |
| 329 | L09 | تلاش برای HTTP یا downgrade | هیچ کوکی و درخواست غیرمجاز ارسال نشود |
| 330 | L10 | Domain با نقطه ابتدایی و بدون نقطه | نرمال‌سازی صحیح همراه با حفظ صریح بودن Domain |
| 331 | L11 | Domain والد/زیردامنه/بیگانه/public suffix خارج از مجوز | رد و عدم نشت حتی اگر CookieJar استاندارد آن را قبول کند |
| 332 | L12 | کوکی Host-only و مقصد زیردامنه دیگر | عدم ارسال |
| 333 | L13 | Path پیش‌فرض، Path صریح و مسیر با پیشوند مشابه اما مرز متفاوت | ارسال صرفاً در مسیر معتبر |
| 334 | L14 | کوکی HttpOnly و غیر HttpOnly، با سیاست‌های مجزا | پذیرش فقط نوع مجاز؛ هیچ مقدار خام در خروجی نباشد |
| 335 | L15 | SameSite غایب/Strict/Lax در محدوده مصوب | رفتار مطابق قرارداد مستند؛ موارد غیرمجاز رد شوند |
| 336 | L16 | SameSite=None بدون Secure و Partitioned بدون Secure | رد؛ حفظ الزامات استاندارد و امنیت |
| 337 | L17 | پیشوند امنیتی ناسازگار با نبود Secure یا Domain | رد؛ حفظ کنترل‌های تاریخی و استاندارد |
| 338 | L18 | Expires و Max-Age با زمان متعارض | اولویت صحیح Max-Age؛ عدم تمدید فراتر از مجوز اجرا |
| 339 | L19 | Max-Age=0، Expires گذشته و کوکی منقضی | حذف یا عدم ارسال؛ توقف در صورت غیبت کوکی ضروری |
| 340 | L20 | جایگزینی یا تمدید کوکی ماندگار در مرحله دوم | اعمال مجدد سیاست و مهلت معتبر؛ عدم استفاده از مقدار قبلی |
| 341 | L21 | کوکی همنام با Path یا Domain متفاوت | تشخیص اسلات و ارسال دقیق مصوب؛ عدم حذف اشتباهی اسلات مجاز |
| 342 | L22 | اجرای دوم پس از پایان اجرای اول با کوکی ماندگار | Jar جدید، عدم بازپخش یا ذخیره دائمی روی دیسک |
| 343 | L23 | پایان اعتبار مجوز پیش از انقضای کوکی | جلوگیری از درخواست بعدی؛ عدم گسترش مهلت مجوز |
| 344 | L24 | تطبیق قرارداد `legacy_tls_session` قدیمی | رفتار تاریخی unchanged؛ فیلد قدیمی پذیرش ماندگار/Domainدار جدید را ضمنی فعال نکند |
| 345 | L25 | دو کوکی فاقد Secure در پروفایل حذف انتخابی | عدم ارسال واقعی هر دو در درخواست‌های بعدی، حتی پس از ذخیره خودکار Jar |
| 346 | L26 | دو کوکی فاقد Secure در پروفایل پذیرش کامل | ارسال دقیق هر دو در مقصد و مسیر تصویب‌شده و عدم ارسال در مسیر/میزبان غیرمجاز |
| 347 | L27 | کوکی اضافی ناشناخته در پروفایل پذیرش کامل | رد طبق سیاست پیش‌فرض؛ پذیرش چهار اسلات مجوز کوکی پنجم نیست |
| 348 | L28 | مقادیر شاهد مصنوعی حساس در مسیرهای موفق و ناموفق | صفر نشت در گزارش، MCP، stderr/stdout و فایل‌های خروجی |
| 354 | B01 | کوکی مجاز به مقصد مجاز | ارسال دقیق طبق اسلات |
| 355 | B02 | مسیر خارج از محدوده | عدم ارسال |
| 356 | B03 | میزبان خارج از محدوده | عدم ارسال |
| 357 | B04 | تلاش ارسال کوکی Secure روی HTTP | جلوگیری از ارسال |
| 358 | B05 | کوکی نادیده‌گرفته‌شده که موتور خودکار ذخیره کرده | حذف قطعی قبل از درخواست بعدی |
| 359 | B06 | کوکی همنام در مسیرهای متفاوت | انتخاب مطابق سیاست و محدوده |
| 360 | B07 | تزریق کوکی اضافی یا هدر دستی | جلوگیری از ارسال غیرمجاز |
| 361 | B08 | دریافت Set-Cookie جدید در مرحله دوم | اجرای دوباره سیاست پیش از مرحله سوم |
| 362 | B09 | بررسی درخواست واقعی دریافتی سرور آزمایشی | تطابق دقیق Cookie header؛ هیچ کوکی حذف‌شده یا غیرمجاز نباشد |
| 363 | B10 | پایان موفق یا ناموفق اجرا | عدم باقی‌ماندن نشست قابل استفاده در اجرای بعدی |
| 364 | B11 | تلاش ارسال کوکی فاقد Secure بدون مجوز همان مرحله | عدم ارسال حتی اگر در Jar مجاز نگهداری شده باشد |
| 365 | B12 | موتور HTTP با رفتار خودکار CookieJar | کنترل روی درخواست نهایی مستقل از رفتار خودکار موتور |
| 373 | C01 | کوکی منقضی | عدم ارسال |
| 374 | C02 | تغییر مقدار کوکی مجاز | جایگزینی کنترل‌شده |
| 375 | C03 | حذف با Max-Age=0 | حذف قطعی |
| 376 | C04 | حذف کوکی ضروری در میانه عملیات | توقف مرحله وابسته |
| 377 | C05 | پایان اعتبار نشست یا مجوز | جلوگیری از ادامه نامعتبر |
| 378 | C06 | استفاده از نشست اجرای قبلی | رد |
| 379 | C07 | اجرای هم‌زمان دو نشست | جداسازی کامل، عدم نشت |
| 380 | C08 | Timeout یا خطا در میانه جریان | پاک‌سازی منابع و نشست |
| 381 | C09 | مهلت کوکی بیش از مهلت اجرای شهاب | اعمال حد کوتاه‌تر و پاک‌سازی در پایان |
| 387 | D01 | چهار فیلد پویای معتبر | استخراج دقیق هر چهار فیلد |
| 388 | D02 | حذف فیلد ضروری | توقف پیش از درخواست وابسته |
| 389 | D03 | دو فیلد ناسازگار با نام یکسان | تشخیص ابهام و توقف |
| 390 | D04 | توکن معتبر ۱۲۸ کاراکتری مطابق پروفایل | استخراج و اتصال به اجرا |
| 391 | D05 | طول توکن نامعتبر | رد |
| 392 | D06 | قالب توکن نامعتبر | رد |
| 393 | D07 | توکن منقضی | عدم ارسال POST |
| 394 | D08 | توکن متعلق به نشست دیگر | رد و عدم پذیرش نتیجه |
| 395 | D09 | شکست دریافت توکن | عدم ارسال POST |
| 396 | D10 | وجود توکن تاریخی در HAR | عدم بازپخش |
| 397 | D11 | تغییر توکن و فیلدها بین اجراها | استفاده فقط از داده تازه همان اجرا |
| 398 | D12 | فرم با نام و تعداد فیلد متفاوت و توکن با قالب دیگر | موفقیت از طریق همان قابلیت عمومی و پیکربندی متفاوت |
| 404 | E01 | مقادیر کاملاً رمزگشایی‌شده | تطبیق موفق |
| 405 | E02 | مقادیر فارسی Percent-encoded | تطبیق موفق |
| 406 | E03 | نمایش فاصله با `+` | تطبیق مطابق قرارداد فرم |
| 407 | E04 | نمایش فاصله با `%20` | تطبیق موفق |
| 408 | E05 | علامت مثبت واقعی `%2B` | حفظ معنای مثبت واقعی و رد تبدیل نادرست به فاصله |
| 409 | E06 | فارسی همراه فاصله و علامت مثبت | حفظ دقیق معنا؛ نمونه‌ای که نقص نسخه d را آشکار کند |
| 410 | E07 | پارامتر تکراری | حفظ تعداد و ترتیب |
| 411 | E08 | مقدار خالی | حفظ دقیق |
| 412 | E09 | اختلاف واقعی شهر | رد با HAR_CONFLICT |
| 413 | E10 | جابه‌جایی ترتیب زوج‌ها | رد عدم تطابق |
| 414 | E11 | رمزگذاری بدشکل، UTF-8 نامعتبر یا ابهام معنایی | رد |
| 415 | E12 | فقط postData.text معتبر | استخراج موفق |
| 416 | E13 | فقط params معتبر | پردازش طبق قرارداد مستند، رد ابهام |
| 417 | E14 | پروفایل ALL و ۵۷ زوج مرتب | تطبیق موفق، دو SearchBtn |
| 418 | E15 | مرجع تاریخی 100930 | بدون تغییر، موفق |
| 419 | E16 | فایل اصلی قبل و بعد | SHA-256 یکسان |
| 420 | E17 | اختلاف واقعی که پس از رمزگشایی چندباره ظاهراً برابر می‌شود | رد؛ عدم پذیرش برابری مبهم |
| 426 | F01 | رد کوکی در مرحله اول | کد و مؤلفه دقیق؛ شمارش درخواست صحیح؛ عدم درخواست مرحله دوم |
| 427 | F02 | فیلد فرم غایب/مبهم | تفکیک خطاها و شناسه فیلد بدون مقدار |
| 428 | F03 | خطای توکن یا انقضا | کد دقیق و عدم POST |
| 429 | F04 | شبکه، TLS، Timeout یا HTTP نامعتبر | تفکیک علت، داده ناموجود مشخص، عدم نشت |
| 430 | F05 | شکست استخراج نتیجه | کد دقیق، عدم اعلام موفقیت |
| 431 | F06 | مقادیر شاهد مصنوعی در همه کانال‌های گزارش | عدم وجود مقادیر خام یا نمایش برگشت‌پذیر آن‌ها |
| 432 | F07 | خطای مسیر قدیمی | حفظ سازگاری قرارداد پاسخ و گزارش امن علت جزئی |
| 486 | M01 | حذف کنترل Domain/مبدأ | |
| 487 | M02 | حذف کنترل Path یا مرز مسیر | |
| 488 | M03 | ارسال کوکی نادیده‌گرفته‌شده | |
| 489 | M04 | باقی‌ماندن کوکی غیرمجاز در Jar | |
| 490 | M05 | قبول کوکی فاقد Secure بدون opt-in | |
| 491 | M06 | اجازه ارسال کوکی فاقد Secure روی HTTP یا downgrade | |
| 492 | M07 | پذیرش ضمنی Domain یا Persistent به‌واسطه legacy_tls_session قدیمی | |
| 493 | M08 | نادیده‌گرفتن Max-Age/Expires یا تمدید فراتر از مهلت اجرا | |
| 494 | M09 | نشت کوکی ماندگار به اجرای بعدی | |
| 495 | M10 | نادیده‌گرفتن ویژگی امنیتی ناسازگار (SameSite/Partitioned/پیشوند) | |
| 496 | M11 | بازپخش توکن قدیمی یا متعلق به نشست دیگر | |
| 497 | M12 | حذف کنترل اعتبار زمانی توکن | |
| 498 | M13 | جابه‌جایی زوج‌ها یا حذف پارامتر تکراری (زیرسناریوهای مستقل) | |
| 499 | M14 | پذیرش اختلاف واقعی یا برابری مبهم HAR | |
| 500 | M15 | ارسال POST پس از شکست توکن | |
| 501 | M16 | نشت نشست میان اجراهای هم‌زمان | |
| 502 | M17 | ثبت مقدار خام کوکی یا توکن در گزارش | |
| 503 | M18 | تبدیل خطای دقیق به خطای عمومی فاقد علت | |
| 504 | M19 | باقی‌ماندن هدر Cookie خودکار خارج از سیاست علی‌رغم Jar ظاهراً صحیح | |
| 505 | M20 | انتخاب کوکی همنام اشتباه از مسیر یا دامنه دیگر | |

Owner authorized 10 active minutes from 16:24:14 UTC, max two unsuccessful fixes per issue. PR21 ccc870273b038e719021d1c598e2353ddb3b86d6 preflight on 00fc463d5fa8021e9f44e4d69759263be363d662 succeeded (session-cookie-evidence/preflight.json). Contract 19 behaviors / 223 lane pairs. Contract mapping supersedes preliminary routing. Prior inventory was 98 cases plus 20 mutation groups. Acceptance NOT_ASSESSED.
R05 controls before execution (MISSION.md 68–79, 262–265, 400–420). HAR_CONFLICT = ordered representation mismatch including mixed and repeated decoding. HAR_ENCODING = malformed form percent or UTF-8. HAR_AMBIGUOUS = params only with multiple interpretations. HAR_NO_UNIQUE_MATCH = wrong template shape. Params alone are literal Unicode strings only when form decoding cannot change meaning. HAR parsing is local with zero dispatch.

### dev11 partial checkpoint

R05 E01–E17 use tests_candidate/test_session_cookie_har.py and scripts/owner_branches.py. KG urlencode FALLBACK_TO_TEXT, playbook 70–74, Python 3.12 urllib/parse.py 999–1015. JSON list pairs failed in test encoder, converted to tuples with order and expected data intact. See har-linux*.txt. Historical reference verified by Git blob.
KG wheel VERIFIED_FILES_LOOKUP, engineering lessons 243–246 and scripts/post_candidate.py 6–10. Initial wildcard selected two incompatible wheel versions. Exact 0.2.7.dev11 installed offline into isolated copy of local dependencies after verify_wheel --candidate checked RECORD. Both builds identical.
R01–R03 src/shahab_mcp_core/read_cookies.py and read_plan.py. New optional policy_v2 per slot requires exact secure and persistent booleans, mode required/optional/ignore, exact HttpOnly and SameSite. secure=false explicitly permits that non-Secure slot at approved HTTPS host only. Domain must equal approved host. No persistent storage. Ignore evicts immediately, optional missing omits header, mandatory missing stops. No extension of legacy_tls_session.
KG cookie fallback, MISSION 179–180 and oracle/capture_protocol line 4, stdlib http/cookiejar.py 1468,1605. A01 Max-Age probe inherited a one-second offset, reset per subcase to approved t0. Expected absolute expiry unchanged. Linux focused-3.txt 37 methods including tests_candidate/test_session_cookie_policy.py and test_session_cookie_legacy.py. A06/A13 local verified TLS tests exercise receive/outgoing with real HTTPX Jar and peer headers only. These are not full I01/I02 or equivalent to independent acceptance. Negative layer probes still lack full transport evidence and distinct R06 diagnostics. No live readiness or new owner kit. All 165 original statuses unchanged.

Owner authorized another 15 active minutes. No activity counted across the suspended environment. KG clone FALLBACK_TO_TEXT, playbook 70–74, git clone -h --no-hardlinks avoids EXDEV between mounts. M14a and M14b isolated copies of 2b6400d, exact launcher diffs, independently rebuilt/installed identical wheel (only launcher mutated). E09 and E17 detected their faults. PR20 jobs on 2b6400d passed (49590305665, 49590305754, 49590305537). Hosted raw log download denied, local evidence separate. Version 11 installed integration-1.txt covers first pass of both profiles with TLS/STDIO.
R06 pre-execution control mapping: cookie COOKIE_UNEXPECTED, COOKIE_DOMAIN_MISMATCH, COOKIE_PATH_MISMATCH, COOKIE_SECURITY_ATTRIBUTE_MISMATCH, COOKIE_REQUIRED_MISSING, COOKIE_EXPIRED, COOKIE_POLICY_DENIED. Binding FORM_NOT_FOUND, FORM_AMBIGUOUS, FIELD_MISSING, FIELD_AMBIGUOUS, TOKEN_LENGTH, TOKEN_FORMAT, BINDING_EXPIRED. Projection RESULT_SELECTOR, RESULT_SCHEMA, RESULT_DUPLICATE. Network retains original safe transport code and HTTP status. Outer invalid_read_flow remains unchanged for policy errors. All negative cases stop at the failed prerequisite.

### dev12 partial checkpoint

Owner profile data owner/tourism/session-slots.json, scripts/owner_branches.py configure_session and review. No automatic policy selection. scripts/test_host_authority.py only permits missing Cookie where every selected slot is explicitly optional. PR21 verifier unchanged. src/shahab_mcp_core/read_flow.py, read_plan.py, read_cookies.py and adapter_base.py record safe structured errors. Test files tests_candidate/test_session_cookie_{integration,bindings,diagnostics}.py, session_tls_worker.py. Local raw evidence under session-cookie-evidence, including actual/ with normalized peer body, ordered pairs, rows and trace. Linux installed dev12 I01 success, I02 success/rotate/required_removed, D01–D06 D09 D11 F01 F02 F05. This is developer evidence only. Tests exercise full STDIO and loopback TLS with independently trusted test certificate. Negative cases do not establish coverage of all leakage channels, cleanup or full lifecycle. Remaining contract pairs, mutations, independent review and Windows evidence open. Original denominator 165 unchanged. branches-dev12-partial.zip SHA256 31217ffdd65ba12e2b64a763ee489974f441cbf0cf2babca0e2b589058fe3683 is for offline review only. No live readiness decision.


### R17 dev13 live-observed stabilization

Owner live source-only witness 49ab4ae: LIVE_POST_OK, 2 GET + 1 POST, 20 distinct center codes, 6 fields, 57 ordered pairs, no rejected cookie. See [evidence](owner/tourism/LIVE_POST_EVIDENCE_20261215.json) and [technical lessons](LIVE_POST_STABILIZATION_LESSONS.md). New explicit observed-v1 profile in main owner launcher; historical strategies and frozen oracles preserved. dev13 independent candidate wheel build and installed STDIO/loopback TLS regression workflow 49660488394 at e45d5d52. No further external dispatch authorized or performed by executor. Original 165 denominator and formal acceptance statuses unchanged; earlier partial families remain open.

Final stabilization: [closeout](LIVE_POST_STABILIZATION_CLOSEOUT.md). Source 97+80 PASS per OS (49660971297); same canonical dev13 wheel SHA256 12470f1f28ce2e51a9aeb985efafa1ea7c5968fc462946f2b400d7a770754c13, verified SDK/STDIO/TLS 8/8 each OS (49661673729). Owner source-only live success remains distinct. No new bank traffic, no merge/release; independent acceptance pending. Shared draft engineering/playbook annexes integrated; PR21 reconciliation and Graphify refresh pending approved source versions.

### Owner live installed dev13 — 2026-12-16
Owner-approved `observed-v1` run through installed canonical wheel and actual SDK/STDIO/reference Host succeeded: 3 HTTP 200 / verified TLS, 20 unique center codes, 6 keys, complete=true, technical=ok, no warnings. Result remains PENDING_OWNER_REVIEW. [Evidence](owner/tourism/LIVE_INSTALLED_MCP_EVIDENCE_20261216.json); [closeout follow-up](LIVE_POST_STABILIZATION_CLOSEOUT.md). Scope: one Tehran branch page only. No further bank request; next priority frozen 147 historical regression on exact dev13 wheel (Linux/Windows), before source changes. Independent acceptance of all 165 requirements unchanged.
