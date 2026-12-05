# Acceptance baseline status

The exact approved wording of the historical 20 questions was not found in the repository or the available local materials reviewed. `historical_20q_plan.json` explicitly identifies itself as headings-only and exact text unverified; its 37 historical tool arguments also include fixed IDs. It is not safe to treat that artifact as the authoritative test or compare against the reported 146/200.

A proposed 20-question reconstruction is now in `acceptance/proposed_20q_v1.json`. It preserves the 20 topics/order, uses a five-dimension rubric (0–2 each, 200 total), and marks dynamic ID chains. Its status requires owner approval and historical equivalence is explicitly false. No score, acceptance, or live result is claimed in this mission.

The existing Core has a generic acceptance plan template, but it does not prove that the historical Tourism question text is the same. The next acceptance must bind each prompt to tool IDs observed in that run, record the full MCP response and source references, and assess semantic correctness, completeness, source validity, freshness, and real MCP execution separately. Missing data, unsupported tools, stale cache, and errors must not be scored as successful retrieval.


## Existing shared acceptance machinery inspected

`mcp core/scripts/run_20q_acceptance.py` requires an approved, provenance-bearing 20-question plan, exact ordered IDs 1–20, coverage of all 15 tools, explicit live/offline mode and bounded deadline. It resolves `$ref` values from previous call output, checks installed package/Core wheel origins and hash, captures raw MCP calls, and refuses to score offline capture as live. Its score validator verifies evidence references and five-dimension arithmetic, but explicitly returns `STRUCTURE_VALID_NOT_SEMANTIC_ACCEPTANCE`; a human still owns semantic scoring. `run_profile_acceptance.py` provides content assertions and reports source limitations, but requires a separate profile acceptance schema and explicit expected assertions. Neither script can reconstruct the missing historical wording or establish bank facts without evidence.

The corrected Tourism `live_all_tools.py` is deliberately a bounded tool smoke, not a 20-question score. It verifies registration/schema presence, same-run IDs, response status, warnings, source count and item count. The profile-level semantic assertions and human scoring must be supplied by an approved bank-specific acceptance plan after source evidence exists. No current response or no registered ID is recorded as skipped, never passed.
