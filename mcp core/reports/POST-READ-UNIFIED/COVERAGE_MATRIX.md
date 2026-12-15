# PR20 · 0.2.7.dev10 · PENDING_INDEPENDENT_REVIEW

Detailed IDs retain their approved order. The JSON lists the exact methods, raw log lines, source paths, relevant fault run indices (zero-based), design digest and open checks. Historical links are navigation aids only. No independent verdict has been issued.

## Detailed · 153

PASS 0 · FAIL 0 · PARTIAL 34 · BLOCKED 3 · NA 3 · NOT_RUN 0 · UNVERIFIED 113

|ID|Scope|Status|Implementation|Related methods|Open evidence|
|---|---|---|---|---|---|
|A01.1|HTTP/1.0|UNVERIFIED|source.py + read_wire.py|test_loopback|Individual v3 behavior, boundary and fault evidence outstanding.|
|A01.2|HTTP/1.1|UNVERIFIED|source.py + read_wire.py|test_loopback|Individual v3 behavior, boundary and fault evidence outstanding.|
|A01.3|HTTP/2|UNVERIFIED|source.py + read_wire.py|test_loopback|Individual v3 behavior, boundary and fault evidence outstanding.|
|A01.4|HTTP/3 QUIC|UNVERIFIED|source.py + read_wire.py|test_loopback|Individual v3 behavior, boundary and fault evidence outstanding.|
|A01.5|TLS ALPN CA|UNVERIFIED|read_wire.perform|test_untrusted_ca, test_loopback, test_version_denial|Individual v3 behavior, boundary and fault evidence outstanding.|
|A01.6|proxy CONNECT SOCKS|PARTIAL|read_wire.py, source.py|test_forward, test_settings|13 direct and proxy cases with certificate fingerprint, exact body and a bypass trap. Other TLS libraries and platform parity need review.|
|A01.7|mTLS|PARTIAL|read_wire.py, source.py|test_forward, test_settings|13 direct and proxy cases with certificate fingerprint, exact body and a bypass trap. Other TLS libraries and platform parity need review.|
|A01.8|pool cancellation|PARTIAL|read_wire.py, source.py|test_idle_cancel, test_malformed, test_pool, test_native, test_resume|Direct same-flow reuse and cancellation. Multiplexing and proxy reuse unverified.|
|A02.1|URI IDNA path|PARTIAL|read_plan.py, source.py|test_peer, test_unicode, test_unsafe_target, test_xml_source_and_exact_public_query, test_pinned_page_urls, test_url|IDNA, encoded path, ordered repeated and empty query entries. Full normalization matrix open.|
|A02.2|query multimap|PARTIAL|read_plan.py, source.py|test_peer, test_unicode, test_unsafe_target, test_pinned_page_urls|IDNA, encoded path, ordered repeated and empty query entries. Full normalization matrix open.|
|A02.3|dynamic query approval|UNVERIFIED|read_flow.endpoint and read_plan.validate_plan|test_xml_source_and_exact_public_query, test_pinned_page_urls, test_url|Individual v3 behavior, boundary and fault evidence outstanding.|
|A03.1|application headers|PARTIAL|read_plan.py, read_wire.py|test_denied, test_host_tamper, test_peer, test_negotiation|Public per-step header schema. Negotiation permutations and alternate transports unverified.|
|A03.2|negotiation q|PARTIAL|read_plan.py, read_wire.py|test_denied, test_host_tamper, test_peer, test_negotiation, test_wire|Public per-step header schema. Negotiation permutations and alternate transports unverified.|
|A03.3|injection|PARTIAL|read_plan.py, read_wire.py|test_denied, test_host_tamper, test_peer, test_negotiation|Public per-step header schema. Negotiation permutations and alternate transports unverified.|
|A04.1|chunked|PARTIAL|read_wire.py, source.py|test_idle_cancel, test_malformed, test_pool, test_wire|Direct same-flow reuse and cancellation. Multiplexing and proxy reuse unverified.|
|A04.2|trailers|UNVERIFIED|read_wire.perform / read_plan.validate_plan / read_flow.step_spec|test_wire|Individual v3 behavior, boundary and fault evidence outstanding.|
|A04.3|100 continue|UNVERIFIED|read_wire.perform / read_plan.validate_plan / read_flow.step_spec|test_wire|Individual v3 behavior, boundary and fault evidence outstanding.|
|A04.4|status|PARTIAL|read_plan.py, source.py|test_no_content, test_range, test_revalidate, test_no_post, test_preconditions|Final 204/205, partial range and conditional GET. All status and cache combinations unverified.|
|A04.5|redirect|UNVERIFIED|read_plan.validate_transition + follow|test_explicit_transition|Individual v3 behavior, boundary and fault evidence outstanding.|
|A05.1|gzip|PARTIAL|read_wire.py|test_malformed, test_cumulative_ratio, test_exact_limit, test_host_stack, test_invalid_suffix, test_compression|Multi-member gzip, stacked coding and shared ceilings. Full intermediate expansion combinations unverified.|
|A05.2|deflate|UNVERIFIED|read_wire.py|test_deflate, test_compression|Individual v3 behavior, boundary and fault evidence outstanding.|
|A05.3|br|UNVERIFIED|read_wire.py|test_compression|Individual v3 behavior, boundary and fault evidence outstanding.|
|A05.4|zstd|UNVERIFIED|read_wire.py|test_compression|Individual v3 behavior, boundary and fault evidence outstanding.|
|A05.5|stacked encoding|PARTIAL|read_wire.py|test_malformed, test_cumulative_ratio, test_exact_limit, test_host_stack, test_invalid_suffix, test_compression|Multi-member gzip, stacked coding and shared ceilings. Full intermediate expansion combinations unverified.|
|A05.6|expansion bounds|PARTIAL|read_wire.py|test_graphql_and_batch, test_malformed, test_cumulative_ratio, test_exact_limit, test_host_stack, test_invalid_suffix|Multi-member gzip, stacked coding and shared ceilings. Full intermediate expansion combinations unverified.|
|A06.1|typed errors|UNVERIFIED|read_plan.application_headers / source._send_read|test_negotiation|Individual v3 behavior, boundary and fault evidence outstanding.|
|A06.2|repeat safe retry|UNVERIFIED|read_plan.validate_transition + follow|test_explicit_transition|Individual v3 behavior, boundary and fault evidence outstanding.|
|B01.1|absent vs empty|UNVERIFIED|read_payload.attachment, mime / read_fields.encode / read_plan.run_plan|test_wire, test_media|Individual v3 behavior, boundary and fault evidence outstanding.|
|B01.2|octets|UNVERIFIED|read_payload.attachment, mime / read_fields.encode / read_plan.run_plan|test_wire, test_media|Individual v3 behavior, boundary and fault evidence outstanding.|
|B01.3|vendor MIME|UNVERIFIED|read_payload.attachment, mime / read_fields.encode / read_plan.run_plan|test_wire, test_media|Individual v3 behavior, boundary and fault evidence outstanding.|
|B02.1|JSON schema|PARTIAL|read_codec.py, read_payload.py|test_schema, test_wire, test_media|Nested schema with type and presence checks. Keyword inventory incomplete.|
|B02.2|decimal|PARTIAL|read_codec.py, read_payload.py|test_pairs, test_exact, test_codec_sdk, test_formats|Exact Decimal opt-in and duplicate rejection. Full SDK typed projection unverified.|
|B02.3|duplicate keys|PARTIAL|read_codec.py, read_payload.py|test_pairs, test_exact, test_codec_sdk, test_formats|Exact Decimal opt-in and duplicate rejection. Full SDK typed projection unverified.|
|B03.1|ordered form|PARTIAL|read_plan.py, read_result.py, read_fields.py|test_all_fields, test_denial, test_observed|Synthetic exact wire and all six projected fields. Eight redactions per request, no real totals.|
|B04.1|multipart form files|UNVERIFIED|read_payload.py|test_soap_related, test_parts|Individual v3 behavior, boundary and fault evidence outstanding.|
|B04.2|mixed related alternative nested|UNVERIFIED|read_payload.py|test_soap_related, test_parts|Individual v3 behavior, boundary and fault evidence outstanding.|
|B04.3|attachments|UNVERIFIED|read_payload.py|test_soap_related, test_parts|Individual v3 behavior, boundary and fault evidence outstanding.|
|B05.1|XML namespaces|PARTIAL|read_codec.py, read_payload.py|test_schema_xml, test_xml, test_xml_source_and_exact_public_query, test_xml_wire_and_soap|Namespace and encoding fixtures. XSD and canonicalization profile inventory incomplete.|
|B05.2|XSD C14N|PARTIAL|read_codec.py, read_payload.py|test_schema_xml, test_xml, test_xml_source_and_exact_public_query, test_xml_wire_and_soap|Namespace and encoding fixtures. XSD and canonicalization profile inventory incomplete.|
|B05.3|SOAP|UNVERIFIED|read_codec.py + read_result.py|test_schema_xml, test_xml_source_and_exact_public_query, test_xml_wire_and_soap|Individual v3 behavior, boundary and fault evidence outstanding.|
|B05.4|MTOM XOP|UNVERIFIED|read_payload.multipart|test_soap_related, test_parts|Individual v3 behavior, boundary and fault evidence outstanding.|
|B05.5|DTD guard|UNVERIFIED|read_codec.py + read_result.py|test_link_and_fault, test_xml_wire_and_soap|Individual v3 behavior, boundary and fault evidence outstanding.|
|B06.1|text HTML XHTML|PARTIAL|read_result.py, read_payload.py|test_html_inert, test_outcomes_and_progress, test_encoding, test_login|Inert HTML cases only. Browser-equivalent coverage open.|
|B06.2|CSV TSV|UNVERIFIED|read_payload.py|test_pairs, test_codec_sdk, test_formats|Individual v3 behavior, boundary and fault evidence outstanding.|
|B06.3|YAML|UNVERIFIED|read_payload.py|test_pairs, test_codec_sdk, test_formats|Individual v3 behavior, boundary and fault evidence outstanding.|
|B06.4|TOML|UNVERIFIED|read_payload.py|test_pairs, test_codec_sdk, test_formats|Individual v3 behavior, boundary and fault evidence outstanding.|
|B06.5|INI|PARTIAL|read_payload.py|test_pairs, test_vendor, test_codec_sdk, test_formats|Ordered key/value profile. Other INI dialects unverified.|
|B06.6|SQL|UNVERIFIED|read_protocol.py + read_plan.py|test_rdf, test_reads, test_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B06.7|SPARQL|UNVERIFIED|read_protocol.py + read_plan.py|test_rdf, test_reads, test_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B06.8|SSE|UNVERIFIED|read_payload.py|test_pairs, test_codec_sdk, test_pull|Individual v3 behavior, boundary and fault evidence outstanding.|
|B06.9|NDJSON|UNVERIFIED|read_payload.py|test_pairs, test_codec_sdk, test_pull|Individual v3 behavior, boundary and fault evidence outstanding.|
|B06.10|JSON-seq|UNVERIFIED|read_payload.py|test_pairs, test_codec_sdk, test_pull|Individual v3 behavior, boundary and fault evidence outstanding.|
|B06.11|multipart stream|UNVERIFIED|source._send_read / read_payload.stream_parts and records / read_protocol.incremental_graphql|test_graphql|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.1|CBOR|PARTIAL|read_payload.py|test_pairs, test_roundtrip, test_backpressure, test_golden, test_host, test_incomplete_fourth, test_split_and_budget, test_codec_sdk|R08 golden sequence and pull boundaries. Network streaming and cancellation over real SDK unverified.|
|B07.2|MessagePack|UNVERIFIED|read_payload.py|test_pairs, test_roundtrip, test_codec_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.3|BSON|UNVERIFIED|read_payload.py|test_pairs, test_roundtrip, test_codec_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.4|Protobuf|UNVERIFIED|read_payload.py|test_pairs, test_roundtrip, test_codec_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.5|ASN.1 BER DER TLV|UNVERIFIED|read_payload.tlv + pack + unpack|test_tlv, test_formats|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.6|Avro|UNVERIFIED|read_payload.py|test_pairs, test_roundtrip, test_codec_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.7|Thrift|PARTIAL|read_thrift.py, read_payload.py|test_pairs, test_typed_records, test_before_dispatch, test_host, test_independent, test_negative, test_proper_prefixes, test_codec_sdk|Binary, Compact and JSON typed lookup. Single IDL fixture. Generated SDK parity for arbitrary schemas open.|
|B07.8|FlatBuffers|UNVERIFIED|read_binary.record|test_pairs, test_typed_records, test_codec_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.9|CapnProto|UNVERIFIED|read_binary.record|test_pairs, test_typed_records, test_codec_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.10|Arrow IPC|UNVERIFIED|read_payload.py|test_pairs, test_roundtrip, test_codec_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.11|fixed record|UNVERIFIED|read_payload.py|test_pairs, test_roundtrip, test_codec_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.12|length delimiter|UNVERIFIED|read_payload.py|test_pairs, test_codec_sdk, test_framing|Individual v3 behavior, boundary and fault evidence outstanding.|
|B07.13|base encodings|UNVERIFIED|read_payload.py|test_pairs, test_codec_sdk, test_formats|Individual v3 behavior, boundary and fault evidence outstanding.|
|B08.1|PDF|UNVERIFIED|read_payload.attachment, mime / read_fields.encode / read_plan.run_plan|test_wire, test_media|Individual v3 behavior, boundary and fault evidence outstanding.|
|B08.2|OpenXML|UNVERIFIED|read_payload.attachment, mime / read_fields.encode / read_plan.run_plan|test_wire, test_media|Individual v3 behavior, boundary and fault evidence outstanding.|
|B08.3|image|UNVERIFIED|read_payload.attachment, mime / read_fields.encode / read_plan.run_plan|test_wire, test_media|Individual v3 behavior, boundary and fault evidence outstanding.|
|B08.4|opaque|UNVERIFIED|read_payload.attachment, mime / read_fields.encode / read_plan.run_plan|test_wire, test_media|Individual v3 behavior, boundary and fault evidence outstanding.|
|B09.1|charset BOM meta|PARTIAL|read_payload.py, read_fields.py|test_bad_encoding, test_encodings, test_xml, test_outcomes_and_progress, test_encoding, test_login|Pinned vectors and alias checks. BOM, media, metadata conflicts incomplete.|
|C01.1|REST|UNVERIFIED|read_plan.application_headers / source._send_read|test_negotiation|Individual v3 behavior, boundary and fault evidence outstanding.|
|C01.2|custom RPC|UNVERIFIED|read_payload.manifest + frame_rows / read_plan.validate_plan|test_extension|Individual v3 behavior, boundary and fault evidence outstanding.|
|C02.1|GraphQL AST|UNVERIFIED|read_protocol.graphql / read_plan.validate_plan, run_plan|test_persisted|Individual v3 behavior, boundary and fault evidence outstanding.|
|C02.2|persisted APQ|UNVERIFIED|read_protocol.graphql / read_plan.validate_plan, run_plan|test_persisted|Individual v3 behavior, boundary and fault evidence outstanding.|
|C02.3|batch|UNVERIFIED|read_protocol.graphql / read_plan.validate_plan, run_plan|test_persisted|Individual v3 behavior, boundary and fault evidence outstanding.|
|C02.4|incremental|PARTIAL|read_protocol.py|test_patches, test_graphql|Incremental append/error fixture. Full paths, batches and nested incremental semantics open.|
|C02.5|subscription|UNVERIFIED|source._send_read / read_payload.stream_parts and records / read_protocol.incremental_graphql|test_graphql|Individual v3 behavior, boundary and fault evidence outstanding.|
|C03.1|JSON-RPC 1|UNVERIFIED|read_protocol.py + read_plan.py|test_reads, test_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|C03.2|JSON-RPC 2|UNVERIFIED|read_protocol.py + read_plan.py|test_reads, test_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|C03.3|XML-RPC|UNVERIFIED|read_protocol.py + read_plan.py|test_reads, test_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|C03.4|SOAP WSDL WS-Addressing|UNVERIFIED|read_protocol.soap_contract / address_soap|test_wsdl|Individual v3 behavior, boundary and fault evidence outstanding.|
|C04.1|gRPC native|UNVERIFIED|source._send_read, read_wire.perform, read_payload.records|test_native, test_resume|Individual v3 behavior, boundary and fault evidence outstanding.|
|C04.2|gRPC-Web|UNVERIFIED|read_frames.py + read_wire.py|test_native, test_rpc_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|C04.3|Connect|UNVERIFIED|read_frames.py + read_wire.py|test_native, test_rpc_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|C04.4|Flight|UNVERIFIED|read_protocol.flight_rows + read_plan|test_reference|Individual v3 behavior, boundary and fault evidence outstanding.|
|C05.1|OData query|UNVERIFIED|read_payload.http_batch and http_results / read_protocol.reply|test_sdk, test_odata|Individual v3 behavior, boundary and fault evidence outstanding.|
|C05.2|OData batch|UNVERIFIED|read_payload.http_batch and http_results / read_protocol.reply|test_sdk, test_odata|Individual v3 behavior, boundary and fault evidence outstanding.|
|C05.3|Elasticsearch OpenSearch|UNVERIFIED|read_protocol.py + read_plan.py|test_reads, test_reject_effect, test_sdk, test_partial_search|Individual v3 behavior, boundary and fault evidence outstanding.|
|C05.4|Solr|UNVERIFIED|read_protocol.py + read_plan.py|test_reads, test_reject_effect, test_sdk, test_partial_search|Individual v3 behavior, boundary and fault evidence outstanding.|
|C06.1|SPARQL|UNVERIFIED|read_protocol.sparql_rows / read_payload.rdf|test_reject_effect, test_sparql|Individual v3 behavior, boundary and fault evidence outstanding.|
|C06.2|RDF|UNVERIFIED|read_payload.py|test_rdf, test_reads, test_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|C07.1|AMF|BLOCKED|read_legacy.py, read_payload.py|test_denials, test_independent, test_no_class_lookup, test_reject_invalid, test_wire, test_stdio|Java vectors, synthetic peer, SDK and prefix probes. Approved version and full object, reference, fault and safety inventory outstanding. Hessian 2 absent.|
|C07.2|Hessian|BLOCKED|read_legacy.py, read_payload.py|test_denials, test_independent, test_no_class_lookup, test_reject_invalid, test_wire, test_stdio|Java vectors, synthetic peer, SDK and prefix probes. Approved version and full object, reference, fault and safety inventory outstanding. Hessian 2 absent.|
|C07.3|Burlap|BLOCKED|read_legacy.py, read_payload.py|test_denials, test_independent, test_no_class_lookup, test_reject_invalid, test_wire, test_stdio|Java vectors, synthetic peer, SDK and prefix probes. Approved version and full object, reference, fault and safety inventory outstanding. Hessian 2 absent.|
|C08.1|batch correlation|UNVERIFIED|read_payload.http_batch and http_results / read_protocol.reply|test_sdk, test_odata|Individual v3 behavior, boundary and fault evidence outstanding.|
|C08.2|application/http|UNVERIFIED|read_payload.http_batch and http_results / read_protocol.reply|test_sdk, test_odata|Individual v3 behavior, boundary and fault evidence outstanding.|
|C09.1|backpressure|UNVERIFIED|source._send_read / read_payload.stream_parts and records / read_protocol.incremental_graphql|test_graphql|Individual v3 behavior, boundary and fault evidence outstanding.|
|C09.2|resume|UNVERIFIED|source._send_read, read_wire.perform, read_payload.records|test_native, test_resume|Individual v3 behavior, boundary and fault evidence outstanding.|
|C09.3|WebSocket|NA|read_plan.py|—|Historical exclusion preserved.|
|C09.4|WebTransport|NA|read_plan.py|—|Historical exclusion preserved.|
|C09.5|GET EventSource|NA|read_plan.py|—|Historical exclusion preserved.|
|C10.1|extension manifest|UNVERIFIED|read_payload.manifest + frame_rows / read_plan.validate_plan|test_extension|Individual v3 behavior, boundary and fault evidence outstanding.|
|D01.1|ordered fields|PARTIAL|read_plan.py, read_result.py, read_fields.py|test_all_fields, test_denial, test_observed|Synthetic exact wire and all six projected fields. Eight redactions per request, no real totals.|
|D02.1|typed transforms|UNVERIFIED|read_fields.pairs + read_plan.verify_form|test_controls|Individual v3 behavior, boundary and fault evidence outstanding.|
|D02.2|lookup|UNVERIFIED|read_fields.pairs + read_plan.verify_form|test_controls|Individual v3 behavior, boundary and fault evidence outstanding.|
|D02.3|internal filters|UNVERIFIED|read_plan.capture and validate_plan / read_flow.scope_for|test_classification|Individual v3 behavior, boundary and fault evidence outstanding.|
|D03.1|successful controls|UNVERIFIED|read_plan.controls + verify_form|test_submitter|Individual v3 behavior, boundary and fault evidence outstanding.|
|D03.2|submit overrides|UNVERIFIED|read_plan.controls + verify_form|test_submitter|Individual v3 behavior, boundary and fault evidence outstanding.|
|D03.3|image coordinates|UNVERIFIED|read_fields.pairs + read_plan.verify_form|test_controls|Individual v3 behavior, boundary and fault evidence outstanding.|
|D04.1|hydration|UNVERIFIED|read_plan.validate_source + extract + read_payload.unpack|test_extraction|Individual v3 behavior, boundary and fault evidence outstanding.|
|D04.2|browser dependent|UNVERIFIED|read_plan.extract + read_fields.ordered|test_browser_dependent|Individual v3 behavior, boundary and fault evidence outstanding.|
|D05.1|resource ceilings|UNVERIFIED|read_fields.limits / read_plan|test_expanded_limits|Individual v3 behavior, boundary and fault evidence outstanding.|
|E01.1|sequence|UNVERIFIED|read_plan.validate_source + extract + read_payload.unpack|test_extraction|Individual v3 behavior, boundary and fault evidence outstanding.|
|E01.2|branch|UNVERIFIED|read_protocol.graphql / read_plan.validate_plan, run_plan|test_persisted|Individual v3 behavior, boundary and fault evidence outstanding.|
|E01.3|parallel|UNVERIFIED|scripts/test_host_authority.py + read_flow.execute|test_scope_and_race, test_parallel_grants|Individual v3 behavior, boundary and fault evidence outstanding.|
|E01.4|HEAD OPTIONS|UNVERIFIED|read_cookies.py + source.py|test_scoped_origins|Individual v3 behavior, boundary and fault evidence outstanding.|
|E01.5|origins|UNVERIFIED|read_cookies.py + source.py|test_scoped_origins|Individual v3 behavior, boundary and fault evidence outstanding.|
|E02.1|JSON Pointer|PARTIAL|read_plan.py|test_extraction, test_extraction|JSONPath and Pointer typed values. Full cardinality and error policy open.|
|E02.2|XPath|UNVERIFIED|read_plan.validate_source + extract + read_payload.unpack|test_extraction|Individual v3 behavior, boundary and fault evidence outstanding.|
|E02.3|CSS meta|UNVERIFIED|read_plan.validate_source + extract + read_payload.unpack|test_extraction|Individual v3 behavior, boundary and fault evidence outstanding.|
|E02.4|raw HTML token|UNVERIFIED|read_plan.extract|test_combinations, test_observed|Individual v3 behavior, boundary and fault evidence outstanding.|
|E02.5|trailers|UNVERIFIED|read_wire.perform / read_plan.validate_plan / read_flow.step_spec|test_wire|Individual v3 behavior, boundary and fault evidence outstanding.|
|E02.6|multipart|UNVERIFIED|read_plan.validate_source + extract + read_payload.unpack|test_extraction|Individual v3 behavior, boundary and fault evidence outstanding.|
|E02.7|binary|UNVERIFIED|read_plan.validate_source + extract + read_payload.unpack|test_extraction|Individual v3 behavior, boundary and fault evidence outstanding.|
|E02.8|embedded state|UNVERIFIED|read_plan.validate_source + extract + read_payload.unpack|test_extraction|Individual v3 behavior, boundary and fault evidence outstanding.|
|E03.1|scoped cookies|PARTIAL|read_cookies.py, read_plan.py|test_default_path, test_equal_values, test_cookie_downgrade, test_legacy, test_isolated_banks_and_sessions, test_scoped_origins, test_partition|Approved session-only TLS, default path, duplicate names, no downgrade. v3/tls10.txt has 12 local TLS cases. Browser context and complete rotation lifecycle unverified.|
|E03.2|rotation|UNVERIFIED|read_cookies.py + source.py|test_isolated_banks_and_sessions, test_scoped_origins, test_partition|Individual v3 behavior, boundary and fault evidence outstanding.|
|E03.3|partitioned|UNVERIFIED|read_flow.py|test_isolated_banks_and_sessions, test_scoped_origins, test_partition|Individual v3 behavior, boundary and fault evidence outstanding.|
|E04.1|public tokens|UNVERIFIED|read_plan.request_parts + capture / scripts/test_host_authority.py|test_combinations, test_observed|Individual v3 behavior, boundary and fault evidence outstanding.|
|E04.2|credential provider|UNVERIFIED|authorization.provider_headers + read_plan|test_provider|Individual v3 behavior, boundary and fault evidence outstanding.|
|E04.3|signatures|UNVERIFIED|authorization.provider_headers + read_plan|test_provider|Individual v3 behavior, boundary and fault evidence outstanding.|
|E05.1|classification|UNVERIFIED|read_plan.capture and validate_plan / read_flow.scope_for|test_classification|Individual v3 behavior, boundary and fault evidence outstanding.|
|E05.2|redaction|UNVERIFIED|read_plan.capture and validate_plan / read_flow.scope_for|test_classification|Individual v3 behavior, boundary and fault evidence outstanding.|
|F01.1|MIME|UNVERIFIED|read_payload.text_value / read_plan / source._send_read|test_outcomes_and_progress, test_encoding, test_login|Individual v3 behavior, boundary and fault evidence outstanding.|
|F01.2|technical failure|UNVERIFIED|read_payload.text_value / read_plan / source._send_read|test_outcomes_and_progress, test_encoding, test_login|Individual v3 behavior, boundary and fault evidence outstanding.|
|F02.1|public schema|UNVERIFIED|read_result.py / parsers._table_rows|test_scoped_projection|Individual v3 behavior, boundary and fault evidence outstanding.|
|F02.2|table spans|UNVERIFIED|read_result.py / parsers._table_rows|test_scoped_projection|Individual v3 behavior, boundary and fault evidence outstanding.|
|F02.3|cards|UNVERIFIED|read_result.py|test_combinations, test_observed|Individual v3 behavior, boundary and fault evidence outstanding.|
|F03.1|cursor|PARTIAL|read_plan.py|test_opaque, test_combinations, test_observed|Opaque cursor and empty middle page. Nested parent cursors and resume incomplete.|
|F03.2|link|PARTIAL|read_plan.py|test_links, test_pinned_page_urls|Quoted Link and exact approved next URL. All relation and resume combinations unverified.|
|F03.3|keyset|UNVERIFIED|read_plan.run_plan + request_parts|test_keyset|Individual v3 behavior, boundary and fault evidence outstanding.|
|F03.4|resume|UNVERIFIED|read_plan.run_plan + request_parts|test_keyset|Individual v3 behavior, boundary and fault evidence outstanding.|
|F03.5|dedup|UNVERIFIED|read_plan.at, run_plan|test_pinned_page_urls|Individual v3 behavior, boundary and fault evidence outstanding.|
|F04.1|SDK registry|UNVERIFIED|scripts/run_post_candidate.py|test_approval_and_input_identity, test_tool_registry|Individual v3 behavior, boundary and fault evidence outstanding.|
|G01.1|observations|PARTIAL|post_owner.py|test_capture, test_all_fields|v3/compare10.json covers sanitized shape only. Raw values and cookie necessity unresolved.|
|G02.1|57 pairs|PARTIAL|read_plan.py, read_result.py, read_fields.py|test_all_fields, test_denial, test_observed, test_sdk|Synthetic exact wire and all six projected fields. Eight redactions per request, no real totals.|
|G03.1|20 records|PARTIAL|read_plan.py, read_result.py, read_fields.py|test_all_fields, test_denial, test_observed, test_sdk|Synthetic exact wire and all six projected fields. Eight redactions per request, no real totals.|
|G04.1|local HAR|UNVERIFIED|scripts/post_owner.py + owner/|test_capture|Individual v3 behavior, boundary and fault evidence outstanding.|
|G05.1|large form|UNVERIFIED|tests_candidate|test_denial, test_observed, test_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|G05.2|RPC session|UNVERIFIED|tests_candidate/test_compound.py|test_reject_effect|Individual v3 behavior, boundary and fault evidence outstanding.|
|G05.3|binary stream|UNVERIFIED|read_frames.py + read_wire.py|test_native, test_rpc_sdk|Individual v3 behavior, boundary and fault evidence outstanding.|
|G06.1|owner drafts|PARTIAL|post_owner.py, run_post_candidate.py|test_capture, test_incomplete, test_review, test_partial, test_ready_offline|Four offline draft sets. Windows PowerShell execution and owner live pending.|

## Macro · 15

PASS 0 · FAIL 0 · PARTIAL 13 · BLOCKED 0 · NA 0 · NOT_RUN 0 · UNVERIFIED 2

|ID|Scope|Status|Implementation|Related methods|Open evidence|
|---|---|---|---|---|---|
|U01|Global acceptance gate|PARTIAL|post_candidate.py|—|Inventory and body digest checks in v3/inputs.json. Independent behavior and trace freeze open.|
|U02|Global acceptance gate|PARTIAL|read_wire.py, source.py|test_idle_cancel, test_malformed, test_pool, test_forward, test_compression, test_loopback, test_private_before_connect, test_version_denial|Loopback version tests plus direct/proxy fixtures. Independent per-version lane verification open.|
|U03|Global acceptance gate|PARTIAL|read_payload.py, read_binary.py, read_legacy.py, read_thrift.py|test_backpressure, test_golden, test_host, test_incomplete_fourth, test_split_and_budget, test_denials, test_independent, test_no_class_lookup, test_reject_invalid, test_wire, test_stdio, test_bad_encoding, test_encodings, test_html_inert, test_vendor, test_xml, test_exact, test_schema, test_before_dispatch, test_host, test_independent, test_negative, test_proper_prefixes|Codec probes and Java vectors. Full independent property inventory unavailable.|
|U04|Global acceptance gate|PARTIAL|read_protocol.py, read_plan.py, read_legacy.py|test_denials, test_independent, test_no_class_lookup, test_reject_invalid, test_wire, test_stdio, test_batch, test_http_batch, test_odata, test_partial_search, test_persisted, test_sparql, test_wsdl|Selected envelopes and transport. C07 and protocol coverage unresolved.|
|U05|Global acceptance gate|PARTIAL|read_fields.py, read_plan.py|test_all_fields, test_controls|Exact synthetic multimap. Browser control matrix incomplete.|
|U06|Global acceptance gate|PARTIAL|read_plan.py, read_cookies.py|test_default_path, test_equal_values, test_binding, test_parallel_grants|Typed binding and scoped sessions. Parallel and rotation evidence incomplete.|
|U07|Global acceptance gate|PARTIAL|read_result.py, read_plan.py|test_all_fields, test_links, test_opaque, test_tool_registry|Six-field projection and paging. Nested continuation unverified.|
|U08|Global acceptance gate|PARTIAL|source.py, read_wire.py, read_plan.py|test_cookie_downgrade, test_denied, test_host_tamper, test_legacy, test_peer, test_unicode, test_unsafe_target, test_idle_cancel, test_malformed, test_pool, test_cumulative_ratio, test_exact_limit, test_host_stack, test_invalid_suffix|Resource limits and denials. Full cross-feature accounting and independent spies open.|
|U09|Global acceptance gate|UNVERIFIED|read_plan.py|test_combinations|Historic pair runner has no independently approved compatibility denominator.|
|U10|Global acceptance gate|PARTIAL|read_fields.py, read_result.py, read_plan.py|test_all_fields|R16 synthetic comparison plus v3/compare10.json. Owner capture outstanding.|
|U11|Global acceptance gate|UNVERIFIED|read_payload.py, read_frames.py|test_extension|Legacy extension test. Complete trusted extension modes unverified.|
|U12|Global acceptance gate|PARTIAL|run_post_candidate.py, post_owner.py|test_capture, test_incomplete, test_review, test_partial, test_ready_offline|Draft and one-time marker, offline preflight and partial receipts. Windows kit and owner live outstanding.|
|U13|Global acceptance gate|PARTIAL|post_candidate.py|test_tool_registry|v3/compare10.json exact ID comparison. Source assertions unchanged. Q07 and independent platform review open.|
|U14|Global acceptance gate|PARTIAL|build_core_wheel.py, verify_wheel.py|test_artifact_and_contamination|v3/build10.txt, check10.txt, extracted kit. Independent identity verification open.|
|U15|Global acceptance gate|PARTIAL|source.py, read_plan.py, test_host_authority.py|—|v3/delta.txt and REPORT.md. Independent Host boundary and change review open.|
