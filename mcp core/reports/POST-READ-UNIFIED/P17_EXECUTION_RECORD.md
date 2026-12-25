# P17 — Remaining functional gaps closure (v1.1)

**State: PARTIAL_READY_FOR_OWNER_REVIEW — fixed-source verification complete; no requirement-level/global acceptance promotion.**

## Baseline and scope

Owner-approved P16 conditional closure is merged into PR22 only at `1912445289cef2b6785fc87f44a7abcc6a758744` (tree `f6b716715623c287c23eccf279ba3d2b17467f6a`), exact isolated Windows checkout verified, clean. PR37 merged; [post-merge PR22 harness 51664666803](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/51664666803) Windows and Linux success. This is the existing branch harness, not a second run of P16's 112-source tests. PR22 stays draft/unmerged; P16 L07/L08/T12 positive remain OPEN/BLOCKED and outside P17. PR28/P09, PR30/P11, PR32/P12, PR34/P13, PR35/P14, PR36/P15 are merged in the mother development line; P08 evidence and source are present, including P08-RESOURCE-CONTRACT-v1. **PR29/P10 not merged, draft, mergeable=false, C3/C4 open.** No unauthorized integration; dependent schema coverage remains open, unrelated slices can proceed.

References: owner P17 v1.1; local handoff ZIP SHAHAB_POST_HANDOFF_v3.0(1).zip (01-PROJECT-MASTER-GUIDE, 04-ROADMAP, 05-DECISION-REGISTER, 07-EVIDENCE-REGISTER, 11-ACCEPTANCE, P06-DISPOSITIONS, P07-DISPOSITION-INDEX, sources/ACCEPTANCE-DESIGN-v3.0); canonical SRC-75 `SECOND_PASS_R17_REGISTER.json`, P08–P16 scoped records and T22 v2.0. V3 denominator 165 REQUIRED / 3 N/A unchanged; no requirement reclassified or promoted on static evidence.

## Initial fifteen-criterion triage at merged baseline

Paths below relative to mcp core/src/shahab_mcp_core unless otherwise noted. Line anchors are baseline, not final.

| Criterion | Initial state | Concrete finding / expected behavior | Change/commit | Offline | Online | Final |
|---|---|---|---|---|---|---|
| A03.1 | implementation + evidence gap | read_plan.py:186–250 supports approved custom typed names, case insensitive, combines lists; header map and authorization.py:127–130 cannot express distinct repeated lines; fixed 16 language/charset entries (245), 512 chars (445). Exact typed approved wire values and header-specific repeat semantics required. | pending | prior partial | pending | OPEN |
| A03.2 | implementation gap | read_plan.py:409–416 one approved response MIME / positive quality; source.py:367–368,505–506,823–824 strips q parameters before acceptance, q=0 can count as acceptable. V3 three ranked media with parameters, wildcard and q=0 exclusion. | pending | prior partial | pending | OPEN |
| B01.2 | consumer/evidence gap | read_payload.py:493–494,617–618 and 1097 attachment summary preserve wire digest and size; P13 opaque handler exact wire vectors, no direct byte-transfer to approved downstream consumer proven. V3 exact binary bytes/digest/consumer; no arbitrary public exposure of raw bytes. | pending | P13 scoped | pending | OPEN |
| B07.4 | implementation partly present, evidence gap | read_payload.py:181–189 descriptor hash and registry, 576–578 encode, 705–711 reject/skip unknown and required initialization; prior tests cover unknown/nested, not full packed/map/enum/oneof/proto2/bytes independent oracle. | pending | prior partial | pending | OPEN |
| B07.10 | verified static implementation gap | read_payload.py:593–599 infers Arrow schema and writes stream; 732–735 reads stream only, no approved file variant/explicit mixed schema/dictionary or multi-batch proof. | pending | prior partial | pending | OPEN |
| B07.13 | verified static implementation gap | read_payload.py:23–25 (no base32/base16 names), 413–417,562–564,683–688 text-only Base64/URL/hex default; binary/no-padding/canonical RFC4648 cases absent. Preserve existing legacy text semantics. | pending | prior partial | pending | OPEN |
| B08.1 | consumer-dependent | read_payload.py:617–618,1097 only summary for opaque; P06/P13 no approved PDF content consumer. V3 exact values with existing approved consumer, metadata only if contract. No OCR/new parser. | pending owner/consumer | historical synthetic | pending | OPEN |
| B08.2 | consumer-dependent | same attachment path; P06 no real docx/workbook content consumer or exact cells/fields; no Office engine/macro. | pending owner/consumer | historical synthetic | pending | OPEN |
| B08.3 | consumer-dependent | same attachment path; P06 no approved decoder/consumer for real PNG/JPEG dimensions and bytes. | pending owner/consumer | historical synthetic | pending | OPEN |
| C04.3 | implementation gap | read_protocol.py and read_frames.py existing gRPC framing; read_plan.py:162 gRPC requires HTTP/2/application/grpc; no distinct Connect unary or Connect end-stream contract found. V3 exact JSON/Protobuf unary + streaming, compression/status/error. | pending | prior gRPC only | pending | OPEN |
| D02.3 | verified static implementation gap | read_plan.py:453 subset allowed in preliminary step; 497 final mapping equals every filter; read_flow.py:185 exact rule filter match retained. Need explicit approved internal filter with no wire mapping and exact technical post-projection selection, not removing validation. | pending | no positive | pending | OPEN |
| E04.3 | evidence / trusted provider | authorization.py:127–154 bound wire digest and names of HMAC/Message-Signature, read_plan.py:1188–1203 existing local provider; marker-only evidence P06; independent canonical HMAC/signature test needed, no new signing/key service. | pending | prior marker | pending | OPEN |
| F01.1 | mixed gap | read_result.py:67–94 exact document MIME; read_payload.py:123–169 selected format and parameters, P13 read_extensions.py:161–202 exact aliases; source.py:823 q/parameter matching gap. Broad actual MIME, vendor suffix, charset/BOM and typed consumer proof incomplete. | pending | P13 scoped | pending | OPEN |
| F02.1 | partial capability + evidence gap | read_projection.py:12–39,48–103 nested closed JSON with explicit public evidence, HTML text selectors and XML scalar path; no approved wildcard/attribute/all necessary decoder combinations proof; PR29 schema work not on baseline. | pending | prior partial | pending | OPEN |
| U07 | composite dependency | read_plan.py:1361–1420, read_paging.py:37–111, P16 durable checkpoint. R26/R27/R31/R36 remain scoped; independent SDK output/projection/paging mutation oracle belongs also to P18, P16 gates not reopened. | pending | prior partial | pending | OPEN |

## Historical families

All 36 SRC-75 family entries inspected for scope. Direct P17: R06/R12/R26/R27/R29/R30/R31/R32/R33/R36 (MIME, projection, header, protobuf); R05/R16/R25 related where internal or provider affects new slices. R08/R14 resource safety retained P08; R15 remains P10/PR29, **not an authorization to merge**. R01–R04/R07/R09–R11 retained P12; R13/R18–R20 transport P09/P11/P16 except direct P17 MIME combinations; R17/R28 retained P11/P16 (no reopen); R21/R22/R34/R35 related codecs/query contract only if direct P17 defect, no additional format/dialect expansion; R23/R24 P15. All historical residuals/families remain traceable; no global closure. No new numeric caps, no security/policy change, no Phase1, Backend, tunnel, plugin or skill changes.

## Execution evidence

Initial source triage only. Subsequent independent offline reproduction, narrow corrections, online witness and regression per slice will be appended here. No fabricated PASS or final acceptance. 

### Slice B07.13 — Base encodings

- Reproduced on baseline: 4 test methods, 4 failures and 7 errors, including unapproved Base16/Base32, binary mode double-encoding and absent padding support (`p17-base-before.local.log`). Intermediate correction had a missing import (5 errors in 32 methods); corrected without weakening assertions. New binary representation initially allowed a known observed secret to evade literal checking (one targeted failure); fixed by checking the decoded octets before projection/checkpoint, preserving secret rejection.
- Smallest source changes: existing `read_payload.py` RFC4648 branch now covers Base16 uppercase, Base32, Base64, Base64URL and legacy lowercase hex. Explicit binary mode uses canonical Base64 JSON value, explicit required/omit padding, canonical re-encode validation, approved request-byte limit applied before bounded conversion. Existing default text modes unchanged. `read_plan.py` recognizes decoded Base16/Base32 text and enforces observed secret control on original binary octets. No new dependency/limit/authority/transport.
- Offline after final correction: **33/33 PASS** on local Windows, including five new test methods, actual TLS peer / reference Host exact Base32 wire `AD7YACQ`, 1 dispatch settled; RFC4648 vectors, malformed/noncanonical input, budget edge, observed-secret denial, existing payload, P13 extension and R17 codec tests. No production acceptance or claim of separate native-memory full suite here.
- Actual online L1 public diagnostic: [httpbingo](https://httpbingo.org/) documented POST echo, effect read-only/no durable writes. Actual unmodified Core/SourceClient reference Host, public synthetic binary 00 FF 80 0A encoded Base32 without padding, public binding from first echo into second JSON POST, exact returned projected row `AD7YACQ`; 2 live HTTP 200, 1720 response bytes, settled. This tests live encoding/transport/response/authority, not business data or product L2. Raw driver/log retained separately.
- B07.13: implementation repaired/verified scoped; broader P08 native final regression and Windows/Linux final P17 candidate still pending. Reference: [RFC 4648](https://www.rfc-editor.org/rfc/rfc4648.html). No requirement-level final PASS yet.

### Slice B07.10 — Arrow IPC

- Baseline reproduced 2 failures and 2 errors in 3 methods (inferred stream schema did not retain dictionary/explicit schema; file path absent; expected negative schema rejection missing). Existing PyArrow SDK reused, no new dependency. `read_payload.py`: pinned serialized schema with independent SHA256, explicit stream/file media, optional batch size, strict schema/field and corruption checks, native Arrow writer directed into existing P08 BoundedBytes for bounded representation; legacy inferred stream preserved. Native parser/table allocations remain within existing native envelope, not claimed as new managed proof.
- Offline after fix: **19/19 PASS**, including 264 composed pairs / 144 cases, exact SDK schema and two record batches, null/dictionary/order vectors, malformed/schema/digest/byte-boundary negatives, actual TLS peer and Host. Further 4/4 targeted Arrow methods passed, including independent actual TLS File response → Core projection with exact mixed values and corrupt response rejection; initial fixture omitted required explicit public schema and was corrected using the existing v1 schema contract, not relaxed. No source change after the 19-method run for that fixture correction.
- Online: documented [HTTPBin](https://httpbin.org/) diagnostics, actual approved public POST echo, 2 live HTTP 200 / 3668 bytes / settled. IPC File with two batches, 3 independent expected rows, returned exact candidate wire SHA256 `bc075e58abaca0017a0050f90cf58caede58d54987c4b3cdcf6d5d00002cdd77`. Initial online comparison wrongly required identical bytes between two different valid IPC writer layouts (650 vs 658 bytes), while independent SDK verified both schema/2 batches/3 rows; corrected oracle to verify SDK structure and exact transport echo of candidate bytes without changing source. HTTPBingo binary preflight noncanonical data URI not used. Online scope diagnostic encoding/transport only. Raw logs and driver in independent P17 evidence directory.
- B07.10: implementation and scoped behavior verified; final P17 Linux/Windows and native suite pending. Reference: [Apache Arrow IPC](https://arrow.apache.org/docs/python/ipc.html).

### Slice D02.3 — explicit internal filters and continuation

- Baseline: 2 positive test errors in 3 methods, internal filter declaration rejected; final mapping required all selection keys. Existing Host exact selection preserved.
- Optional pinned `internal_filters` maps selection key to a typed explicitly projected public field. Validator checks selected key, public closed schema, exact scalar value type and excludes internal keys from every step wire mapping; terminal wire mapping still exactly covers all external keys. Technical equality selection after existing schema/projection. Raw source records govern cursor/keyset/offset progression; selected rows govern result/delivery/dedup. No change to authority, checkpoint format, resource limits or P16 gates.
- Offline **31/31 PASS**, including real TLS peer showing no internal parameter in request, exact selected output, empty selected first page followed by valid continuation, invalid undeclared/wire-mapped/type/field rules denied; existing paging/projection, base and Arrow modules. Online actual public Rick & Morty episodes GraphQL with local-only `match=Pilot`: three HTTP 200, exact `{"code":"1","title":"Pilot"}`, 2424 bytes, settled. No filter in approved wire template; exact peer behavior independently tested offline.
- Affected durable path: isolated PostgreSQL development cluster reused with separate `phase2_dev_p17` database, role, marker and key; initial two executions failed due missing existing identity guard read privilege. Verified P16 test role already had pg_read_all_settings; reused that role membership only for P17, no operational or P16 role/data change. Actual fresh Host recovery with first 2 dispatches/selected row, then new session/one dispatch/second selected row; complete exact ordered output and settlements. Existing independent P16 two-Host regression also passed: **2/2** in 58.993s. Isolated PostgreSQL stopped, data retained. No P16 gate reopened and no product integration.
- D02.3 scoped implementation and evidence verified; final P17 Linux/Windows regression pending. Raw driver/logs in independent P17 evidence directory.

### Slice B07.4 — Protobuf descriptor and complex fields

- Reproduced valid dependency-order failure in `DescriptorPool.Add` when approved FileDescriptorSet has import after dependent (2 errors). Initial negative expected rejection of identical repeated descriptor (1 failure); adjusted to preserve existing valid identical duplicates, reject conflicting duplicates/missing dependency, rather than invent a restriction.
- Narrow `read_payload.protobuf` correction: resolve dependencies within the same hash-pinned descriptor set via stdlib topological ordering; no external retrieval or new dependency. Identical repeated descriptors preserved, conflicting names rejected, missing deps/cycles fail closed. Existing native SDK, unknown policy, ByteSize budget and IsInitialized preserved.
- **32/32 offline PASS**: independent SDK literal construction across nested, packed/repeated signed ints, map, enum, oneof, binary, precise int64, floating and repeated string; proto2 required fields, unknown reject/skip, truncated and byte budget negative, exact real TLS wire via existing Host. Existing codec/base/Arrow regressions successful.
- Actual online public echo: 2 HTTP 200, 1280 bytes, exact independently generated wire SHA256 `8639e7e1d58e8c51b8fc82d755b7b2f8b5ef5ebcf1cf26ce90e7b974d4ed1650`, oneof raw, packed [-1,0,9], settlement success. Public technical diagnostic, not banking/product. Raw logs preserved. [Protocol Buffers encoding](https://protobuf.dev/programming-guides/encoding/).
- B07.4 implementation/scoped evidence verified; final P17 Linux/Windows and native regression pending.

### Slice A03.2 / A03.1 / F01.1 — media negotiation and application headers

- Reproduced actual q=0 defect: ordinary GET accepted explicitly forbidden JSON through wildcard; multi-media approved POST contract unavailable (1 failure, 3 errors). Existing scope/digest and typed custom-header mechanism retained.
- `source.py` now evaluates RFC9110 media ranges with quoted params, case-insensitive charset, q=0, wildcard and most-specific precedence, rejects ambiguous/malformed values, preserves actual Content-Type; existing replay/GET/POST paths consume the same predicate. Optional pinned `accept_ranges` on resource-aware plan step uses existing `step_spec` and wire digest; decoder still expects exact approved type, including before incremental data delivery via existing scope options. Existing single-type/quality and authority semantics unchanged. No general new MIME/Payload registry or policy.
- Offline 29/29 first correction and 27/27 final targeted regression PASS, covering actual TLS peer, received exact ranked accept/language/charset, forbidden/wildcard/vendor/parameter cases, explicit unsupported representation rejection, streaming/transport/header controls. Live actual public HTTPBin echo through reference Host: 2 HTTP 200 / 1726 bytes, exact Accept with multiple media and q values, custom typed name, list combined value, language and charset, settled. Diagnostic L1, not business data.
- A03.2 scoped implementation and evidence verified. A03.1 custom names, case-insensitive and combinable list evidence verified; separate repeated non-combinable physical field lines and fixed header-specific caps remain OPEN pending a reviewed wire multi-value representation and accounting contract; do not broaden reserved/sensitive headers. F01.1 improved MIME negotiation; comprehensive decoder/charset/ordinary-vs-vendor differential remains open. [RFC9110](https://www.rfc-editor.org/rfc/rfc9110.html).

### Slice E04.3 — existing trusted signer evidence

- No operational source change. Real TLS peer verifies HMAC over actual method, canonical authorized URL, MIME, pinned custom header and exact dispatched body SHA256, rejects intentionally wrong body commitment, and existing provider-absent case has zero dispatch. Separate RFC9421-style HMAC message-signature fixture covers exact method/target-uri/content-type components via existing Signature-Input/Signature hook; signatures not present in public output or audit. Initial peer mismatch was independently localized to test-only port rewrite (matching body digest and mime, peer host had ephemeral port); fixture now verifies exact local mapping before reconstructing approved URL. Raw failure preserved, final **3/3 PASS**.
- E04.3 remains **PARTIAL** rather than full PASS: trusted provider interface only allows Signature-Input/Signature, not Content-Digest for RFC9421 body coverage. HMAC body coverage proven; RFC9421 full body coverage needs explicit approved extension to existing provider contract. Real online signed service requires compatible approved scoped signer/credentials; none supplied, **BLOCKED**. No external credential request, synthetic private signing data sent online, key registry or new signing engine. No change to reserved headers.
### Slice C04.3 - Connect RPC

- Correction to initial triage: existing `read_frames.py` already handled Connect streaming envelopes and the legacy test `test_rpc_stream.test_web_connect`. Missing was an explicit pinned Connect unary/stream contract, generated protocol and compression headers, compressed terminal-envelope handling and terminal error propagation.
- Reproduced 3 test methods / 6 subcase errors on baseline. Narrow changes reuse existing transport, resource bounds, approved `step_spec`, header allowlist and decoder. Optional `connect_rpc` declares JSON/Protobuf unary or finite streaming, response gzip opt-in; Connect protocol headers generated only for declared mode, reserved custom overrides denied. Terminal frame metadata validated; error code is typed without leaking server error contents. No autonomous RPC channel/WebSocket or new dependency.
- Actual local TLS peer with reference Host and literal independent frames: JSON/Protobuf unary and gzip server streaming, compressed terminal metadata, unary HTTP error and terminal RPC error; **19/19** targeted Windows tests passed, including existing RPC, negotiation, protobuf and V2 protocol regression. Host settlement retained.
- Live diagnostic: official [Connect protocol](https://connectrpc.com/docs/protocol/) demo `Introduce` (synthetic public name). Two pre-dispatch fixture validation errors corrected without changing runtime. Two actual attempts returned HTTP error; final HTTP 403, one dispatch, zero response-body bytes, settled. Source refusal origin not independently proven. Online C04.3 remains BLOCKED, scoped controlled implementation PASS; no claim of full criterion. Raw logs separate.

### Slice B01.2 / B08.1 / B08.2 / B08.3 - existing binary and document consumers

- Correction to original triage: the deployed Core already has a PDF and XLSX parser (`content.py:_read_document`, `parsers.py:parse_document`) and real MCP document tool. Reuse rather than write an engine. P13 opaque codec already preserves exact outbound bytes, decoder intentionally exposes size/SHA only (8 P13 scoped regression tests). No approved POST raw-byte-to-document consumer binding; no unrestricted raw response exposure. DOCX and image content consumers are not implemented/approved. No independent OCR, image or Office engine added.
- Reproduced actual TLS GET oversized document: 2048 decoded bytes under approved 1024-byte cap. Source attempted to charge entire chunk; Host rejected record and then detected ambiguous settlement (one failure in 23 targeted methods). Source failed closed, but reservation settlement not correct. Narrow `source.py:fetch` now reuses the established POST bounded charging behavior: charge up to approved remaining decoded bytes, retain actual observed count for diagnostic, reject excess before retaining/dispatching to document parser and settle exactly the charge. No ceiling increase, authorization/Host/receipt contract change or misleading success. Covers redirect/retry/no-content and normal GET accounting paths.
- Final **26/26** targeted Windows tests pass; independent synthetic PDF text and XLSX exact values/null, actual TLS peer, hash equality on exact bytes, wrong/truncated magic and oversized input, reference Host one dispatch and budget settlement. Existing actual MCP SDK document chain, negotiation and P13 preserved. Oversize actual 2048 reported, charged 1024 approved and settled, no document delivered.
- Live GET through existing document tool/reference Host: [W3C dummy PDF](https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf), HTTP200, 13,264 bytes, exact public text, SHA256 `3df79d34abbca99308e79cb94461c1893582604d68329a41fd4bec1885e6adb4`, settled. [Microsoft official Financial Sample](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-excel-stunning-report), HTTP200, 83,418 bytes, actual Sheet1 and exact documented header Segment/Country/Product, SHA256 `c3f17156ab7c192571ecfc742e88c16a4b7243a4d4b4a420fcb68dec44e10196`, settled. Earlier XLSX request assumed sheet name financials (actual Sheet1); invalid selection rejected, second reporting attempt exposed error, final correct no-sheet selection PASS. No format remapping.
- B01.2 exact transfer to existing GET document parser and raw outbound opaque P13 proved; arbitrary POST consumer transfer stays PARTIAL/BLOCKED pending approved binding. B08.1/B08.2 actual GET content extraction verified, partial for POST consumer and wider OpenXML (DOCX). B08.3 full image processing BLOCKED: no existing approved image-content consumer or new dependency allowed; binary delivery alone is insufficient. No acceptance inflation.

### Slice F01.1 / F02.1 / U07 - exact public typed projection and MIME

- Reproduced actual v2 contract rejection of explicitly approved one-array wildcard and HTML link/title attribute (2 errors in 4 methods). Vendor +json exact body, MIME mismatch and BOM precedence originally passed; preserved rather than redeveloping. Narrow v2 `read_projection.py` supports exactly one explicit array expansion with closed array schema/public evidence, including missing member/cardinality and cumulative existing records cap; existing literal key path syntax unchanged. HTML extraction permits explicitly selected `href` on anchor (existing same-origin HTTPS safe_link validation, credential/sensitive query names denied, no destination fetch or authority) or `title` attribute. `read_result.py` carries actual response origin only. Non-anchor/external/dangerous links denied; broader external/attribute/XML aggregation not invented.
- New test reproduced percent-encoded observed-secret escape in HTTPS URL projection, fixed by checking standard URI-decoded representation and query using existing observed-secret rule. No new authorization policy or arbitrary attribute extraction. Multiple wildcard and overflow rejected. Original MIME remains unchanged; vendor JSON codec and UTF-16 BOM ahead of approved UTF-8 header verified by actual TLS, malformed body and MIME mismatch fail.
- Local Windows: **37/37** targeted projection, paging, filters, negotiation and extension tests; then **11/11** final projection tests including encoded-secret/cardinality negative and existing nested SECRET cases. Actual TLS peer verifies exact fields, not just count; reference Host settlement. Public synthetic POST diagnostic [HTTPBin](https://httpbin.org/) 1 HTTP200 / 1267 bytes, exact nested object/array and wildcard order, no internal field, settled. Existing actual GraphQL internal filter/three-page and local durable PostgreSQL evidence retained. No P16 gates reopened.
- F01.1 vendor/BOM/negative MIME scoped evidence and existing P13 codec registry verified; full heterogeneous matrix remains for independent P18. F02.1 scoped typed nesting, arrays, one wildcard, selected public anchor/title, and secret protection verified; other attributes/external-link classification and XML complex projection remain partial under unmerged P10 schema contract. U07 exact projection & paging behavior tested; independent comprehensive SDK matrix and all compositions remain P18, not falsely accepted by counts alone.

## Final P17 disposition (supersedes preliminary triage table)

| Criterion | Status | Corrected commit(s) | Controlled evidence | Online evidence | Residual / boundary |
|---|---|---|---|---|---|
| A03.1 | PARTIAL | aca0563 | 27/27 targeted; actual peer custom typed names, list and language/charset | 2x HTTP200, 1726 bytes | Distinct repeated physical non-combinable fields and header-specific fixed caps require reviewed multimap / wire-digest and budget contract; no allowlist expansion. |
| A03.2 | PASS_WITHIN_SCOPE | aca0563 | 27/27; explicit q=0 specificity, exact selected representation | 2x HTTP200; exact ranked Accept and params | No global acceptance or alternate unapproved decoder. |
| B01.2 | PARTIAL | 145d24c | P13 exact outbound; TLS document hash and byte settlement 26/26 | PDF/XLSX GET HTTP200, hashes and extracted contents | Approved POST binary consumer binding not established; no arbitrary raw exposure. |
| B07.4 | PASS_WITHIN_SCOPE | d5fbe2d | 32/32; independent protobuf SDK vectors and dependency order | 2x HTTP200/1280 bytes exact golden wire digest | Pinned schema and no external import; native final gates below. |
| B07.10 | PASS_WITHIN_SCOPE | 67b0b08 | 19/19 + 4/4; independent Arrow file and stream schema/batches | 2x HTTP200/3668 bytes exact candidate wire and SDK fields | Existing native OS and bounded writer retained. |
| B07.13 | PASS_WITHIN_SCOPE | 02e211f | 33/33; independent RFC4648 and non-UTF8 vectors, secret denial | 2x HTTP200/1720 bytes | Legacy text and canonical padding retained. |
| B08.1 | PARTIAL | 145d24c | 26/26; PDF existing parser actual TLS exact text | W3C HTTP200/13264 bytes exact text | Existing GET path proven; approved POST binding absent. |
| B08.2 | PARTIAL | 145d24c | 26/26; XLSX existing parser exact typed cells/null | Microsoft HTTP200/83418 bytes exact sheet/header | Existing XLSX GET proven, DOCX/POST consumer not approved. |
| B08.3 | BLOCKED | 145d24c | Existing parser inventory: no approved image-content consumer | No compatible approved image consumer | New image/OCR engine or dependency explicitly excluded. |
| C04.3 | PARTIAL | 1f9ecd1 | 19/19; real TLS unary JSON/Protobuf and finite compressed streaming/terminal errors | BLOCKED: public demo HTTP403, settled; origin of refusal unknown | Live compatible source/witness required. |
| D02.3 | PASS_WITHIN_SCOPE | f5f9627 | 31/31; wire excludes internal filter, empty selected page progresses; PostgreSQL 2/2 | 3x HTTP200/2424 bytes, exact Pilot result | P16 positive L07/L08/T12 untouched. |
| E04.3 | PARTIAL | 44eb751 | 3/3 actual TLS signer, method/URL/header/body HMAC, signature components | BLOCKED: no approved scoped live signer | RFC9421 Content-Digest provider extension requires authorization. |
| F01.1 | PARTIAL | aca0563,e1bddaf | 37/37; final 11/11; vendor+json and BOM, exact MIME mismatch denial | HTTP200 public negotiated MIME and nested data; GET PDF/XLSX | Independent all-family MIME consumer differential remains P18. |
| F02.1 | PARTIAL | e1bddaf | 37/37 + 11/11; explicit nested wildcard and anchor/title, encoded-secret rejection | HTTP200/1267 bytes, exact nested result | Remaining wider XML/external attribute aggregation contract / P10 not merged; independent SDK coverage. |
| U07 | PARTIAL | f5f9627,e1bddaf | 31/31, PG 2/2; 37/37 + 11/11 exact typed projection and paging | GraphQL 3x HTTP200/2424 bytes; public echo 200/1267 | Full independent SDK/combination and mutation oracle remains P18. No reopen P16. |

**15 criteria:** PARTIAL=9, PASS_WITHIN_SCOPE=5, BLOCKED=1. Scoped PASS is not global V3 acceptance. All 36 historical family dispositions and original criterion hashes are recorded in the existing register; all preceding register data and 168-row ledger remain untouched. P10 PR29 remains draft/open; P16 L07/L08/T12 remain open as decided.

## Final fixed-source verification

- Candidate 911d67439625421e0ed7c78b05b5080b1b917e46; source tree cfe1adb3f42f13ed8e9818f6894240b731500ba7; candidate-tests tree 567cf45f1bf2f9f1e5b8881f6f6cf5140d3749f1. Earlier author metadata correction preserved every commit tree; current commit attribution verified as Brotherlouiee.
- First CI [51673349320](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/51673349320): 224 executions per OS, 222 successful; two harness errors each (GraphQL Node reference package not provisioned; legacy tests package import root missing). Corrected only CI from existing P15 lock; no runtime or test case changes.
- Final CI [51673854616](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/51673854616): **Windows 234/234, Linux 234/234**, 230 source/targeted regression + 4 actual native P08 gates per OS; no skips; no production traffic. Native and raw test logs retained in artifacts 17804540320 and 17803966559. SHA256 and job IDs in register.
- Independent GraphQL npm oracle pinned lock installed and verified on both lanes. Actual PostgreSQL D02.3 fresh-session targeted regression previously 2/2 on Windows isolated P17 account; no second full P16 suite. Final candidate source tested directly, not the pre-existing frozen Wheel; no operational upgrade.
- Source/CI commits limited to PR39, no main or PR22 merge. The disposition commit changes only this report and existing register, not tested code/test trees.

## Mission acceptance crosswalk

| AC | Disposition |
|---|---|
| AC01 | PASS: exact merged baseline, PR22 only |
| AC02 | PASS: all 15 historical criteria dispositioned |
| AC03 | PASS: all 36 family cross-references; prior states retained |
| AC04 | PARTIAL: demonstrated separable defects corrected; approved POST-document/image consumer, header multimap and signer contract decisions remain |
| AC05 | PASS: reused native codecs, Host, parsers, paging and existing controls |
| AC06 | PARTIAL: q=0, wildcard and known bounds corrected; header-specific caps require reviewed resource/wire contract |
| AC07 | PASS_WITHIN_SCOPE: local reference Host, negative and native gate tests, no policy or authority expansion |
| AC08 | PASS_WITHIN_SCOPE: both native test lanes 4/4 plus managed and policy regressions; no full recertification of every native codec |
| AC09 | PASS: fixed source independent controlled tests 230/230 on each OS |
| AC10 | PASS_WITH_LIMITATIONS: compatible L1 sources exercised; C04.3 HTTP403, E04.3 no signer, B08.3 no approved consumer |
| AC11 | PASS: live evidence separated from controlled and historical |
| AC12 | PASS: final same-head targeted regression source 230 and native 4 on each OS |
| AC13 | PASS: verified fixed source and tests on Windows and Linux; no deployed wheel or production claim |
| AC14 | PASS: limitations and dependencies stated |
| AC15 | PASS: 168 rows, 165 required + 3 N/A, official criterion hashes unchanged |
| AC16 | PASS: PR39 only, source/toolbox tests/CI/report; no product/backend/tunnel/phase1/skill changes |
| AC17 | PASS: commits, exact trees, artifact IDs and raw logs mapped; live separate |
| AC18 | PASS: this report and register updated; no global acceptance promotion |

## Owner decisions / remaining boundaries

1. A03.1 distinct physical multi-value headers and bounds: review exact header representation/digest/accounting, not a bypass of existing reserved fields.
2. E04.3 full request-body RFC9421 Content-Digest provider extension and compatible authorized live source.
3. B01.2/B08.1/B08.2 POST consumer binding and B08.3 approved image dimensions/content consumer; DOCX only when approved. No OCR/new dependency or generic raw bytes exposure.
4. C04.3 public online source rejected HTTP403; seek compatible authorized source when available.
5. F01.1/F02.1/U07 independent wider combinations/SDK oracle in P18 and existing P10 decisions; no reopening P16.

**Recommendation:** owner review of conditional P17 closure, with residuals traceable and no automatic merge. Do not equate 234/234 cross-platform tests with 15/15 online or product acceptance.


---

## وضعیت جاری اصلاحیه P17 v1.2 — ۲۵ دسامبر ۲۰۲۶

**OPEN — پذیرش زنده فقط در محدوده XLSX احراز شده و داوری مالک باقی است. این PR همچنان Draft است؛ هیچ ادغام یا فعال‌سازی محصول انجام نشده است.** مصوبه جدید مالک: داده واقعی، سرویس طبیعی و مسیر اجرایی واقعی؛ Echo، Mock، آزمون تشخیصی و CI شاهد پذیرش نهایی محسوب نمی‌شوند. وضعیت تاریخی ۵ معیار PASS_WITHIN_SCOPE در نسخه ۱.۱ به معنای پذیرش نهایی زنده نسخه جاری نیست.

### اصلاحات مصوب (کامیت‌های مستقل)
| اصلاح | کامیت | شاهد و حد دامنه |
|---|---|---|
| اتصال مصرف‌کننده موجود PDF/XLSX به POST | `c1f6d03` | کنترل P13، MIME واقعی، Digest، استخراج سلول نوع‌دار و P08 حفظ شد |
| اصلاح پروتکل Peer تشخیصی و شاهد منفی حسابداری | `64faad6` | رفع اختلاف HTTP/1.0 و 1.1 در آزمون، نه تغییر رفتار سرویس واقعی |
| Header تکرار فیزیکی | `cf59a01` | حفظ ترتیب و Wire Digest، حذف سقف اختصاصی غیرمصوب، کنترل هدر رزروشده و امنیتی؛ ۳۵/۳۵ تشخیصی |
| رفع نقصی که با فایل واقعی XLSX کشف شد | `421a92a` | Workbook واقعی لیتوانی فاقد dimension؛ پیش از اصلاح رد، پس از اصلاح تطبیق مستقل محتوا؛ ۸/۸ رگرسیون |
| تکمیل HTTP Message Signing | `2d5e833` | RFC9530 و RFC9421 با Provider موجود، ۱۶/۱۶ کنترل‌شده؛ سرویس/اعتبارنامه واقعی امضاشده هنوز احراز نشده |
| تکمیل DOCX و PNG/JPEG | `9870796` | وابستگی‌های مصوب python-docx/Pillow، مصرف‌کننده موجود، فایل‌های واقعی دولتی/NOAA در تشخیص مستقل؛ مسیر واقعی POST عمومی هنوز باز |
| اتصال RuntimeController/Host موجود به Runner نامزد | `4c35d62` | Wheel/Manifest پین‌شده، بدون مسیر موازی یا تغییر Backend عملیاتی |
| احراز هویت فرزند venv در Windows | `4c6bb21` | بررسی PID/parent/image با handle واقعی؛ CI همان نسخه هنوز خطای Job داشت |
| رفع تداخل Job واقعاً بازتولیدشده | `e6eb581` | حفظ SDK MCP، راه استاندارد CPython برای فرزند همان venv، Job مشترک P08 و کنترل پاک‌سازی؛ ۷/۷ آزمون نصب‌شده Windows |

### شاهد زنده واقعی L1 — XLSX
- مالک هش دقیق فایل اختیار موجود را تأیید کرد؛ از Runner واقعی نصب‌شده با شماره نسخه `0.2.7.dev13`، بدون Fixture، Mock، Replay یا Cache، یک درخواست POST خواندنی به [سرویس رسمی آمار لیتوانی](https://guides.dataportal.gov.lt/docs/api/guides/downloading) ارسال شد.
- HTTP 200، TLS verified، ۵٬۳۶۹ بایت، ۲٬۲۶۶ms شبکه، ۱۲ سلول نوع‌دار، سه رکورد جمعیت (۲۰۲۶: ۸۴۳۱۹، ۲۰۲۵: ۸۵۸۰۲، ۲۰۲۴: ۸۶۵۹۵). دقیقاً مطابق [مرجع مستقل رسمی](https://guides.dataportal.gov.lt/docs/api/guides/overview).
- بایت پاسخ SHA256: `cd0f4484ef31d593e890ca3ff97ab4c758fdd4ee176591a27f06c0c3d36804a6`؛ رسید Audit SHA256: `92e7656f65c0a217323198f44f25798fe0e7a9be94dca3167dacf2784499fc4b`. یک Dispatch، تسویه کامل، `evidence_complete=true`، تطبیق رسید منابع، صفر پردازه باقی‌مانده. وضعیت Runner: PENDING_OWNER_REVIEW. AC06 شاهد مستقیم کافی دارد؛ B08.2 (DOCX هم) همچنان PARTIAL است.
- این آزمون، آزمون بانک یا پذیرش محصول نیست. بررسی جداگانه بانک گردشگری به درخواست مالک روی نامزد قدیمی Backend، پس از Restart توسط مالک، دو خواندن زنده موفق و سومِ وام ازدواج رد شده؛ ۳ call/۲ request، settled=true، completed=false. علت مجزای محدوده لینک کوتاه/Redirect در مسیر قدیمی باید در مأموریت مستقل اصلاح شود؛ هیچ کد یا پروفایل عملیاتی با این PR تغییر نکرد.

### نسخه ثابت و رگرسیون
- [CI نهایی 51774089502](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/51774089502) روی `e6eb5815b2670570b642e76e40233e1324748f1e`: Windows **272/272** (۲۵۴ سورس، ۱۱ Native P08، ۷ Runner نصب‌شده)؛ Linux **267/267** (۲۵۴+۱۱+۲)، بدون Skip. این شاهد رگرسیون است، نه پذیرش همه قابلیت‌های زنده.
- پیش از اصلاح Job، [CI 51771909947](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/51771909947) در Windows شکست خورد؛ حذف Job SDK به‌تنهایی کافی نبود و دوباره WinError 5 در پردازه دوم مشاهده شد. CPython venv redirector نیز Job جدا ایجاد می‌کند؛ با استفاده از رفتار استاندارد spawn و حفظ sys.prefix و منشأ بسته، Worker و verifier در Job واحد پذیرفته شدند. Patch ناموفق ادغام نشد.
- Wheel Windows `2435f9c2723ab88130e50a133c84a391415de5da03739bdaeac1d112132605d4`؛ Manifest `b662a59db022af41c621914a28b9a4887151dc178e6ed67885b86568754a0c17`؛ Lock `dbe003e01a350732848cc184c06368a637a966ad5458bb7c6c7e097d3498d2df`.
- هر ۹ کامیت v1.2 مستقیماً در GitHub از حیث نویسنده و ثبت‌کننده به حساب مالک **Brotherlouiee (95291836)** تطبیق داده شد.

### وضعیت موارد باز
- A03.1/A03.2: تکرار فیزیکی و negotiation در کنترل‌شده اصلاح/احراز؛ شاهد سرویس واقعی سازگار برای پوشش کامل باز.
- B01.2/B08.1/B08.2/B08.3: XLSX واقعی موفق؛ PDF/DOCX/PNG/JPEG واقعی از مسیر POST هنوز احراز نشده‌اند. شواهد خواندن فایل واقعی در مرحله تشخیصی جایگزین پذیرش نیست.
- B07.4/B07.10/B07.13/C04.3: منبع واقعی Protobuf/Connect 403، Arrow در منبع عمومی دیگر TLS EOF، Base encoding هنوز منبع طبیعی سازگار ندارد. علت خطای مقصد، نقص قطعی سورس اعلام نشده است.
- E04.3: پیاده‌سازی RFC و شاهد مستقل کنترل‌شده موجود؛ Provider/سرویس واقعی مجاز باز.
- D02.3/F01.1/F02.1/U07: شواهد واقعی XLSX و تاریخچه محدود؛ پوشش وسیع‌تر Schema/Paging و Oracle ترکیبی در P18 و P10، نه بازگشایی P16.
- مخرج ۱۶۵ REQUIRED و ۳ N/A و معیارهای اصلی ثابت است؛ PR29، P16 L07/L08/T12 و T22 باز نشده‌اند. **عدم پذیرش کامل، نه خاتمه مشروط.**
- این بخش و رجیستری موجود در همان شاخه ثبت شده‌اند؛ تمام شواهد خام خصوصی محفوظ‌اند. هیچ داده خصوصی یا اعتبارنامه منتشر نشده است.


### ماتریس شواهد معیارهای اصلی نسخه ۱.۲

|معیار|وضعیت نسخه ۱.۱|وضعیت فعلی|شاهد و مقصد پیگیری|
|---|---|---|---|
|A03.1|PARTIAL|OPEN_REAL_WITNESS|35/35 integrated diagnostics; independent HTTPX/curl repeated physical lines, exact order/digest and empty field; no real service verified physical non-combinable fields. P17 real service witness|
|A03.2|PASS_WITHIN_SCOPE|OPEN_REAL_NEGOTIATION_WITNESS|LDP actual MIME selection and rejection diagnostics; real q/representation negotiation not yet witnessed. P17 real negotiation|
|B01.2|PARTIAL|PARTIAL_REAL_XLSX|Actual native Runner XLSX POST 200/5369 bytes/12 cells, settled and reconciled; PDF path controlled only. P17 real PDF|
|B07.4|PASS_WITHIN_SCOPE|OPEN_REAL_WITNESS|Real Buf JSON and Protobuf public RPC rejected HTTP403 in reference Host, not a confirmed codec defect. P17 compatible real protobuf service|
|B07.10|PASS_WITHIN_SCOPE|OPEN_REAL_WITNESS|Public ClickPy endpoint TLS EOF; alternate ClickHouse discovery did not run (authorization changed before reviewer could apply). No dispatch or source result claimed. P17 compatible natural Arrow service|
|B07.13|PASS_WITHIN_SCOPE|OPEN_REAL_WITNESS|Independent codec and TLS diagnostic tests; no genuine read-only POST Base16/32/64/URL source matching contract. P17 compatible real source|
|B08.1|PARTIAL|OPEN_REAL_POST_PDF|PDF parser and native POST diagnostic complete; real W3C PDF GET diagnostic, actual DEFRA PDF POST HTTP500. No valid live POST PDF. P17 natural PDF source|
|B08.2|PARTIAL|PARTIAL_REAL_XLSX_DOCX_OPEN|AC06 live XLSX passed with official independent reference values; DOCX real files diagnostic parsing and native POST control only, no compatible actual DOCX POST. P17 natural DOCX source and required GET contract review|
|B08.3|BLOCKED|OPEN_REAL_IMAGE_ROUTE|PNG/JPEG native POST diagnostics and real NOAA file parsing/size/hash/dimensions; actual DEFRA PNG endpoint empty, WMS GET only. No natural POST image witness. P17 real compatible image source|
|C04.3|PARTIAL|BLOCKED_COMPATIBLE_REAL_CONNECT|Buf real endpoints 403 for JSON/Protobuf, 1 dispatch each/settlement; origin of denial unknown. No bypass or new Connect implementation. P17 actual approved compatible service|
|D02.3|PASS_WITHIN_SCOPE|OPEN_LATEST_REAL_CONTINUATION|Historical real Rick and Morty catalog GraphQL; controlled exact internal selection plus PostgreSQL fresh-session recovery. Not current candidate natural final witness. P17 current real source; P18 combination|
|E04.3|PARTIAL|BLOCKED_REAL_SIGNER|16/16 independent controlled RFC9530/9421, HMAC/Ed25519 + exact content/body. Existing Runner refuses unprovisioned provider; no approved actual signer credential/service. P17 actual existing trusted provider and service; no new security service|
|F01.1|PARTIAL|PARTIAL_REAL_XLSX_MIME|Real exact spreadsheet MIME and independent typed values, controlled all existing targeted formats; broader combination/other actual sources open. P17 direct real sources; P18 combination|
|F02.1|PARTIAL|PARTIAL_REAL_TYPED_XLSX|Actual typed cell projection 12/12, native test regressions; real nested DEFRA JSON direct diagnostic only. Wider XML/Schema depends P10 and P18. P17 direct necessary defects; P10/PR29, P18|
|U07|PARTIAL|OPEN_REAL_COMPOSED_WITNESS|Targeted composition green, historical durable recovery; exact real XLSX only single read not proof of paging combinations. P18 matrix; P16 L07/L08/T12 untouched|

### معیارهای مکمل اصلاحیه

|معیار|نتیجه مستند|
|---|---|
|AC01|OPEN real source physical repetition; implementation and controlled evidence complete|
|AC02|PASS_STATIC: removed unauthorized header-only caps; protocol and P08 retained|
|AC03|OPEN real signing service; RFC implementation and controlled evidence|
|AC04|PARTIAL: real XLSX binary binding; other real consumers pending|
|AC05|OPEN real PDF POST|
|AC06|PASS_REAL_L1_TECHNICAL: actual XLSX complete with independent official values; owner acceptance pending|
|AC07|OPEN DOCX real route, diagnostics complete|
|AC08|OPEN image real route, diagnostics complete|
|AC09|PASS_EFFORT: targeted real Connect source rejected, evidence retained; actual capability open|
|AC10|PASS_CONTROLLED_REGRESSION_ONLY; real evidence partial; P18 not started|
|AC11|PASS_WITHIN_REAL_XLSX_SCOPE, all other real capabilities still open|
|AC12|PASS_WITHIN_REAL_XLSX_SCOPE, all other real capabilities still open|
|AC13|PASS_CONTROLLED_ONLY|
|AC14|PARTIAL_REAL_XLSX; compatible real sources outstanding|
|AC15|PASS_CONTROLLED_FIXED_SOURCE_WINDOWS_LINUX|
|AC16|PASS all nine current published commits author/committer verified|
|AC17|PASS no product changes/merge/restart by agent|
|AC18|PASS current and prior dispositions preserved; not final closure|


## 25 December 2026 - Iranian-bank live source follow-up (P17 remains OPEN)

- The owner restricted further sources to Iranian banks. Saman's public circular PDF and BSI's public PDF/XLSX links are discoverable **GET**, not proof of P17 binary POST. Screening 26 candidate institutional addresses yielded 12 public pages, 11 connection/parse failures, two unverified redirects and one HTTP error. The official directory request returned a rejected page; screening is not certification of 26 licensed institutions or successful MCP execution.
- A public Tejarat search POST (public form at https://www.tejaratbank.ir/web_directory/2336-Contract-Forms.html) returned HTTP 200 / 105,132 bytes through independent HTTPX discovery, with 857 results in eight public categories. This is the independent source reference, **not acceptance**.
- The owner approved exact digest 12b899e1af3546fff33c89f36396035f9498887b0bd3c5e1649ee789aeeb94d8. The same pinned P17 wheel 2435f9c2723ab88130e50a133c84a391415de5da03739bdaeac1d112132605d4 passed readiness. One public POST was reserved by the real isolated MCP SDK/Host/RuntimeController, with 119 outbound bytes and zero response bytes observed. No successful response, no semantic acceptance.
- Audit result: transport_error, failed resource receipt, evidence_complete=false, inconsistent reconciliation, close_flow denied and request_budget_authority_error. Zero outstanding request reservations and zero active child processes after cleanup; resource flow remains unresolved. Audit SHA256 0e07d7b3fb77cc47a046a4e83f0444f7e744fcd48178fc85b221760bb0b45add. Original transport cause UNKNOWN. Direct GET of the same official public page succeeded with ordinary and P17 guarded transport; no observed proxy and public DNS. No ambiguous POST replay.
- The public error masks the earlier failure because read_flow.py:262-263 raises on close_flow refusal; Host test_host_authority.py:442-451 rejects incomplete/inconsistent resource proof. Required fail-closed behavior stays intact. The actual transport failure is not proved to be a request-count limitation or a bank malfunction.
- Scope clarification requested by owner: this was a private L1 bank-specific profile, with an explicit response projection and preselected tool/arguments in the existing one-use runner. It does not establish product Backend/Launcher execution, autonomous agent tool selection, or automatic response-structure discovery. No product code, profile, startup reference, tunnel, authority control or PR parent changed. No acceptance criterion is promoted.


### 25 December 2026 - approved Tejarat live diagnostic retry

- Exact owner approval b77694a4023d403e31330e72d513fbc3fdf451bd2fca3a90f3b7afde08cf98b0; unchanged bank/form and policy scope, newly pinned wheel 29b0459dd84610beb0cc25aaf82fdbbd7340b32112d876589587fa76ddd7f99e (0.2.7.dev13), manifest a4885af874e64fb19178573c5a5c358944d1d09f550494c4400f60719e0fb4c5. Source e42416d, CI 51784529048 Windows 275/275 and Linux 270/270. Controlled evidence is not final live acceptance.
- Readiness passed; one native L1 POST was reserved and dispatched with 119 outbound bytes. Actual source HTTP 403 (primary_error_code=http_error, source.py:814-815); terminal request_budget_authority_error follows close_flow denial. Resource receipt failed, evidence_complete=false, reconciliation inconsistent, zero outstanding reservations and zero active children after cleanup. No response-content acceptance.
- Audit SHA256 0d917f3f552e5fad8fd9db02eea9bb87918817512470f319c6175c2b1df43a8a; live log SHA256 8c1c7cdb623d8eec5dda17b4f77656b847e73addbad3e3d406255d6341445847.
- Diagnostic correction proved useful: the direct failed boundary is now observed (HTTP 403 on this request), not a guessed request-count cap or a Host rejection before dispatch. Why the remote endpoint refused the request is UNKNOWN. Prior independent HTTP 200 is a different execution; request header differences are not proof of causality. Do not retry the consumed approval, bypass site access restrictions, or weaken settlement. No additional product code or criteria changed. P17 remains OPEN.


### 25 December 2026 - successful real Tourism Bank branch chain on P17 candidate

- Owner approved exact digest bd1423648b9606145be509a8f3bf26923fd4230794840762e00099250e3fc0b3. Reused the existing previously successful bank profile byte-for-byte, observed branch form, ordered real form parameters and cookie/nonce semantics; no operational profile change. Native resource admission used the existing P17 envelope, original authorization of three dispatches and 3,000,000 decoded bytes retained.
- Source e42416d, installed wheel 29b0459dd84610beb0cc25aaf82fdbbd7340b32112d876589587fa76ddd7f99e, readiness PASS. Actual GET form 200/231,799 bytes, actual GET dynamic nonce 200/128 bytes, actual public POST search 200/282,363 bytes; all TLS verified and live network, not replay/cache. Total 514,290 bytes; 20 unique branch numbers/titles/center codes, typed projection complete and no warnings. Exact 20/20 row match against previous owner-executed public branch output; canonical rows hash bf07a5d9689f3f996d4063ad19f4fe9ce7116e6af648a8d7b1edebfc39bc99c8.
- Resource receipt evidence_complete=true, reconciliation consistent, close_flow succeeded, final failure null, outstanding reservations zero and native active child processes zero. Audit SHA256 fdd2a74a65d5b956e3d776c0855fd1b23ac2a3307ee2ed1d236d0759e31230c5; live log SHA256 e93a2c4734d62a052c62b4dbf5e22880ad7ae9a626d3e414bbb6d8f7729225e7.
- Real installed native L1 technical PASS, pending owner acceptance. Additional live evidence for F01.1 HTML representation and F02.1 typed projection, and a real composed form chain, not full coverage of their broader criteria or U07 durable paging. The three-step form chain is not a D02.3 page-token continuation witness. It does not establish full product Backend/Launcher autonomy, binary POST, signing, or physical header repetition. P17 remains OPEN. For untested features, first Tourism/Saman, then other Iranian banks where those capabilities are absent. No source or authority changes in this evidence commit.


### 25 December 2026 - successful generic GET page-count paging and complete BSI live result

- Owner approved general GET page-count support and removal of artificial test result ceilings. Public source https://www.bsi.ir/branchsearch/index.aspx explicitly uses GET https://apps.bsi.ir/api-shift/get_info with current_page/total_pages, not a guessed endpoint. Existing Saman/Tourism branch routes provide tables/form reads rather than this JSON page-count contract.
- Root causes reproduced: former paging validation dereferenced payload POST codec on GET and rejected the natural contract before dispatch. New opt-in version 2 page/count paging accepts GET with exact pinned origin/path and fixed query bytes, only numeric page position advances; Host independently derives allowed page and enforces exact grant, body absence, sequence, immutable filters, continuation checkpoint, expiry and existing resource budgets. No changed previous POST contract, no artificial hard page/record ceiling. Controlled prior/next page, wrong-page, duplicate query, mismatched filter, empty data, partial result, fresh checkpoint resume and tampering tested.
- Live negotiation diagnosis: exact URI, honest existing agent identity and guarded TLS, Accept application/json received HTTP 200 text/html 111-byte unauthorized-address page. Official site's published normal fetch uses Accept */*; with only that negotiation difference, 50 real JSON rows returned. Use existing accept_ranges for the source-observed request separately from accept for expected JSON; never globally change Accept, spoof identity, bypass access controls or automatically replay. New direct tests assert wildcard does not accept HTML error or advance.
- First successful live page returned 50 exact rows with correct partial receipt because SDK injected its default limit. A second fixed 200 ceiling existed in both ToolSpec schema and MCP handler. Candidate runner requests the existing authorized record budget instead of default 50 or fixed 200; no new limit in bank rule, plan, approval, or resource policy. Only registered read-contract limit's artificial upper cap removed in schema and handler. Explicit caller limit and existing legacy unrelated tool behavior, authority and resource ceilings preserved. Tests verify a 1024 authorized request and reject exceeding the existing record grant.
- Final owner-approved run 0fb51c3fc74e91484c51e85c30e85e15be080b43b6779b88863503b3cc4ca851, exact wheel 1dad38004d47d869e8766629331591d260560bc9e464a8baca1a042bb3e6c5b1, manifest 73c40c8fe18727e4d3ea5994fc7230f1e2d998b2757d830b98c8e1cb8fd0a723. Actual six GETs, pages 1..6 each HTTP 200, JSON, TLS verified, live network not cache/replay. 149,212 decoded bytes, 288 unique IDs and branch codes; every projected row and all six response digests exactly equal independent official source reference (reference SHA 89c0236499494cb2f47e703f2d7d94a920d8de02ee6a40c9c31f864f8c67a60c), canonical row SHA 2e29ebad5121f6dfeca936e29e5b6a4367e4d60205ffe7ab7231575915551da6. No incomplete-read warning. Full resource receipt, consistent reconciliation, flow close successful, zero outstanding reservations/active processes; audit SHA 39e6c41f2ac4e9a60fc2fd426151dd85499976cbf496a6cb8a571587038f453e, live log SHA f0b0eeca8604296a7ae4198b2169c00f97f2274a87c06b63a280ca9722561726.
- Prior paging regression 93/93. Final direct suite 12 scenarios; final relevant regression 85/85 distinct (78 successful plus 7 in initially unloaded test_core_r02 after correcting local import, no source modification). Two deterministic builds identical. Manifest input comparison after preserving repository LF: 46 exact files, three semantically identical CRLF-to-LF normalizations (run_post_candidate.py, contracts.py, server.py); normalized bytes and AST independently verified. Exact live wheel/hash retained; repository CI tests normalized source separately.
- Real installed native L1 technical PASS for generic page-count GET and typed JSON full result; not full P17. A03.2 natural negotiation, F01.1/F02.1 and U07 have additional evidence, remaining broader protocol/representation combinations open. D02.3 fresh checkpoint continuation controlled, not yet live persistent cross-session acceptance. No product Backend/Launcher, active profile, tunnel, P16 store, other bank configurations or production deployment changed.


### P17 v1.2 — Real bank GET document consumer, BSI XLSX

- Owner approved reuse of the existing strict native document consumer for terminal GET. Previous validator required POST; updated validation admits an exact GET without body, paging or mapped wire filters. The Host independently binds the selected document ID to the approved bank and exact URL. Existing parser, resource admission and POST contract remain unchanged.
- 59 direct/relevant controlled tests and 3 native GET tests (PDF, XLSX and wrong MIME rejection) passed. Two identical candidate builds; all 49 manifest inputs match working source exactly. Candidate wheel b6176305b87cd13da51b00e544ee02a38efebf02fefbbeff707d298b9f4c0515; manifest c5f85795c734e218220718e260dc30c6f6345c76fe47a51accdbbe595d3ce689.
- Owner-approved exact BSI GET (`ac43134bd7fa3fda9c2b37ccee039dc4160f375519d60924e1a7cabba783b8bc`) ran through the candidate MCP SDK, RuntimeController, native Host authority and strict existing XLSX decoder. Official source https://www.bsi.ir/files/form-cheque.xlsx (linked by https://www.bsi.ir/Pages/formsforcheque.aspx): one real HTTPS GET, HTTP 200, verified TLS, network/live, 27069 bytes, exact SHA256 ae9e57e10f0786d18a1b01c3a507bd789980efd031d1e3e9f8766c6549bff4d0. Complete Sheet1: 42 rows * 19 columns = 798 distinct coordinate/value records, including empty cells; exact independently checked openpyxl values and types, no mismatch. Resource receipt reconciled; closed with zero unsettled operations. Audit e1e36806f54295b8f79423abc6d2124d7174e903d75a408ffa564f7a000656a0; live log 5d5ba3a488844d75d7f841e79dabe124a7a41d4c657c4d976c4a4975e5b06b9f.
- PDF Saman remains OPEN: source downloaded all 592972 bytes with exact reference hash, but primary invalid_read_flow, close_flow denied and receipt unresolved. Independent source header diagnostic observed repeated public-response cookie fields; the approved rule had no cookie slots. Exact originating control is not preserved in the terminal error. No authorization bypass, silent replay, change to cookie controls, or false PASS.
- Evidence confirms XLSX GET through native MCP L1, not production Backend/Launcher autonomy, POST binary, specific PDF live success or completion of P17. Existing authorized resource envelope unchanged. No operational change, merge, or restart.


### P17 v1.2 — Stateless terminal document GET cookie correction

- Prior real Saman PDF transport returned the full exact 592972-byte document but flow was rejected. An independent real response-header check reproduced `COOKIE_UNEXPECTED` with nine physical Set-Cookie fields. The native controlled reproducer failed before the change.
- Owner approved a generic bounded-scope correction. Final strict document GET with no cookie authority, paging, send/set, transition or precondition discards incidental response cookies immediately; repeated fields are not cookie slots or grants. No cookie is stored or resent; transient values still participate in the existing no-secret-output check. All other paths retain existing `receive`/`outgoing` controls. No host or bank name special-case.
- Two identical builds; 49 manifest inputs match working source exactly. Candidate wheel f87772ad83c42aa2857ac433a9910b8dea0f672674d2be7d4c46a9b1225c5b90; manifest 1c3b191fd1dbda0aa71c3d3ed964b21de4b7cab02b7abe498d37c27f3fa03749. Controlled tests: 34 distinct final direct/native scenarios and 14/14 installed session integration tests (148.474 s). Retained failed attempts: initial native POST probe blocked before dispatch by local RuntimeUnavailable; direct existing POST cookie rejection verified instead. First integration attempts lacked artifact/fixture files; final run with tracked fixtures passed 14/14. Previous 49ede03 CI green.
- Live Saman PDF: HTTP 200, verified TLS, network/live, one authorized dispatch, exact source SHA256 16e3d540d020841d20a1ab723c3bfcbbb9daf619eca4f7dc0f73705b41509ac6; all four pages, 5600 text characters independently exactly match PDF reader. Resource reconciliation true, zero unsettled operations. Audit 3c27edd7456815bb00a3f24a6c6eac9ac1d1fb114d1c89d1f8d20f6adcf876c5; log 2d1ba9ba24597870f361fbc1b5cf313990a2db7a1ad1c0e1b03302fa57412fa8.
- Live BSI XLSX regression: HTTP 200, verified TLS, network/live, one dispatch, exact SHA256 ae9e57e10f0786d18a1b01c3a507bd789980efd031d1e3e9f8766c6549bff4d0; complete 42 x 19 = 798 distinct cells, all independently exact typed values. Reconciled, zero unsettled. Audit 6187b578c5bb322f98e231bfad5632adecd39da5bc48d881dfcbbc1f8521b486; log e63f45593cb6cd78957405bf98b7eab666bc4525c40791ab78a0179850c3194c.
- Tourism PDF remains OPEN: transport stopped before body due to `unsupported_content_encoding`, not the previous cookie control. One dispatch, zero decoded bytes, unresolved resource receipt. No arbitrary replay or acceptance promotion.
- Live L1 technical PASS for Saman PDF GET and BSI XLSX regression. No statement of production Backend/Launcher autonomy, POST binary, complete P17 or other unverified criteria. No operational change, merge, or restart.


### P17 v1.2 — Real Tourism PDF GET nonstandard identity marker

- Prior Tourism real request rejected before reading due to `unsupported_content_encoding`. Natural GET with honest unchanged UA/Accept/Accept-Encoding identity returned HTTP 200 with a singleton nonstandard `Content-Encoding: none`; independent raw stream verified PDF magic, all 5898513 bytes and exact source SHA256 3aa7ac35dad8e59f50d9ccac24e52ee688cc09a474bfa64d9e8fafec0a1d8433. Controlled paging test reproduced prior rejection.
- Owner approved general GET compatibility. Only explicitly authorized GET without wire policy and exactly one `none` header is admitted as a raw stream through normal MIME, projection, strict decoder, resource and Host settlement. No bank/URL special-case, no automatic decompression, no change to explicit wire policy or POST; mixed/repeated/unknown encoding rejection retained.
- 67 distinct controlled scenarios successful (65/66 initial; one launcher isolation test was invoked without required -I and passed on corrected invocation; separate disguised gzip denial passed). Includes full raw GET JSON paging, strict PDF, cookie secret isolation, wrong MIME rejection, unknown, combined or repeated coding rejection and POST rejection. Two equal builds; all 49 inputs exact. Wheel 1f5ff96366601bd85f6069b9834a883ffacdb0e1256aee71531f6d0ce22260aa; manifest a5054e91febe496c3c6504beff1021f4fb1b456b431f99a13731c9a909dd45ac. Prior commit 1c6c9ec CI successful.
- Approved real Tourism PDF from official forms page: one live HTTPS GET, HTTP 200, verified TLS, exact source file hash, 5898513 bytes, four nonempty pages (6155/4273/5648/4809 characters). Output 20888 characters equals four separate strict-consumer page reads and prior strict text hash. No truncation or extraction warning in strict output. Direct PDFium on original unmodified font mapping produced different lengths; semantic equivalence against an independent visual/text oracle is NOT established.
- Resource reconciliation true, zero unsettled operations. Audit acff64767d31349399e6468d360032c5699ab00a1eea7da458c033f19938273f; live log a2265d10b4bbc04aa0e670c7d30f3f4d0fee8b9343dac98ee6783e082546cb47. Technical L1 PASS for real public PDF GET, no POST binary, complete P17, independent semantic acceptance or product Backend/Launcher autonomy promotion. No operational change, merge, or restart.


### P17 v1.2 — Real Bank Maskan JPEG GET witness

- Owner-approved exact public Bank Maskan loan ceiling banner, selected after inspecting domestic bank source pages. Same installed candidate as successful Tourism PDF; no source or architecture modification. One real native MCP L1 GET, HTTP 200, TLS verified, network/live, all 152988 bytes. Strict existing image consumer fully loaded one JPEG frame (2000 x 600); metadata, bytes and SHA256 6675da743a4e8f27858ed903f25ff24b45419e5ba9510f5d2f771292313738c5 exactly agree with independent full Pillow load. Resource receipt reconciled; zero unsettled operations. Audit 61bb2e9080e7019666efa094a997196fe172a8013390dcfb402c7de1c812d80a; live log 60947c96127aaa9a6111f2c76d82bae9fd38e742729dc3c0145a99a761456c91.
- Real QMB PNG attempted once; connection was refused. Independent diagnostic established two public DNS results plus one private 10.x result; standard transport could GET the public resource but the current guarded transport correctly refused mixed DNS results as `destination_resolves_to_non_public_address`. No security control changed or bypassed, no PNG parser defect inferred.
- Technical GET JPEG success only: not OCR, not independent semantic image reading, not POST image acceptance, not whole P17. Existing product, other PRs and operational setup untouched.


### P17 v1.2 — Real Parsian PNG GET witness and domestic file discovery

- Following the correct guarded QMB mixed-DNS refusal, owner approved an alternate real public image from Parsian's official homepage: small Parsvam product icon. Same installed candidate, no source modification. One real native MCP L1 GET, HTTP 200, verified TLS, network/live, all 4774 bytes. Existing strict consumer fully loaded one 144 x 144 PNG frame; all metadata/bytes and SHA256 91b47237443f19b1c720f0fa0fd4fec3cb119217773cedf0da6ddf36a80e53f7 agree exactly with independent full Pillow load. Resource receipt reconciled; zero unsettled operations. Audit 123358612276fc293f31ce2ba238954369a5f22a801cda1756cfde2ead4eaa8c; live log e331cffaab52d08f4ca60027824a9df13d57d8115b227888666c68cb9d689794.
- Bounded authoritative-source discovery: 29 homepage seed probes (21 HTTP 200, 7 connection errors, 1 timeout), 42 related first-level page probes, 25 targeted deeper parent page probes (24 HTTP 200), 14 notice-detail probes. No actual DOC/DOCX/RAR file found on these inspected public paths. This does not establish that no such bank file exists. Direct files from user-facing pages only, no login or transactional endpoint.
- Distinct actual ZIP source found: Refah bank (old official site redirects to refah-bank.rkb24.ir) public infographic.zip, HTTP 200 application/x-zip-compressed, 365206 bytes SHA256 1aa38d753e5ce4f58b5b06b91d249be59e3a2649ab01240f320b5368f18512c0; 4 JPEG members, 405138 expanded bytes. Independently inspected central directory, no extraction or execution. Existing document decoders support PDF/XLSX/DOCX/JPEG/PNG, no generic ZIP/RAR consumer. Source witness only; no new archive software/acceptance claimed.
- PNG technical GET success only; no OCR, graphical semantic comprehension, POST image, DOCX live, ZIP/RAR, specialized service protocol or whole P17 acceptance.


### Owner-approved general ZIP and RAR archive consumers — actual Refah ZIP

- Owner explicitly extended general document reading to ZIP and RAR. New installed archive decoders reuse the existing strict document extension/authority, native R2 admission and byte accounting for approved GET/POST; existing public tool `read_document` and old contracts unchanged. No bank/URL special-case, no extraction of member files to disk, no execution. All safe member paths and directory records enumerated; regular members checked for size and integrity. Existing parsers return decoded PDF/Office/images/text/structured data; unknown binary members explicitly return raw base64, not a semantic acceptance. Nested archives use shared approved expansion, records and depth; absolute/traversal, duplicate, symlink, encrypted and multi-volume or versioned RAR are rejected rather than silently dropping members.
- ZIP standard library; optional RAR reader `rarfile==4.5` pinned in existing formats lock. Official PyPI wheel SHA256 c74341f4b9a3a3ebb35ef396d59daf059eb028f34995a7162950a41d97b84de9; existing Windows signed UnRAR from win.rar GmbH, SHA256 0056a0660d6befb56f0179ff843efcce923f6f8e4c9836db1142aad55a8f8ce4. Compressed RAR requires trusted `unrar` on runtime PATH; only absolute trusted directories, no fallback and no archive/model-supplied executable. Existing native OS containment governs short-lived decompression; rarfile may temporarily stage input archive for stdout decompression and cleans it, never writes extracted members. Deployment must provision/verify the engine; current candidate Windows environment only, no productive installation.
- 93 distinct controlled tests and relevant regressions final pass (92/93 initial, exact prior identity-marker Host IPC liveness issue during concurrent build passed on rerun; initial Windows fixture backslash normalization corrected to actual bytes and passed). Native controlled ZIP, stored RAR5 and compressed RAR5 via existing signed UnRAR all passed and settled. No controlled RAR fixture treated as real bank evidence. CI includes ZIP and stored RAR native regression; compressed RAR dependency must be separately available on each platform. Two identical final builds; all 50 source manifest inputs and format lock match exact source. Wheel 5120bdd22d13cf0bc77104c2630fd41d5336bde9a6491d5f16b91182a5564770, manifest 4c180131235830d572cc6fee5cec0fb1adf73b473329353459542db7ae364122.
- Actual owner-approved bank Refah public `infographic.zip`: HTTP 200/TLS verified/network live, one authorized dispatch, exact entire ZIP 365206 bytes SHA256 1aa38d753e5ce4f58b5b06b91d249be59e3a2649ab01240f320b5368f18512c0; all four JPEG members, 405138 bytes expanded, fully decoded into the existing image consumer. Member names, sizes, SHA256, frame counts, formats and dimensions exactly match independent original `zipfile` + Pillow full load. Resource receipt reconciled; zero unsettled operations. Audit dbef8c557b965a9f54f7aa7235fb6fbf479bcbbe45de88ed38b27c92f99e78fe; live log 419ccedf8b2d23175fae7aafa8c83e81afff3bb29ab9778847b1e451dced9a3f.
- ZIP technical real L1 PASS; RAR controlled implementation only, real domestic source not found; no live RAR or other unverified POST/semantic/P17 criterion promoted. No product Backend, Launcher, operational profile, tunnel, restart or merge.
