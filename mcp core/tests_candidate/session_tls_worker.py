"""Only the integration suite starts this isolated MCP process."""
import hashlib
import json
import logging
from pathlib import Path
import socket
import ssl
import sys

logging.getLogger("httpx").setLevel(logging.WARNING)
scripts, mailbox, profile, pins, ca, port = sys.argv[1:]
peer = ("127.0.0.1", int(port))
lookup = socket.getaddrinfo


def resolve(host, service, *args, **kwargs):
    if (host, service) != ("branches.fixture.invalid", 443):
        raise PermissionError("fixture origin")
    return lookup(*peer, *args, **kwargs)


def offline(event, args):
    if event == "socket.connect":
        if args[1] == peer:
            return
        if args[1][0] in ("127.0.0.1","::1") and sys._getframe(1).f_code is socket._fallback_socketpair.__code__:
            return
        raise PermissionError("fixture peer")
    if event == "socket.sendto" or event == "socket.getaddrinfo" and args[:2] != peer:
        raise PermissionError("offline")


sys.addaudithook(offline)
socket.getaddrinfo = resolve
for path, pin in json.loads(pins).items():
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != pin:
        raise ValueError("fixture integrity")
sys.path.insert(0,scripts)
import httpx
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.server import run_stdio
from shahab_mcp_core.source import SourceClient, SourceError
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.models import response
from test_host_authority import Provider
from run_post_candidate import selection

provider = Provider(mailbox)
loaded = load_profile(profile)
rule = json.loads((Path(profile).parent/"policy.json").read_bytes())["reads"][0]


class Sample(GenericBankAdapter):
    def call(self, tool_name, arguments):
        if tool_name != rule["operation"] or tool_name not in self.tool_names:
            return response("blocked")
        spec, = [x for x in self.tool_specs if x.name == tool_name]
        defaults = {k:v for k,_,v,_ in spec.fields if v is not ...}
        if defaults | arguments != defaults | selection(rule):
            return response("blocked")
        try:
            return self._read_contract(tool_name,rule["filters"],limit=arguments.get("limit",1024))
        except SourceError as exc:
            return response("blocked",error={"code":exc.code,"message":"read rejected","diagnostic_json":json.dumps(getattr(exc,"diagnostic",{}))})


transport = httpx.HTTPTransport(verify=ssl.create_default_context(cafile=ca),trust_env=False)
source = SourceClient(loaded,transport=transport)
run_stdio(loaded,adapter=Sample(loaded,client=source,authorization_provider=provider),authorization_provider=provider)
