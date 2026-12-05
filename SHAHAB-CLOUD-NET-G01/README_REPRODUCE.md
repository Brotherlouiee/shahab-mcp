# SHAHAB-CLOUD-NET-G01 reproduction

This runner is safe by default: invoking it without an explicit mode sends no HTTP traffic. It uses only approved fixed URLs, GET, TLS verification enabled, redirects disabled, sequential requests, bounded time/body sizes, and does not print or persist raw response bodies or proxy values.

## Requirements

- Python 3.10+ standard library
- cURL 8.x on PATH
- Existing environment proxy configuration, if provided by the authorized cloud runtime. Do not copy private proxy settings from another machine.

## Commands

```bash
python network_probe.py --negative-only
python network_probe.py --live
python network_probe.py --retry-p01-once
python network_probe.py --fresh-live
```

`--live` runs one control GET, P01-P06, and P07 only if a same-host `/s/` link is actually observed in the P02 HTML. `--retry-p01-once` requires an existing `live_results.json`; it sends exactly one P01 GET. `--fresh-live` is intended for a separate new process and sends only P02/P03. These modes are owner-authorized live tests and must not be used beyond the route limits in the mission. Do not use `--retry-p01-once` except as the single retry allowed by that mission.

The project route identifiers and exact percent-encoded URLs came from PR2 `SOURCE_ROUTES.json` at `2a2ccdd743f6d7312e7af02ea5023fd5ff4a6438`; the PDF URL came from PR2 `pdf_validation.json`. The P07 URL is never guessed. The runner captures a body hash and selected non-sensitive status metadata only; temporary body/header files are removed after each request.

Exit code 0 means the runner completed, not that the bank content passed. Review `live_results.json`, `retry_p01_results.json`, `fresh_process_results.json`, `http_evidence.jsonl`, and the acceptance matrix.
