# {{BANK_NAME_TEXT}} — public bank MCP

This generated project uses the shared `shahab-mcp-core` runtime. It does not contain a copy of Core source.

## Accepted runtime artifact

- Distribution: `shahab-mcp-core=={{CORE_VERSION}}`
- Wheel SHA-256: `{{CORE_SHA256}}`
- Repository reference: `{{CORE_WHEEL_REFERENCE}}`
- MCP SDK: `mcp=={{CORE_SDK_VERSION}}`

Verify the Wheel SHA-256 against `core_artifact.json` before installing it. Do not select a newer Wheel by filename or silently substitute another version. A different Core version requires explicit selection and compatibility evidence in its own approved change.

## Reproducible local installation and launch

From a locked Python environment, verify the recorded Wheel hash, install the exact approved Core Wheel with `python -m pip install --no-deps <verified-wheel-path>`, then build this project with `python -m pip wheel --no-deps --wheel-dir dist .` and install the resulting bank Wheel with `python -m pip install --no-deps dist/<bank-wheel-filename>`. The lock used to prepare the environment must pin the SDK and runtime dependencies; do not generate or edit a lock here.

The generated Profile is intentionally unconfigured. It has no source routes, selectors, host grants, or POST authorization. Set up only sources approved for this bank and keep the Profile outside the package. From any working directory, start the server with an explicit Profile path:

```text
python -m bank_project --profile "<absolute-path-to-bank_profile.json>"
```

Without a configured route, the tools report that the capability is not configured. This does not establish that the bank lacks the service. The acceptance plan remains `DRAFT`; generation does not authorize bank or reference-site traffic.
