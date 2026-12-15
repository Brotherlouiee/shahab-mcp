"""Optional local reference collector. Requires Playwright and a local Chromium executable."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

name="form_dependent.html" if sys.argv[2:]==["dependent"] else "form_reference.html"
raw = (Path(__file__).resolve().parents[1] / "tests_candidate" / name).read_bytes()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=sys.argv[1], headless=True, timeout=10000)
    context = browser.new_context(offline=True, service_workers="block")
    context.route("**/*", lambda route: route.abort())
    tab = context.new_page()
    tab.set_content(raw.decode("utf-8"))
    observed = json.loads(tab.locator("#result").text_content(timeout=3000))
    print(json.dumps(dict(sha256=sha256(raw).hexdigest(), chromium=browser.version,
                          observed=observed), ensure_ascii=True, indent=2))
    browser.close()
