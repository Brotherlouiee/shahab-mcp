# P13 — Trusted codec/protocol extension manifest

## Result

**PASS_WITHIN_SCOPE** for the P13 contract and codec vertical slice. This status does not close the larger codec, protocol, transport, or composite R17 requirements listed below.

## Baseline and change

- Base: `mission/post-r17-valid-domain-implementation` at P12 merge `7623e2bae24c4f0a508e7ee2f4d3a99bc9f9d534`.
- P13 branch: `mission/p13-codec-protocol-extensibility`.
- PR: [#34](https://github.com/Brotherlouiee/shahab-mcp/pull/34), targeting the same base. PR22 and the base branch were not edited.
- Changed files: `read_extensions.py`, the existing `read_payload.py` dispatcher, `test_p13_trusted_extensions.py`, the P13-only Windows/Linux workflow, `P13_EXECUTION_RECORD.md`, and `SECOND_PASS_R17_REGISTER.json`. The register crosswalk leaves the existing denominator and criterion hashes unchanged.
- No dependency, lock, package version, stable wheel, transport, Host authority, or policy change.

## Implementation

`read_extensions.py` defines contract version 1 with stable extension ID, kind, contract version, explicit media aliases, capabilities, and implementation ID. Canonical UTF-8 JSON uses sorted keys and compact separators. Parsing rejects duplicate JSON keys, unknown fields, duplicate IDs, incompatible versions, duplicate/conflicting aliases, and malformed values.

Resolution uses a closed table of two existing installed implementations (`json` and `opaque`). The manifest cannot provide a module, class, path, URL, command, expression, or callback. `manifest_sha256` is an integrity receipt only and does not establish trust. A valid protocol declaration with no installed extension consumer returns `unsupported_extension`; it cannot execute code. Selection is connected to the existing MIME, `pack`, and `unpack` paths; the real read flow is covered by the installed-consumer test.

## Acceptance crosswalk

| P13 acceptance | Result | Evidence |
|---|---|---|
| 1. Deterministic contract parsing/serialization | PASS | `test_canonical_parse_serialization_and_receipt` |
| 2. Installed-code allowlist only | PASS | `test_fail_closed_ids_aliases_and_contract_conflicts`; `test_protocol_declaration_is_not_executable` |
| 3. Invalid, unknown, duplicate, conflicting, or incompatible data fails closed | PASS | `test_duplicate_ids_alias_conflicts_and_malformed_json_rejected`; `test_fail_closed_ids_aliases_and_contract_conflicts` |
| 4. Hostile module/path/URL/command/callback values cause no execution or I/O | PASS | `test_malicious_code_fields_are_data_rejected_without_import_or_io` |
| 5. Existing consumer vertical slice with independent oracle and unchanged default semantics | PASS | `test_json_vertical_slice_matches_independent_wire_oracle`; `test_existing_read_consumer_uses_manifest_selected_decoder` |
| 6. Opaque-byte preservation and negative input | PASS | `test_opaque_bytes_are_preserved_exactly_by_installed_handler` |
| 7. Exact MIME alias selection and ambiguity rejection | PASS | `test_json_vertical_slice_matches_independent_wire_oracle`; `test_fail_closed_ids_aliases_and_contract_conflicts`; duplicate-alias test |
| 8. Relevant codec/protocol/legacy regressions | PASS | Installed wheel workflow ran seven existing/new modules on each OS (57 tests per OS) |
| 9. P13 crosswalk preserves P09/P17/P18 boundaries | PASS | Register `p13` section and scoped crosswalk below |

## Installed candidate evidence

Workflow run **50891748942**, source head `f93c5ec332d7f917363badd6d080fe381979dcfa`, Python 3.12. Candidate wheel was built, installed, and imported from `site-packages` before running the suite. Both lanes completed 57/57 tests.

| OS | Tests | Wheel SHA-256 | Artifact ID | Artifact ZIP SHA-256 |
|---|---:|---|---:|---|
| Linux | 57/57 PASS | `a4daffce324981ba0d0c75cb23f9e3c0c6bc1ee2a06e7911a45242ef15853eaf` | `17476532832` | `3ef47dbfd44cf81d208adfe0dd3ce908c912b8b28b6009202b07e1d637045f16` |
| Windows | 57/57 PASS | `699809cef9817db47dec1e94fd7ff22fadc49fc2ed31d21abc48f2bb439b14b9` | `17476163527` | `beb7b7d2b1e66ee9117126c0da6989652852f4a254ced8c98b99e7d7b6b5631d` |

The P13 workflow also writes a per-OS receipt after the test step and uploads it with the wheel. The final workflow run is required after documentation/register commits so its receipts identify the resulting exact branch head; it does not change wheel source or test selection.

## Q26 / R17 crosswalk and remaining gaps

| Q26 row | P13 disposition | Boundary retained |
|---|---|---|
| `C10.1` extension manifest | PASS_WITHIN_SCOPE | Contract v1 and deterministic data-only registry; only existing JSON/opaque handlers resolve. |
| `U11` trusted extensions | PASS_WITHIN_SCOPE | Trust is the compiled-in implementation allowlist; digest is not treated as authority. Protocol declarations remain unsupported. |
| `B01.2` octets | P13 slice verified; row remains open | Opaque bytes are preserved exactly through the selected handler. Broader attachment/size-provenance review is not claimed. |
| `B07.4` Protobuf | GAP — P17 | No complete descriptor evolution/oneof/map/extension oracle added. |
| `B07.10` Arrow IPC | GAP — P17 | No schema, dictionary, or batch oracle added. |
| `B07.13` base encodings | GAP — P17 | Existing paths are not claimed as a complete profile/oracle. |
| `C04.1` gRPC native | GAP — P09 | No P13 protocol dispatch or native peer/session lifecycle claim. |
| `C04.4` Flight | GAP — P09 | No ticket, schema, stream, or peer oracle claim. |
| `F01.1` MIME | Partial P13 alias check; row remains open | Only exact registered aliases and collision rejection are covered; broad MIME/path differential remains open. |
| `G05.3` binary stream | GAP — P09/P18 | No stream framing, incremental attachment, or cumulative-buffering claim. |

Composite `U03`/`U04` and transport/stream requirements retain their existing status. No requirement or family status was promoted by this P13 report.

