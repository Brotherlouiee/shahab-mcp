"""Pure projection tests; no source network, browser execution or signing."""
import copy
import hashlib
import unittest
from urllib.parse import urlencode

from shahab_mcp_core.public_search_contract import (
    PublicSearchContract, PublicSearchContractError, project_public_search_url,
    verify_public_search_contract, verify_public_search_destination, reviewed_public_search_shape_sha256,
)


SOURCE = "https://public.example.org/new-search"
ACTION = "https://public.example.org/new-search"
SCRIPT = """
const _location = "new-search";
let query = "query=" + encodeURIComponent(document.querySelector("#keyword").value);
query += "&kind=" + encodeURIComponent(document.querySelector("#kind").value);
location = '/' + _location + '?' + query;
"""
FORM = """
<main><form id="search" action="/new-search" method="{method}">
<input type="search" name="query" id="keyword" required maxlength="80">
<select id="kind" name="kind"><option value="law">Law</option>
<option value="regulation">Regulation</option><option disabled value="draft">Draft</option></select>
<input name="csrf_token" type="hidden" value="fixture-withheld">
</form>{script}</main>
"""


def digest(body):
    return hashlib.sha256(body).hexdigest()


def sample(kind="form_get"):
    body = FORM.format(method="get" if kind == "form_get" else "post",
                       script="" if kind == "form_get" else '<script id="search-script">' + SCRIPT + '</script>').encode()
    proof = {"kind": kind}
    if kind != "form_get":
        proof.update(script_selector="#search-script", script_sha256=digest(SCRIPT.encode()),
                     script_literals=["new-search", "query=", "kind="])
    contract = {"source_url": SOURCE, "source_sha256": digest(body), "action_url": ACTION,
                "form_selector": "#search", "query_bytes": 1024,
                "fields": {
                    "query": {"kind": "text", "required": True, "max_length": 80, "control_selector": "#keyword"},
                    "kind": {"kind": "select", "required": False, "values": ["law", "regulation"],
                             "control_selector": "#kind"},
                }, "proof": proof}
    return body, contract


def amend(body, contract, old, new):
    result = body.replace(old, new)
    contract = copy.deepcopy(contract)
    contract["source_sha256"] = digest(result)
    return result, contract


class PublicSearchContractTests(unittest.TestCase):
    def rejected(self, body, contract, args=None, source=SOURCE):
        with self.assertRaises(PublicSearchContractError):
            project_public_search_url(body, source, contract, {"query": "central bank"} if args is None else args)

    def test_signed_get_native_form_and_persian_query(self):
        body, contract = sample()
        query = "قانون بانک مرکزی جمهوری اسلامی ایران"
        verified = verify_public_search_contract(body, SOURCE, contract)
        self.assertEqual(verified, PublicSearchContract.from_dict(contract))
        self.assertEqual(verified.as_dict(), contract)
        url = project_public_search_url(body, SOURCE, verified, {"kind": "law", "query": query})
        self.assertEqual(url, ACTION + "?" + urlencode([("query", query), ("kind", "law")]))
        self.assertNotIn("csrf_token", url)
        self.assertNotIn("fixture-withheld", url)
        self.assertEqual(verify_public_search_destination(body, SOURCE, verified, {"query": query, "kind": "law"}, url), url)

    def test_reviewed_get_script_even_when_markup_says_post(self):
        body, contract = sample("reviewed_get_script")
        url = project_public_search_url(body, SOURCE, contract, {"query": "central bank", "kind": "law"})
        self.assertEqual(url, ACTION + "?query=central+bank&kind=law")
        no_script = copy.deepcopy(contract)
        no_script["proof"] = {"kind": "form_get"}
        self.rejected(body, no_script)

    def test_exact_source_and_current_body_proof(self):
        body, contract = sample()
        self.rejected(body + b" ", contract)
        self.rejected(body, contract, source=SOURCE + "?other=1")
        self.rejected(body, contract, source="https://another.example.org/new-search")
        b, c = amend(body, contract, b'id="search"', b'id="another"')
        self.rejected(b, c)

    def test_reviewed_live_shape_allows_timestamp_without_raw_proof_relaxation(self):
        body, exact = sample("reviewed_get_script")
        reviewed = copy.deepcopy(exact)
        reviewed["source_binding"] = "reviewed_live_shape"
        reviewed["form_shape_sha256"] = reviewed_public_search_shape_sha256(body, SOURCE, exact)
        live = body.replace(b"<main>", b'<main data-timestamp="new-current">')
        live = live.replace(b'fixture-withheld', b'new-anonymous-state')
        live = live.replace(b'id="keyword"', b'id="keyword" value="not-a-search-argument"')
        self.assertNotEqual(digest(live), digest(body))
        self.rejected(live, exact)
        self.rejected(live, reviewed)  # current receipt required
        for wrong in (digest(body), "not-a-digest", "0" * 64):
            with self.assertRaises(PublicSearchContractError):
                project_public_search_url(live, SOURCE, reviewed, {"query": "law"}, observed_source_sha256=wrong)
        contract = verify_public_search_contract(live, SOURCE, reviewed, observed_source_sha256=digest(live))
        self.assertEqual(contract.as_dict(), reviewed)
        self.assertEqual(contract.source_sha256, digest(body))
        self.assertEqual(contract.source_binding, "reviewed_live_shape")
        url = project_public_search_url(live, SOURCE, contract, {"query": "law"},
                                        observed_source_sha256=digest(live))
        self.assertEqual(url, ACTION + "?query=law")
        self.assertNotIn("new-anonymous-state", url)
        self.assertNotIn("not-a-search-argument", url)
        self.assertEqual(verify_public_search_destination(live, SOURCE, contract, {"query": "law"}, url,
                         observed_source_sha256=digest(live)), url)
        with self.assertRaises(PublicSearchContractError):
            verify_public_search_destination(live, SOURCE, contract, {"query": "law"}, url,
                                             redirects=("https://outside.example.org/",),
                                             observed_source_sha256=digest(live))

    def test_live_shape_rejects_changed_controls_script_and_source(self):
        body, exact = sample("reviewed_get_script")
        reviewed = copy.deepcopy(exact)
        reviewed["source_binding"] = "reviewed_live_shape"
        reviewed["form_shape_sha256"] = reviewed_public_search_shape_sha256(body, SOURCE, exact)
        changes = (
            (b'method="post"', b'method="get"'),
            (b'action="/new-search"', b'action="https://outside.example.org/new-search"'),
            (b'name="query"', b'name="new_query"'),  # not sensitive but not reviewed
            (b'name="query"', b'name="token"'),
            (b'maxlength="80"', b'maxlength="100"'),
            (b'id="kind"', b'id="kind" onchange="unknown()"'),
            (b'<option value="law">Law', b'<option value="law">Changed label'),
            (b'<option value="law">Law', b'<option value="new">Law'),
            (b'document.querySelector', b'otherFunction'),
            (b'<main>', b'<base href="https://outside.example.org/"><main>'),
        )
        for old, new in changes:
            altered = body.replace(old, new)
            with self.subTest(new=new):
                self.assertNotEqual(altered, body)
                with self.assertRaises(PublicSearchContractError):
                    project_public_search_url(altered, SOURCE, reviewed, {"query": "law"},
                                              observed_source_sha256=digest(altered))
        with self.assertRaises(PublicSearchContractError):
            project_public_search_url(body, "https://other.example.org/new-search", reviewed, {"query": "law"},
                                      observed_source_sha256=digest(body))
        edited = copy.deepcopy(reviewed)
        edited["form_shape_sha256"] = "0" * 64
        with self.assertRaises(PublicSearchContractError):
            project_public_search_url(body, SOURCE, edited, {"query": "law"}, observed_source_sha256=digest(body))

    def test_review_digest_only_from_exact_byte_bound_reviewed_script(self):
        body, exact = sample("reviewed_get_script")
        with self.assertRaises(PublicSearchContractError):
            reviewed_public_search_shape_sha256(body + b" ", SOURCE, exact)
        reviewed = copy.deepcopy(exact)
        reviewed["source_binding"] = "reviewed_live_shape"
        with self.assertRaises(PublicSearchContractError):
            PublicSearchContract.from_dict(reviewed)  # missing signed shape
        reviewed["form_shape_sha256"] = reviewed_public_search_shape_sha256(body, SOURCE, exact)
        with self.assertRaises(PublicSearchContractError):
            reviewed_public_search_shape_sha256(body, SOURCE, reviewed)
        native_body, native = sample()
        native["source_binding"] = "reviewed_live_shape"
        native["form_shape_sha256"] = "a" * 64
        with self.assertRaises(PublicSearchContractError):
            project_public_search_url(native_body, SOURCE, native, {"query": "law"},
                                      observed_source_sha256=digest(native_body))
        with self.assertRaises(PublicSearchContractError):
            verify_public_search_contract(body, SOURCE, exact, observed_source_sha256="0" * 64)

    def test_script_digest_and_literals_independently_bound(self):
        body, contract = sample("reviewed_get_script")
        b, c = amend(body, contract, b"encodeURIComponent", b"arbitrary")
        self.rejected(b, c)
        c = copy.deepcopy(contract)
        c["proof"]["script_literals"].append("not_present")
        self.rejected(body, c)
        for missing in ("new-search", "kind="):
            c = copy.deepcopy(contract)
            c["proof"]["script_literals"].remove(missing)
            self.rejected(body, c)
        b, c = amend(body, contract, b'<script id="search-script">', b'<script id="search-script" src="/x.js">')
        self.rejected(b, c)

    def test_unknown_duplicate_missing_and_invalid_arguments(self):
        body, contract = sample()
        for args in (
            {"query": "x", "unknown": "value"},
            [("query", "x"), ("query", "y")],
            {"kind": "law"}, {}, {"query": None}, {"query": ["x"]}, {"query": ""},
            {"query": "x" * 81}, {"query": "x", "kind": "draft"},
            {"query": "x&token=test"}, {"query": "x%26token%3Dtest"}, {"query": "https://outside.example.org"},
            {"query": "//outside.example.org"}, {"query": "x\ny"}, {"query": "x\x00y"},
            {"query": "test", "session": "abc"},
        ):
            with self.subTest(args=args):
                self.rejected(body, contract, args=args)
        c = copy.deepcopy(contract)
        c["query_bytes"] = 5
        self.rejected(body, c)

    def test_dates_only_allow_signed_format_not_uri_values(self):
        body, contract = sample()
        body, contract = amend(body, contract, b"</form>",
                               b'<input id="start" name="s_date" type="text" maxlength="10"></form>')
        contract["fields"]["s_date"] = {"kind": "date", "required": False, "control_selector": "#start",
                                        "format": "YYYY/MM/DD"}
        result = project_public_search_url(body, SOURCE, contract, {"query": "law", "s_date": "1405/09/30"})
        self.assertEqual(result, ACTION + "?query=law&s_date=1405%2F09%2F30")
        for value in ("2026/13/01", "1405/01/00", "1405-09-30", "//outside.example.org", "1405/9/30"):
            self.rejected(body, contract, {"query": "law", "s_date": value})

    def test_bad_network_origins_paths_and_destinations(self):
        body, contract = sample()
        for bad in (
            "http://public.example.org/new-search", "https://other.example.org/new-search",
            "https://public.example.org:444/new-search", "https://user:pass@public.example.org/new-search",
            "https://public.example.org/new-search?query=old", "https://public.example.org/new-search#anchor",
            "https://public.example.org/new-search/../account", "https://public.example.org/new-search/%2e",
            "https://public.example.org//outside", "https://public.example.org/logout",
            "https://127.0.0.1/new-search", "https://192.168.1.1/new-search",
            "https://10.0.0.1/new-search", "https://[::1]/new-search", "https://127.1/new-search",
            "https://service.internal/new-search",
        ):
            with self.subTest(bad=bad):
                c = copy.deepcopy(contract)
                c["action_url"] = bad
                self.rejected(body, c)
        for candidate in (
            "https://other.example.org/new-search?query=x",
            ACTION + "?query=x&redirect=https%3A%2F%2Foutside.example.org",
            ACTION + "?query=x&query=y",
            ACTION + "?query=%78",
        ):
            with self.assertRaises(PublicSearchContractError):
                verify_public_search_destination(body, SOURCE, contract, {"query": "x"}, candidate)
        with self.assertRaises(PublicSearchContractError):
            verify_public_search_destination(body, SOURCE, contract, {"query": "x"}, ACTION + "?query=x",
                                             redirects=("https://outside.example.org/result",))

    def test_same_host_private_ip_rejected(self):
        body, contract = sample()
        for host in ("127.0.0.1", "10.0.0.1", "192.168.1.1", "127.1", "0x7f.0x0.0x0.0x1", "host.local"):
            c = copy.deepcopy(contract)
            c["source_url"] = c["action_url"] = f"https://{host}/new-search"
            self.rejected(body, c, source=c["source_url"])

    def test_no_unsafe_form_paths_or_hidden_interactive_controls(self):
        body, contract = sample()
        cases = (
            (b'action="/new-search"', b'action="//outside.example.org/new-search"'),
            (b'action="/new-search"', b'action="/new-search?redirect=outside.example.org"'),
            (b'action="/new-search"', b'action="/other"'),
            (b'method="get"', b'method="post"'),
            (b'type="search"', b'type="password"'), (b'type="search"', b'type="hidden"'),
            (b'type="search"', b'type="search" disabled'),
            (b'type="search"', b'type="search" style="display: none"'),
            (b'type="search"', b'type="search" form="another"'),
            (b'name="query"', b'name="session"'), (b'name="query"', b'name="not_query"'),
            (b'maxlength="80"', b'maxlength="8"'),
            (b'<form id="search"', b'<form hidden id="search"'),
            (b'<main>', b'<base href="https://outside.example.org/"><main>'),
        )
        for old, new in cases:
            with self.subTest(new=new):
                b, c = amend(body, contract, old, new)
                self.rejected(b, c)

    def test_signed_fields_may_not_select_sensitive_or_nonobserved_names(self):
        body, contract = sample("reviewed_get_script")
        for forbidden in ("session", "sessionId", "csrf_token", "apiKey", "returnUrl",
                          "redirect", "redirect_uri", "target", "callback", "host", "action", "method"):
            c = copy.deepcopy(contract)
            c["fields"][forbidden] = c["fields"].pop("query")
            c["proof"]["script_literals"].append(forbidden)
            self.rejected(body, c)
        c = copy.deepcopy(contract)
        c["fields"]["kind"]["values"].append("draft")
        self.rejected(body, c)
        c = copy.deepcopy(contract)
        c["fields"]["query"]["control_selector"] = "input[name=csrf_token]"
        self.rejected(body, c)
        c = copy.deepcopy(contract)
        c["fields"]["query"]["required"] = False
        self.rejected(body, c)


if __name__ == "__main__":
    unittest.main()
