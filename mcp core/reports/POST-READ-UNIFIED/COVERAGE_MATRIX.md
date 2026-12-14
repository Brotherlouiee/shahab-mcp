# POST READ UNIFIED

Full scope of each row in the JSON requirement field. Paths relative to src/shahab_mcp_core unless otherwise indicated.

id|dimension|capability|standard|existing_evidence|gap|implementation_path|positive_test|negative_test|integration_test|status|coverage|residual
---|---|---|---|---|---|---|---|---|---|---|---|---
A01.1|A|HTTP/1.0|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|HTTP/1.0|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A01.2|A|HTTP/1.1|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|HTTP/1.1|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A01.3|A|HTTP/2|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|HTTP/2|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A01.4|A|HTTP/3 QUIC|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|HTTP/3 QUIC|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A01.5|A|TLS ALPN CA|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|TLS ALPN CA|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A01.6|A|proxy CONNECT SOCKS|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|proxy CONNECT SOCKS|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A01.7|A|mTLS|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|mTLS|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A01.8|A|pool cancellation|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|pool cancellation|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A02.1|A|URI IDNA path|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|URI IDNA path|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A02.2|A|query multimap|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|query multimap|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A02.3|A|dynamic query approval|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|dynamic query approval|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A03.1|A|application headers|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|application headers|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A03.2|A|negotiation q|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|negotiation q|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A03.3|A|injection|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|injection|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A04.1|A|chunked|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|chunked|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A04.2|A|trailers|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|trailers|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A04.3|A|100 continue|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|100 continue|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A04.4|A|status|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|status|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A04.5|A|redirect|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|redirect|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A05.1|A|gzip|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|gzip|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A05.2|A|deflate|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|deflate|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A05.3|A|br|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|br|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A05.4|A|zstd|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|zstd|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A05.5|A|stacked encoding|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|stacked encoding|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A05.6|A|expansion bounds|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|expansion bounds|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A06.1|A|typed errors|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|typed errors|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
A06.2|A|repeat safe retry|RFC 9110/11xx, 9112–14, 9000|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|repeat safe retry|source.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B01.1|B|absent vs empty|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|absent vs empty|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B01.2|B|octets|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|octets|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B01.3|B|vendor MIME|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|vendor MIME|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B02.1|B|JSON schema|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|JSON schema|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B02.2|B|decimal|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|decimal|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B02.3|B|duplicate keys|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|duplicate keys|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B03.1|B|ordered form|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|—|read_fields.py + read_plan.py|test_unified.Unified.test_observed|test_unified.Unified.test_denial|Host → Provider → SourceClient|PASS_NEW|THIN_INTEGRATION|Synthetic values and 20 sample records only. No live pagination claim.
B04.1|B|multipart form files|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|multipart form files|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B04.2|B|mixed related alternative nested|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|mixed related alternative nested|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B04.3|B|attachments|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|attachments|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B05.1|B|XML namespaces|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|XML namespaces|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B05.2|B|XSD C14N|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|XSD C14N|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B05.3|B|SOAP|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|SOAP|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B05.4|B|MTOM XOP|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|MTOM XOP|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B05.5|B|DTD guard|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|DTD guard|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B06.1|B|text HTML XHTML|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|text HTML XHTML|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B06.2|B|CSV TSV|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B06.3|B|YAML|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B06.4|B|TOML|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B06.5|B|INI|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B06.6|B|SQL|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|SQL|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B06.7|B|SPARQL|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|SPARQL|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B06.8|B|SSE|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B06.9|B|NDJSON|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B06.10|B|JSON-seq|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B06.11|B|multipart stream|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|multipart stream|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B07.1|B|CBOR|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|test_payload.Integrated.test_binary|GAP|OPTIONAL_EXTENSION|Static framing manifest, tested in worker. SDK test pending.
B07.2|B|MessagePack|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|test_payload.Integrated.test_binary|GAP|OPTIONAL_EXTENSION|Static framing manifest, tested in worker. SDK test pending.
B07.3|B|BSON|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B07.4|B|Protobuf|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B07.5|B|ASN.1 BER DER TLV|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B07.6|B|Avro|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B07.7|B|Thrift|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Thrift|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B07.8|B|FlatBuffers|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|FlatBuffers|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B07.9|B|CapnProto|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|CapnProto|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B07.10|B|Arrow IPC|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B07.11|B|fixed record|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B07.12|B|length delimiter|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B07.13|B|base encodings|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Remaining profile variants and SDK proof|read_payload.py|test_payload.PayloadTests.test_roundtrip|test_vectors / test_roundtrip (subset)|—|GAP|OPTIONAL_EXTENSION|No unified proof
B08.1|B|PDF|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|PDF|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B08.2|B|OpenXML|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|OpenXML|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B08.3|B|image|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|image|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B08.4|B|opaque|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|opaque|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
B09.1|B|charset BOM meta|RFC 8259, 7464, 8949, 7578, MIME 2045/46, W3C XML|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|charset BOM meta|read_codec.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C01.1|C|REST|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|REST|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C01.2|C|custom RPC|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|custom RPC|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C02.1|C|GraphQL AST|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|GraphQL AST|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C02.2|C|persisted APQ|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|persisted APQ|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C02.3|C|batch|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|batch|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C02.4|C|incremental|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|incremental|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C02.5|C|subscription|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|subscription|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C03.1|C|JSON-RPC 1|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|JSON-RPC 1|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C03.2|C|JSON-RPC 2|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|JSON-RPC 2|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C03.3|C|XML-RPC|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|XML-RPC|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C03.4|C|SOAP WSDL WS-Addressing|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|SOAP WSDL WS-Addressing|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C04.1|C|gRPC native|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|gRPC native|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C04.2|C|gRPC-Web|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|gRPC-Web|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C04.3|C|Connect|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Connect|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C04.4|C|Flight|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Flight|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C05.1|C|OData query|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|OData query|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C05.2|C|OData batch|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|OData batch|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C05.3|C|Elasticsearch OpenSearch|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Elasticsearch OpenSearch|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C05.4|C|Solr|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Solr|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C06.1|C|SPARQL|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|SPARQL|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C06.2|C|RDF|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|RDF|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C07.1|C|AMF|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|AMF|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C07.2|C|Hessian|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Hessian|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C07.3|C|Burlap|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|Burlap|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C08.1|C|batch correlation|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|batch correlation|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C08.2|C|application/http|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|application/http|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C09.1|C|backpressure|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|backpressure|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C09.2|C|resume|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|resume|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
C09.3|C|WebSocket|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|outside HTTP POST|read_plan.py|—|—|—|NOT_APPLICABLE_BY_SEMANTICS|OUT_OF_SCOPE|Not HTTP POST
C09.4|C|WebTransport|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|outside HTTP POST|read_plan.py|—|—|—|NOT_APPLICABLE_BY_SEMANTICS|OUT_OF_SCOPE|Not HTTP POST
C09.5|C|GET EventSource|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|outside HTTP POST|read_plan.py|—|—|—|NOT_APPLICABLE_BY_SEMANTICS|OUT_OF_SCOPE|Not HTTP POST
C10.1|C|extension manifest|GraphQL HTTP, JSON-RPC, OData 4, gRPC, W3C SPARQL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|extension manifest|read_plan.py|—|—|test_payload.Integrated.test_binary|GAP|THIN_INTEGRATION|Static framing manifest, tested in worker. SDK test pending.
D01.1|D|ordered fields|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|—|read_fields.py + read_plan.py|test_unified.Unified.test_observed|test_unified.Unified.test_denial|Host → Provider → SourceClient|PASS_NEW|THIN_INTEGRATION|Synthetic values and 20 sample records only. No live pagination claim.
D02.1|D|typed transforms|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|typed transforms|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
D02.2|D|lookup|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|lookup|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
D02.3|D|internal filters|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|internal filters|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
D03.1|D|successful controls|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|successful controls|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
D03.2|D|submit overrides|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|submit overrides|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
D03.3|D|image coordinates|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|image coordinates|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
D04.1|D|hydration|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|hydration|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
D04.2|D|browser dependent|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|browser dependent|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
D05.1|D|resource ceilings|WHATWG HTML/URL|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|resource ceilings|read_plan.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E01.1|E|sequence|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|sequence|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E01.2|E|branch|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|branch|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E01.3|E|parallel|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|parallel|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E01.4|E|HEAD OPTIONS|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|HEAD OPTIONS|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E01.5|E|origins|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|origins|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E02.1|E|JSON Pointer|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|JSON Pointer|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E02.2|E|XPath|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|XPath|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E02.3|E|CSS meta|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|CSS meta|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E02.4|E|raw HTML token|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|raw HTML token|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E02.5|E|trailers|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|trailers|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E02.6|E|multipart|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|multipart|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E02.7|E|binary|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|binary|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E02.8|E|embedded state|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|embedded state|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E03.1|E|scoped cookies|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|scoped cookies|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E03.2|E|rotation|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|rotation|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E03.3|E|partitioned|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|partitioned|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E04.1|E|public tokens|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|public tokens|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E04.2|E|credential provider|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|credential provider|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E04.3|E|signatures|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|signatures|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E05.1|E|classification|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|classification|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
E05.2|E|redaction|RFC 6265, 6901, 9421|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|redaction|read_flow.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F01.1|F|MIME|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|MIME|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F01.2|F|technical failure|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|technical failure|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F02.1|F|public schema|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|public schema|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F02.2|F|table spans|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|table spans|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F02.3|F|cards|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|cards|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F03.1|F|cursor|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|cursor|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F03.2|F|link|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|link|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F03.3|F|keyset|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|keyset|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F03.4|F|resume|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|resume|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F03.5|F|dedup|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|dedup|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
F04.1|F|SDK registry|RFC 8288, MCP 2.3|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|SDK registry|read_result.py|—|—|—|GAP|THIN_INTEGRATION|No unified proof
G01.1|G|observations|HAR 1.2|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|—|tests_candidate|HAR structure 2/38/75 and 35/71/108|redacted values excluded|catalogue.json|PASS_EXISTING|DIRECT_REUSE|No token equality inferred
G02.1|G|57 pairs|HAR 1.2|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|—|read_fields.py + read_plan.py|test_unified.Unified.test_observed|test_unified.Unified.test_denial|Host → Provider → SourceClient|PASS_NEW|THIN_INTEGRATION|Synthetic values and 20 sample records only. No live pagination claim.
G03.1|G|20 records|HAR 1.2|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|—|read_fields.py + read_plan.py|test_unified.Unified.test_observed|test_unified.Unified.test_denial|Host → Provider → SourceClient|PASS_NEW|THIN_INTEGRATION|Synthetic values and 20 sample records only. No live pagination claim.
G04.1|G|local HAR|HAR 1.2|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|local HAR|tests_candidate|—|—|—|GAP|THIN_INTEGRATION|No unified proof
G05.1|G|large form|HAR 1.2|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|large form|tests_candidate|—|—|—|GAP|THIN_INTEGRATION|No unified proof
G05.2|G|RPC session|HAR 1.2|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|RPC session|tests_candidate|—|—|—|GAP|THIN_INTEGRATION|No unified proof
G05.3|G|binary stream|HAR 1.2|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|binary stream|tests_candidate|—|—|—|GAP|THIN_INTEGRATION|No unified proof
G06.1|G|owner drafts|HAR 1.2|dev2 R01, test_read_flow + test_read_codec + test_r01 (subset)|owner drafts|tests_candidate|—|—|—|GAP|THIN_INTEGRATION|No unified proof
