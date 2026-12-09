# Graph retrieval helper

The helper accepts only a natural-language question; expected target IDs and test oracles stay in the separate audit suite.

```sh
python "mcp core/scripts/graph_retrieval_helper.py" \
  "How should I validate a knowledge graph result against its approved source?" \
  --graph "mcp core/docs/Graphify_MCP_Documents_Graph.json" \
  --graphify /workspace/.tools/graphify/bin/graphify \
  --sources-root "mcp core/docs" \
  --depth 1 --budget 1800
```

The helper first asks the installed Graphify CLI to route the natural query. If the response is over the requested budget or lacks a strong route, it tries fewer seeds and a narrower depth. For compound questions, it diversifies graph-derived seeds and reserves 600 CLI-budget units for direct source excerpts. It deduplicates result nodes by stable ID while retaining source locators. For ambiguous or low-evidence routes it reads matching lines directly from only the approved lessons and Playbook files. The helper does not read the test oracle and does not change Graphify.

`--budget` is the aggregate requested CLI output cap; Graphify subqueries for compound questions use at most 1200. The normal response omits raw Graphify text; pass `--debug` to include it for audit runs. The acceptance suite records both raw diagnostic output and compact response character counts. Character counts are not token counts, and actual model token telemetry is `NOT_MEASURED`.
