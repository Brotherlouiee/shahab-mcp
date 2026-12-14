"""Non-routable catalogue. Only the offline worker imports this transport."""
from urllib.parse import parse_qs

import httpx

from test_read_flow import FILTERS, TOKEN, SID
from test_read_codec import STRING, REPEAT

BASE = "https://alpha.example.test"
MEDIA = {"json": "application/json", "form": "text/html", "multipart": "application/xml",
         "xml": "text/plain", "soap11": "text/plain", "soap12": "text/plain"}
COOKIES = ["sid", "zone"]
FIELD = "meta[key]"
SECRETS = (TOKEN, SID, "header_nonce", "plain_nonce", "rotation_nonce", "zone_nonce")
FORM = """<form id="other"><input name="meta[key]" value="wrong"></form>
<form id="catalog"><input name="meta[key]" type="text" style="display:none" value="%s">
<input disabled name="meta[key]" value="wrong"><input type="hidden" name="blank" value="">
<input type="checkbox" name="flag" checked value="yes"><input type="checkbox" name="flag" value="no">
<select name="region" multiple><option selected value="east">شرق</option>
<option selected value="west">غرب</option></select><textarea name="note">آزمایشی</textarea>
<button type="submit" name="button" value="find">Go</button></form>""" % TOKEN


def binding(origin, source, field, target="body", schema=STRING):
    return dict(to=target, name=field, source=source, ttl=90, schema=schema, optional=False, **{"from": origin})


def control(name, attr="value"):
    return dict(kind="html", form="catalog", name=name, attr=attr)


def configure(policy, kind="json", mode="multi", response_kind=None):
    policy["version"] = 3
    r = policy["reads"][0]
    codec, mapping, url = (r.pop(k) for k in ("codec", "mapping", "url"))
    for k in ("form", "csrf", "cookie", "accept"):
        del r[k]
    props = codec["schema"]["properties"]
    response_kind = response_kind or kind
    fmt = MEDIA[response_kind]
    steps = []
    r.update(steps=steps, cookies={}, ttl=120, pairs=[dict(parent="province", child="city", allowed=[["P","C"]])])
    def step(name, method, url, accept, codec=None, mapping=None, send=None, issued=None):
        value = dict(id=name, method=method, url=url, accept=accept, codec=codec, mapping=mapping or {},
                     headers={"Origin": BASE, "X-Requested-With": "XMLHttpRequest", "Referer": BASE+"/form"},
                     bindings=[], send=send or [], set=issued or [])
        steps.append(value)
        return value
    if mode == "consecutive":
        from copy import deepcopy
        step("prepare", "POST", BASE+"/prepare", "application/json", deepcopy(codec), mapping)
    if mode in ("multi", "form"):
        r["cookies"] = dict.fromkeys(COOKIES, "/")
        step("form", "GET", BASE+"/form", "text/html", issued=COOKIES)
        if mode == "multi":
            step("nonce", "GET", BASE+"/nonce", "text/plain", send=COOKIES, issued=["sid"])
    final = step("search", "POST", url, fmt, codec, mapping, send=list(r["cookies"]))
    if mode in ("multi", "form"):
        token = FIELD if kind in ("form","multipart") else "meta"
        final["bindings"] = [binding("form", control(FIELD), token),
            binding("form", dict(kind="header",name="X-CSRF-Token"), "X-CSRF-Token", "header"),
            binding("form", dict(kind="cookie",name="zone"), "zone")]
        props.update({token: STRING, "zone": STRING})
        if mode == "multi":
            final["bindings"].append(binding("nonce", dict(kind="text"), "nonce"))
            props["nonce"] = STRING
        if kind == "form":
            for key, name, attr, spec in [("areas[]","region","value",REPEAT),("labels","region","label",REPEAT),
                     ("blank","blank","value",STRING),("note","note","value",STRING),
                     ("button","button","submit",STRING),("flag","flag","value",STRING)]:
                props[key] = spec
                final["bindings"].append(binding("form",control(name,attr),key,schema=spec))
    if mode == "consecutive":
        props["nonce"] = STRING
        final["bindings"].append(binding("prepare",dict(kind="json",path=["key"]), "nonce"))
    path, fields = {
        "application/json": (["data","فهرست"], {"کد":"code"}),
        "text/html": (["section","cards"], {"عنوان":"name"}),
        "application/xml": (["{urn:x}catalog","{urn:x}rows","{urn:x}entry"], {"{urn:x}نام":"title"}),
        "text/plain": ([], {"text":"text"})}[fmt]
    r["result"] = dict(path=path,fields=fields,empty=True)
    if mode == "multi" and response_kind in ("json", "form", "multipart"):
        paging, source = {"json":("cursor",dict(kind="json",path=["next"])),
                          "form":("page",dict(kind="header",name="X-Next-Page")),
                          "multipart":("offset",dict(kind="xml",path=["{urn:x}next"]))}[response_kind]
        props["position"] = STRING
        r.update(pages=2,paging=dict(kind=paging,field="position",source=source))
    return r


def reply(req, page=None):
    assert req.url.host == "alpha.example.test" and req.headers["Origin"] == BASE
    assert req.headers["X-Requested-With"] == "XMLHttpRequest" and req.headers["Referer"] == BASE+"/form"
    if req.url.path == "/form":
        return httpx.Response(200,headers=[("Content-Type","text/html"),("X-CSRF-Token","header_nonce"),
            ("Set-Cookie","sid="+SID+"; Secure; Path=/"),("Set-Cookie","zone=zone_nonce; Secure; Path=/")],
            content=FORM.encode())
    if req.url.path == "/nonce":
        assert SID in req.headers["cookie"]
        return httpx.Response(200,text="plain_nonce",headers={"Set-Cookie":"sid=rotation_nonce; Secure; Path=/"})
    if req.url.path == "/prepare":
        return httpx.Response(200,json={"key":"plain_nonce"})
    if "cookie" in req.headers:
        assert TOKEN.encode() in req.content and b"zone_nonce" in req.content
        assert req.headers["X-CSRF-Token"] == "header_nonce"
        if b"plain_nonce" in req.content:
            assert req.headers["cookie"] == "sid=rotation_nonce; zone=zone_nonce"
    if req.headers["accept"] == "application/json":
        second = page == 2 or b"cursor_nonce" in req.content
        return httpx.Response(200,json={"data":{"فهرست":[{"کد":"02" if second else "01","private":TOKEN}]},
                                      "next":None if second or "cookie" not in req.headers else "cursor_nonce"})
    if req.headers["accept"] == "text/html":
        values = parse_qs(req.content.decode(),keep_blank_values=True) if req.headers["content-type"] == "application/x-www-form-urlencoded" else {}
        if values and "cookie" in req.headers:
            assert values["areas[]"] == ["east","west"] and values["labels"] == ["شرق","غرب"]
            assert values["blank"] == [""] and values["note"] == ["آزمایشی"] and values["flag"] == ["yes"]
        second = page == 2 or values.get("position") == ["2"]
        headers = {"Content-Type":"text/html"}
        if not second and ("position" in values or page==1 and "cookie" in req.headers):
            headers["X-Next-Page"] = "2"
        return httpx.Response(200,headers=headers,content=(
            '<section id="cards"><div data-row><span data-field="عنوان">'+
            ("دوم" if second else "اول")+'</span></div></section>').encode())
    if req.headers["accept"] == "application/xml":
        second = page == 2 or b'name="position"\r\n\r\n1' in req.content
        body = '<catalog xmlns="urn:x"><rows><entry><نام>'+("ب" if second else "الف")+'</نام></entry></rows>'
        return httpx.Response(200,headers={"Content-Type":"application/xml"},
                              content=(body+"<next>"+("" if second else "1")+"</next></catalog>").encode())
    return httpx.Response(200,text="عمومی")
