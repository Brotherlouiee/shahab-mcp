"""Approved synthetic reads. No target addresses or recorded session values."""
from pathlib import Path
import json
import unittest
from urllib.parse import parse_qsl, urlencode

import httpx
from shahab_mcp_core.read_fields import DEFAULT
from test_read_flow import exercise, search, FILTERS, SourceError
from r01_fixture import configure, binding

OBS = json.loads(Path(__file__).with_name("catalogue.json").read_text(encoding="utf8"))
HEADINGS = OBS["headers"]
SAMPLE = [(k,v if v is not None else "synthetic"+str(i)) for i,(k,v) in enumerate(OBS["names"])]
SAMPLE[53] = (SAMPLE[53][0],"N"*128)
FORM = OBS["form"]
STR = {"type":"string"}


def ordered(p, size=0):
    r=configure(p,"form","multi")
    p["version"]=4
    r.update(resources=DEFAULT|dict(fields=512,request=200000,bindings=256,cookies=64,steps=40,pages=50),
             paging=None,pages=1,max_request_bytes=180000)
    first,nonce,last=r["steps"]
    nonce["accept"]="text/html"
    last["bindings"]=[]
    last["mapping"]={k:k for k in FILTERS}
    props=dict.fromkeys(FILTERS,STR)
    specs=[]
    for i,(name,value) in enumerate(SAMPLE):
        if i in (50,51,52,53,54):
            source=dict(kind="plain_html",length=128) if i==53 else dict(kind="html",name=name,form=FORM,attr="value")
            key="f"+str(i)
            last["bindings"].append(binding("nonce" if i==53 else "form",source,key))
            props[key]=STR
            specs.append(dict(name=name,field=key))
        else:
            specs.append(dict(name=name,value=value))
    # Synthetic SDK filters are explicitly mapped to public fields for this fixture.
    for key,index in zip(FILTERS,(17,23,3,8,0)):
        specs[index]=dict(name=SAMPLE[index][0],field=key,lookup={FILTERS[key]:SAMPLE[index][1]})
    props["sort"]=dict(type="string",enum=["asc"])
    for i in range(size):
        specs.append(dict(name=f"آزمون[{i}]日本語",value="🌐"*60))
    schema=dict(type="object",properties=props,additionalProperties=False,required=list(props))
    last["codec"]=dict(kind="ordered",schema=schema,pairs=specs,charset="utf-8")
    r["result"]=dict(path=["table","results"],empty=False,
                     fields=dict(zip(HEADINGS,("id","title","name","city","text","code"))))
    return r


def respond(req):
    from r01_fixture import reply
    if req.url.path=="/form":
        controls="".join(f'<input name="{k}" value="{v}" type="hidden">' for k,v in SAMPLE[50:53])
        form=f'<form id="observe" name="{FORM}">{controls}</form>'
        name,value=SAMPLE[54]
        form+=f'<input form="observe" name="{name}" style="display:none" type="text" value="{value}">'
        return httpx.Response(200,headers=reply(req).headers,content=form.encode())
    if req.url.path=="/nonce":
        return httpx.Response(200,headers={"Content-Type":"text/html; charset=UTF-8",
                                           "Set-Cookie":"sid=rotated; Secure; Path=/"},content=b"N"*128)
    html='<div id="no-more-tables"><table id="results"><tr>'+''.join(f'<th>{k}</th>' for k in HEADINGS)+'</tr>'
    for i in range(20):
        html+='<tr>'+''.join(f'<td>{x}</td>' for x in [i+1,"نمونه","نوع","تهران","شرح","QR"])+'</tr>'
    return httpx.Response(200,headers={"Content-Type":"text/html"},content=(html+'</table></div>').encode())


class Unified(unittest.TestCase):
    def test_observed(self):
        for size in (0,150):
            with exercise(respond,kind="form",change=lambda p:ordered(p,size)) as (a,h,sent):
                result=search(a)
                self.assertEqual(result.status,"ok")
                self.assertEqual(len(result.data["items"]),20)
                self.assertEqual(result.data["items"][19]["id"],"20")
                self.assertEqual([x.method for x in sent],["GET","GET","POST"])
                body=sent[-1].content
                values=parse_qsl(body.decode("ascii"),keep_blank_values=True,strict_parsing=True)
                self.assertEqual(values[:57],SAMPLE)
                self.assertEqual((len(values),len(dict(values))),(57+size,56+size))
                self.assertEqual([v for k,v in values if k=="SearchBtn"],["synthetic55","synthetic56"])
                if size:
                    self.assertGreater(len(body),65536)
                else:
                    self.assertEqual(body,urlencode(SAMPLE).encode())
                self.assertNotIn("synthetic50",str(result))

    def test_denial(self):
        for mode in ("limit","token"):
            def change(p):
                r=ordered(p)
                if mode=="limit":
                    r["max_request_bytes"]=100
            def reject(req):
                if mode=="token" and req.url.path=="/nonce":
                    return httpx.Response(200,headers={"Content-Type":"text/html",
                        "Set-Cookie":"sid=rotated; Secure; Path=/"},content=b"<html>blocked</html>")
                return respond(req)
            with exercise(reject,kind="form",change=change) as (a,h,sent), self.assertRaises(SourceError):
                try:
                    search(a)
                finally:
                    self.assertEqual([r.method for r in sent],["GET","GET"])
