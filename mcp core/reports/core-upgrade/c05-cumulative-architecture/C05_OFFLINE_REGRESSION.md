# Offline regression record

Executed baseline: MCP SDK 2.3.0 over actual STDIO subprocess, Core wheel 0.2.5.dev6 in isolated target, HTTPX MockTransport restricted to two configured URLs and GET. No external network or bank request.

Result: 15 tools exposed; no MCP protocol error; 0 system entities; 116 unverified references; exactly 2 mock requests. This is offline fixture replay, not live retrieval. Wheel SHA-256: 22ae932ed6e66b67c53639056472db09afeae59319a6182d92d0c8dc4efb46c3. Fixture hashes: 4bdd5a447b5845867e73e0d2bdf591e7d46bb1a6313b839cd754333db6939f21 and 16f806453efa466f3542a056dd9c8f7edd2c45a2b456ec646f131ddc8baad32f.

Step02 unittest and full C01-C09 suite were not completed. No before/after implementation comparison exists. Prepared Tourism venv inspected read-only: Python 3.12.16; mcp 2.3.0; pip check clean; pytest/wheel/build absent. No dependency versions changed.

This demonstrates SDK/STDIO with mocked HTTP and reference wheel. It does not prove live retrieval, identity, generic candidate classification or OS-wide egress. No code, wheel, profile, graph, stable 0.2.4, Saman or Tourism source changed.
