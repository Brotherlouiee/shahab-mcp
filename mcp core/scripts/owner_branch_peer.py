"""Offline branch fixture only. Compare to the independent Node wire vector."""
from pathlib import Path
import httpx

FORM = f"""<form name="content_search_form_210660">
<input type="text" style="display:none" name="formCSRFToken[content_search_form_210660]" value="">
<input type="hidden" name="formGenerateTime" value="{'F'*10}">
<input type="hidden" name="activeFormName" value="{'A'*26}">
<input type="hidden" name="32e883e0a7ffb7ac02c7d5071f345a4a_validations" value="{'V'*296}">
</form>"""
TABLE = """<div id="no-more-tables"><table><tr>
<th>ردیف</th><th>عنوان</th><th>نوع مرکز</th><th>استان/شهر</th><th>توضیحات</th><th>بارکد دوبعدی</th>
</tr>""" + "".join(
    f"<tr><td>{n}</td><td>مرکز {n:02}</td><td>نوع {n%3}</td><td>تهران {n}</td>"
    f"<td>شرح {n+10}</td><td>QR{n:04}</td></tr>" for n in range(1,21)) + "</table></div>"


def respond(req):
    if req.url.host!="fixture.invalid" or req.url.scheme!="https" or "cookie" in req.headers:
        raise ValueError("unexpected origin")
    if req.method=="GET" and req.url.path=="/fa/page/100550.html":
        text=FORM
    elif req.method=="GET" and req.url.path=="/fa/index.php" and req.headers["X-Requested-With"]=="XMLHttpRequest":
        text="T"*128
    elif req.method=="POST" and req.url.path=="/fa/page/100550.html":
        if req.content!=(Path(__file__).resolve().parents[1]/"tests_candidate/reference/catalogue.form").read_bytes():
            raise ValueError("unexpected wire")
        text=TABLE
    else:
        raise ValueError("unexpected route")
    return httpx.Response(200,headers={"content-type":"text/html; charset=utf-8"},content=text.encode())
