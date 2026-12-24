# P17 — Remaining functional gaps closure (v1.1)

**State: IN_PROGRESS — initial source triage, no requirement-level acceptance.**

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
