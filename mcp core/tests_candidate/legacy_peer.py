"""Compare actual POST bytes to the independent SDK, never to Core output."""
from pathlib import Path
import httpx

VECTORS = {name: bytes.fromhex(data) for name, data in
           (line.split() for line in (Path(__file__).parent/"reference/legacy.hex").read_text().splitlines())}
MEDIA = {"amf0":"application/x-amf", "amf3":"application/x-amf",
         "hessian1":"application/x-hessian", "burlap":"text/xml"}


def respond(kind, request, result="reply"):
    if (request.method != "POST" or request.url.path != "/search" or
            request.content != VECTORS[kind+".call"] or
            request.headers["content-type"] != MEDIA[kind]):
        raise AssertionError("SDK call mismatch")
    return httpx.Response(200, headers={"Content-Type": MEDIA[kind]}, content=VECTORS[kind+"."+result])
