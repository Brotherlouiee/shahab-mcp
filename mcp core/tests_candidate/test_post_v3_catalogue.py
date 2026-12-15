"""G02/G03. Synthetic example only. No inferred values for actual redactions."""
from pathlib import Path
import unittest
from urllib.parse import parse_qsl

import httpx
from r01_fixture import reply
from test_unified import ordered
from test_read_flow import exercise, search, SourceError

GOLD = (Path(__file__).parent/"reference/catalogue.form").read_bytes()
FORM = f"""<form name="content_search_form_210660">
<input type="hidden" name="formCSRFToken[content_search_form_210660]" value="">
<input type="hidden" name="formGenerateTime" value="{'F'*10}">
<input type="hidden" name="activeFormName" value="{'A'*26}">
<input type="text" style="display:none" name="32e883e0a7ffb7ac02c7d5071f345a4a_validations" value="{'V'*296}">
</form>"""
TABLE = """<table><tr><td>ignore</td></tr></table><div id="no-more-tables"><table><thead><tr>
<th>ردیف</th><th>عنوان</th><th>نوع مرکز</th><th>استان/شهر</th><th>توضیحات</th><th>بارکد دوبعدی</th>
</tr></thead><tbody>""" + "".join(
    f"<tr><td>{n}</td><td>مرکز {n:02}</td><td>نوع {n%3}</td><td>تهران {n}</td>"
    f"<td>شرح {n+10}</td><td>QR{n:04}</td></tr>" for n in range(1,21)) + "</tbody></table></div>"


def plan(p):
    rule = ordered(p)
    pairs = rule["steps"][-1]["codec"]["pairs"]
    for i,value in ((47,""),(55,"FST01"),(56,"SND02")):
        pairs[i]["value"] = value
    rule["result"].update(path=["table","div#no-more-tables > table"],selector="css",unique=["id"])
    return rule


class Catalogue(unittest.TestCase):
    def test_all_fields(self):
        expected = [dict(id=str(i),title="مرکز "+str(i).zfill(2),name="نوع "+str(i%3),
                         city="تهران "+str(i),text="شرح "+str(10+i),code="QR"+str(i).zfill(4))
                    for i in range(1,21)]
        for mode in ("ok","header","selector","duplicate","missing","short-token"):
            def respond(req):
                if req.url.path=="/form":
                    form = FORM.replace("formGenerateTime","removed") if mode=="missing" else FORM
                    return httpx.Response(200,headers=reply(req).headers,content=form.encode())
                if req.url.path=="/nonce":
                    return httpx.Response(200,headers={"Content-Type":"text/html; charset=UTF-8",
                        "Set-Cookie":"sid=rotated; Secure; Path=/"}, content=b"T"*(127 if mode=="short-token" else 128))
                self.assertEqual(req.content,GOLD)
                pairs = parse_qsl(req.content.decode(),keep_blank_values=True,strict_parsing=True)
                self.assertEqual((len(pairs),len(set(k for k,v in pairs))),(57,56))
                self.assertEqual((pairs[47][1],pairs[50][1]),("",""))
                self.assertEqual(pairs[-2:],[("SearchBtn","FST01"),("SearchBtn","SND02")])
                table = TABLE
                if mode=="header":
                    table=table.replace("توضیحات","other")
                if mode=="selector":
                    table=table.replace("no-more-tables","other")
                if mode=="duplicate":
                    table=table.replace("<td>2</td>","<td>1</td>")
                return httpx.Response(200,headers={"Content-Type":"text/html"},content=table.encode())
            with self.subTest(mode=mode),exercise(respond,kind="form",change=plan) as (app,h,sent):
                if mode=="ok":
                    result=search(app)
                    self.assertEqual(result.status,"ok")
                    self.assertEqual(result.data["items"],expected)
                    self.assertEqual([r.method for r in sent],["GET","GET","POST"])
                    self.assertNotIn("V"*296,str(result))
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                    self.assertEqual(len(sent),{"missing":1,"short-token":2}.get(mode,3))
                self.assertEqual(h.reserved,0)
