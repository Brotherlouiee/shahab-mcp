"""Replay the owner-provided observed-v1 cookie sequence against the installed Core.

The expected receive/send names and order come from the retained owner observation.
The loopback-free HTTPX jar is the independent wire/state oracle; no bank traffic.
"""
import json
from pathlib import Path
import unittest

import httpx
from shahab_mcp_core.read_cookies import outgoing, receive, validate

ROOT = Path(__file__).resolve().parents[1]
OBSERVED = json.loads((ROOT / "reports/POST-READ-UNIFIED/owner/tourism/session-observed-v1.json").read_bytes())
SLOTS = json.loads((ROOT / "reports/POST-READ-UNIFIED/owner/tourism/session-slots.json").read_bytes())
HOST = "www.tourismbank.ir"
BASE = "https://" + HOST


class ObservedV1(unittest.TestCase):
    def test_receive_state_and_exact_next_request_cookies(self):
        slots = {}
        for name, attrs in SLOTS.items():
            slots[name] = dict(
                name=name, origin=HOST,
                domain=None if attrs["host_only"] else HOST,
                path=attrs["path"], http_only=attrs["http_only"],
                same_site=attrs.get("same_site"),
                policy_v2=dict(
                    mode="required" if attrs["secure"] else "ignore",
                    secure=attrs["secure"], persistent=attrs["persistent"],
                ),
            )
            if slots[name]["same_site"] is None:
                slots[name].pop("same_site")
        extra = OBSERVED["additional_slots"]["analytics_nonce_fa"]
        slots["analytics_nonce_fa"] = dict(
            name=extra["name"], origin=HOST,
            domain=None if extra["host_only"] else HOST,
            path=extra["path"], http_only=extra["http_only"],
            same_site=extra["same_site"],
            policy_v2=dict(mode=extra["mode"], secure=extra["secure"],
                           persistent=extra["persistent"]),
        )

        urls = {
            "initial": BASE + "/fa/page/100550.html",
            "nonce": BASE + "/fa/nonce",
            "lookup": BASE + "/fa/page/lookup",
        }
        steps = {
            name: dict(url=urls[name], method="GET" if name != "lookup" else "POST",
                       set=OBSERVED["receive"][name], send=OBSERVED["send"][name])
            for name in urls
        }
        rule = dict(resources={}, cookies=slots, steps=[steps["initial"]])
        for key in slots:
            validate(rule, key, {HOST})

        jar = httpx.Cookies()
        values = {
            "SAMANPORTALSID": "session-a",
            "www_tourismbank_ir_analytic_key": "analytics-a",
            "cookiesession1": "ignored-initial-a",
            "TO01fe85e3": "ignored-nonce-a",
            "analytics_nonce_fa": "ignored-extra-a",
        }

        def apply(stage, issued):
            step = steps[stage]
            headers = []
            for key, value in issued:
                attrs = SLOTS.get(key) if key in SLOTS else extra
                scope = attrs["path"]
                header = f"{key}={value}; Path={scope}"
                if attrs["host_only"] is False:
                    header += f"; Domain={HOST}"
                if attrs["secure"]:
                    header += "; Secure"
                if attrs["http_only"]:
                    header += "; HttpOnly"
                if attrs.get("same_site"):
                    header += f"; SameSite={attrs['same_site']}"
                if attrs["persistent"]:
                    header += "; Max-Age=600"
                headers.append(("Set-Cookie", header))
            response = httpx.Response(200, request=httpx.Request(step["method"], step["url"]),
                                      headers=headers)
            jar.extract_cookies(response)
            return receive(rule, step, jar, response.headers)

        initial = [
            ("SAMANPORTALSID", values["SAMANPORTALSID"]),
            ("www_tourismbank_ir_analytic_key", values["www_tourismbank_ir_analytic_key"]),
            ("cookiesession1", values["cookiesession1"]),
            ("TO01fe85e3", values["TO01fe85e3"]),
            ("www_tourismbank_ir_analytic_key", "ignored-extra-a"),
        ]
        # The additional /fa slot has the same wire name as the approved
        # /fa/page slot; the input record identifies it by the internal key.
        initial[-1] = ("analytics_nonce_fa", "ignored-extra-a")
        changed = apply("initial", initial)
        self.assertEqual(set(changed), {"SAMANPORTALSID", "www_tourismbank_ir_analytic_key"})
        self.assertEqual({c.name for c in jar.jar},
                         {"SAMANPORTALSID", "www_tourismbank_ir_analytic_key"})

        nonce = apply("nonce", [
            ("analytics_nonce_fa", "ignored-nonce-analytics"),
            ("TO01fe85e3", "ignored-nonce-rotated"),
        ])
        self.assertEqual(nonce, {})
        rule["steps"] = [steps["nonce"]]
        header, _ = outgoing(rule, steps["nonce"], jar, 2**31)
        self.assertEqual(header, "SAMANPORTALSID=session-a")

        lookup = apply("lookup", [("TO01fe85e3", "ignored-lookup-rotated")])
        self.assertEqual(lookup, {})
        rule["steps"] = [steps["lookup"]]
        # An unrelated same-host jar item must not join the authorized output.
        stray = httpx.Response(200, request=httpx.Request("GET", urls["lookup"]),
                               headers={"Set-Cookie": "UNAPPROVED=other-session; Path=/; Secure"})
        jar.extract_cookies(stray)
        header, _ = outgoing(rule, steps["lookup"], jar, 2**31)
        self.assertEqual(header,
                         "SAMANPORTALSID=session-a; www_tourismbank_ir_analytic_key=analytics-a")
        self.assertNotIn("UNAPPROVED=", header)
        self.assertNotIn("ignored-", header)
