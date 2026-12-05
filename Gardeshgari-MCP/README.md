# Tourism Bank MCP

Read-only MCP server for public information from Tourism Bank. It uses shared `shahab-mcp-core==0.2.4`; Core is maintained once at repository root and is not copied into this project.

## Reproducible setup

Use Python 3.11 or newer. Provide the approved Core v0.2.4 wheel through `SHAHAB_CORE_WHEEL` if it is not at the sibling repository path expected by the setup script.

- Linux/macOS: `bash scripts/setup.sh`
- Windows PowerShell: `./scripts/setup.ps1`
- Run offline guard tests: `.venv/bin/python -m unittest discover -s tests -p 'test_*.py'` (Windows: `.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py'`)
- Build the wheel: Linux/macOS `bash scripts/build_wheel.sh`; Windows `./scripts/build_wheel.ps1`
- Start stdio server: `.venv/bin/python -m bank_project --profile config/bank_profile.json`

The `tests/live_*.py` scripts make real public HTTPS GET calls and are not part of offline test discovery. They require the explicit `TOURISM_LIVE_TEST_ACK=YES` environment variable. They must only be run under a separately authorized live-acceptance plan. They never perform POST, login, banking actions, or recursive crawling.

The old exact 20-question acceptance questionnaire is not available in the repository. The historical headings-only plan is not a scored baseline.
