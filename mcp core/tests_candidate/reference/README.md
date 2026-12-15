# Independent offline samples for C07

OpenJDK 21 source-file mode generates only synthetic traffic bytes in memory. Use the following Maven Central artifacts in a separate directory. Versions and SHA-256 values are pinned here. The reference jars are neither included nor used in the product.

| Maven Central path | SHA-256 | License |
|---|---|---|
| com/caucho/hessian/4.0.66/hessian-4.0.66.jar | e640042084a9f23436ce11430c4424832be783e0171f2c6b0e5eb9175a6c01c5 | Apache 1.1 |
| org/apache/flex/blazeds/flex-messaging-core/4.8.0/flex-messaging-core-4.8.0.jar | 03d8c242aaee682a29fa0d0ecff85dfb2025f0a8ff12cf4f3b3beae7595a86bd | Apache 2.0 |
| org/apache/flex/blazeds/flex-messaging-common/4.8.0/flex-messaging-common-4.8.0.jar | a9ca7bc5198ffc60f6c68753d41f8ec461acade3b45c60cbcf209a1c5da07924 | Apache 2.0 |

Run from the Core directory after verifying the files.

    java -cp "$REFERENCE_JARS/*" tests_candidate/reference/LegacyVectors.java > observed.hex
    diff -u tests_candidate/reference/legacy.hex observed.hex

The two rows in a reply deliberately refer to the same map. Calls use catalog.read, Persian text, integer, false and null. Hessian 1 writes the reply envelope in writeFault itself. BlazeDS uses a length sentinel of 1. Caucho emits a literal unbound burlap prefix. These are reference samples only. They do not freeze a contract, approve a method for real use or demonstrate arbitrary SDK coverage.

For B07.7, the independent Java protocol API fixture implements the field numbers and types in catalog.thrift. It does not load the Python schema. Use Maven Central org/apache/thrift/libthrift/0.25.0/libthrift-0.25.0.jar (Apache 2.0), SHA-256 0d79412164e2f48dcaab541e23a324dac44ea4574c8aa4ea1261c72fc69e73c0.

    java -cp "$THRIFT_JAR" tests_candidate/reference/ThriftVectors.java > thrift-observed.hex
    diff -u tests_candidate/reference/thrift.hex thrift-observed.hex

For B09.1, charset_vectors.py uses the system iconv with explicit character inputs. The JIS-2004 common-subset sample uses JISX0213. This checks the selected shared character only. It does not establish equivalence of all code points.
