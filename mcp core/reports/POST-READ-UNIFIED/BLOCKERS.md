# Five baseline blockers and closure tests

## D03.1 and D03.2 — resolved for the reference fixture

The original CLI returned no DOM. Firefox download was denied by the CDN. A separate Playwright pipe to installed Chromium 156.0.8078.79 provided an offline DOM using set_content, disabled networking and no form submission. From mcp core, run `python scripts/post_form_oracle.py /usr/bin/chromium` with Playwright available as a development tool. Inspect stdout independently before updating tests_candidate/form_oracle.json. The file pins fixture bytes, browser version, target, verb, encoding and all ten ordered pairs. test_unified.Unified.test_submitter compares them against the existing parser and rejects an off-origin override. This does not certify scripts or arbitrary browser-only controls.

## C07.1 — AMF

No verified cross-platform Python codec and reference corpus in the optional lock. Evaluate Apache Flex BlazeDS AMF0/AMF3 as an independent local vector producer. Require public read-only remoting envelope, target and response URI, typed numbers, UTF-8, nested arrays, repeated string references and bounded object graph. Reject unknown aliases, externalizable types, unresolved references, truncated U29 and undeclared operations before dispatch. Compare bytes and decoded primitive responses against a separately reviewed Python codec. No dynamic class creation or Java service in the runtime.

## C07.2 — Hessian

Use the Caucho Hessian reference library offline to produce Hessian 1 and 2 calls and replies for a fixed catalogue read. Pin library source, license and vector hashes. Compare compact integers, binary chunks, supplementary Unicode, lists and fault envelopes. Require an audited Python primitive-only decoder, bounded reference tables, no class loading and rejection of unknown methods, trailing data and incomplete chunks.

## C07.3 — Burlap

Generate a distinct XML fixture with the Caucho Burlap reference implementation. Compare UTF-8 call/method/parameter order, typed reply and fault envelopes. Require a reviewed interoperable binding with DTD, external resources, arbitrary object types and dynamic invocation disabled. Check malformed nesting, extra methods, invalid fault and an oversized response. Plain XML round-trip cannot certify Burlap.

For each C07 row the missing prerequisite is a reviewed library and independent reference bytes. Record exact package/version, maintenance and redistribution terms, source and digest, verify Linux and Windows support in an optional lock, then integrate through read_payload and read_protocol under existing Host limits. Require local POST positive and negative tests, one SDK scenario per family and rejection before dispatch for unauthorized actions. Keep all three blocked until those checks pass. No owner live traffic is necessary to resolve them.

## Offline dependency review before dev5

Binary-only resolution on the development host found no matching wheel for PyAMF 0.8.0 or burlap 0.9.124. This does not establish protocol compatibility from the package name. python_hessian 1.2.0 (py2.py3-none-any, SHA256 3a54c3b17990c4d036b26898099cfa86ecc6f15744570c71ed728eaaa7457076) declares BSD and six >=1.7.0. Only its archive listing and metadata were reviewed. Neither restricted primitive-only parsing nor independent reference compatibility is established. None of these packages was added to the runtime. C07 stays blocked.
