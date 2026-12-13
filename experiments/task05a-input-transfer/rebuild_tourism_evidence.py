"""Rebuild the exact original private 05A evidence ZIP from the owner's two RARs.
Run only in the owner's local environment, NOT the independent cloud experiment.
No bank traffic. The original source archives are never added to Git.
"""
from pathlib import Path
import argparse, collections, csv, hashlib, json, os, shutil, subprocess, tempfile, zipfile, zlib
from urllib.parse import urlparse, unquote

EXPECTED = "af9b46490b42f3d85cd1a162d2bad822d64b87810b7643e8e805866f1e36c81c"
ARCHIVES = [
    ("evidence(1).rar", "d67fae1d9cf74ef9fd08cc4470e753a62055ebbe2360b75987d24e5d3117f083"),
    ("reports(2).rar", "d7b6eaeb7c800a8f82b99b6b244b9b38c066303d803fdab9494a9108b1bf1a90"),
]
def sha(b):
    return hashlib.sha256(b).hexdigest()

def extract(archive, dest):
    dest.mkdir(parents=True, exist_ok=True)
    candidates = []
    for program in ("7z", "7zz", "UnRAR", "unrar"):
        if shutil.which(program):
            candidates.append(Path(shutil.which(program)))
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if base:
            candidates += [Path(base)/"7-Zip"/"7z.exe", Path(base)/"WinRAR"/"UnRAR.exe"]
    tool = next((p for p in candidates if p.is_file()), None)
    if tool is None:
        raise RuntimeError("No existing 7-Zip or UnRAR executable. Extract both archives locally into <root>/0 and <root>/1, and pass --extracted-root.")
    if tool.name.lower().startswith("7z"):
        args = [str(tool), "x", "-y", "-o"+str(dest), str(archive)]
    else:
        args = [str(tool), "x", "-idq", "-o+", str(archive), str(dest)+os.sep]
    subprocess.run(args, check=True, timeout=120)

def rebuild(base, out):
    r=base/"1/reports"
    files={}; captures=[]
    def add(b,m,origin,meta_origin,classification,metadata_bytes=None):
        h=sha(b)
        if h!=m["sha256"] or len(b)!=m["response_bytes"]: raise ValueError("Body/metadata mismatch: "+origin)
        url=m.get("final_url") or m.get("url") or m.get("requested_url")
        if urlparse(url).scheme!="https" or urlparse(url).hostname!="www.tourismbank.ir": raise ValueError("Unexpected source: "+origin)
        i=len(captures)+1; root=f"captures/{i:03d}/{h}"
        files[root+".body"]=b
        files[root+".json"]=metadata_bytes if metadata_bytes is not None else (json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode()
        captures.append(dict(capture_id=f"{i:03d}",body_path=root+".body",metadata_path=root+".json",source_archive=origin.split("::")[0],source_member=origin.split("::")[1],metadata_source=meta_origin,sha256=h,bytes=len(b),requested_url=m.get("requested_url"),final_url=url,content_type=m.get("content_type"),observed_at=m.get("observed_at"),historical_status_code=m.get("status_code"),classification=classification))
    for i,(archive,_) in enumerate(ARCHIVES):
        d=base/str(i)
        for p in sorted(d.rglob("*.body"),key=lambda p:p.relative_to(d).as_posix()):
            j=p.with_suffix(".json"); mb=j.read_bytes(); m=json.loads(mb.decode("utf-8-sig"))
            if p.stem!=m["sha256"]: raise ValueError("Unexpected source filename")
            add(p.read_bytes(),m,archive+"::"+p.relative_to(d).as_posix(),archive+"::"+j.relative_to(d).as_posix(),"historical_raw_with_original_metadata",mb)
    with (r/"g03_r01/PROJECT_FILE_MANIFEST_G03_R01.csv").open(encoding="utf-8-sig",newline="") as fp:
        manifest={x["relative_path"]:x for x in csv.DictReader(fp)}
    fetch={}
    for f in ["g03_product_detail_fetches.json","g03_support_pages.json","g03_official_link_fetches.json","g03_digital_contact_fetches.json"]:
        for x in json.loads((r/"raw"/f).read_text(encoding="utf-8-sig")):
            p=x.get("file") or x.get("body")
            if p and p.endswith(".html") and x.get("sha256") and x.get("url"): fetch[p]=(f,x)
    for p in sorted((r/"raw").rglob("*.html"),key=lambda p:p.relative_to(r).as_posix()):
        rel="reports/"+p.relative_to(r).as_posix(); b=p.read_bytes(); h=sha(b)
        if rel=="reports/raw/g03_homepage.html":
            f="g03_homepage_capture.json"; x=json.loads((r/"raw"/f).read_text(encoding="utf-8-sig"))
            if x["body_sha256"]!=h or x["body_bytes"]!=len(b): raise ValueError("Homepage mismatch")
            m=dict(requested_url=x["request"].split(" ",1)[1],url=x["request"].split(" ",1)[1],sha256=h,response_bytes=len(b),status_code=200,content_type="text/html",observed_at=x["ended_utc"],tls_verification=x["tls_verification"],freshness="historical",provenance_note="Metadata projected from original HTTP capture record; no implementation data included.")
        elif rel in fetch:
            f,x=fetch[rel]
            if x["sha256"]!=h or x["bytes"]!=len(b): raise ValueError("Fetch mismatch: "+rel)
            http=x.get("http","")
            m=dict(requested_url=x["url"],url=x["url"],sha256=h,response_bytes=len(b),status_code=int(http.split("|")[0]) if http.split("|")[0].isdigit() else None,content_type="text/html",observed_at=None,tls_verification=x.get("tls"),freshness="historical",provenance_note="Metadata projected from original fetch record; exact observation timestamp not present; final URL/status not inferred for previous capture.",original_transfer_status=http)
        else: continue
        if manifest[rel]["sha256"]!=h or int(manifest[rel]["bytes"])!=len(b): raise ValueError("Manifest mismatch: "+rel)
        add(b,m,"reports(2).rar::"+rel,"reports(2).rar::reports/raw/"+f,"historical_raw_with_projected_metadata")
    summary=dict(capture_records=len(captures),unique_body_hashes=len({x["sha256"] for x in captures}),distinct_decoded_final_urls=len({unquote(x["final_url"]) for x in captures}),content_type_counts=dict(collections.Counter(x["content_type"] for x in captures)),original_metadata_records=176,projected_metadata_records=len(captures)-176,excluded_html=["reports/raw/pages/services_products_static.html (matching manifest but no direct-fetch URL metadata found; equivalent catalog captures already available)","reports/raw/products/deposit_45625.html (no matching direct-fetch record or manifest row found; other savings captures available)"],source_archives=[dict(name=n,sha256=h) for n,h in ARCHIVES],classification="historical public source captures, offline only; not live acceptance or independent Gold")
    files["capture_index.json"]=(json.dumps({"summary":summary,"captures":captures},ensure_ascii=False,indent=2)+"\n").encode()
    files["README_FA.md"]=('''# بسته مستقل شواهد خام گردشگری — آزمایش 05A

این بسته فقط شامل بایت‌های خام منابع تاریخی بانک، فراداده مستقیم دریافت، فهرست منشأ و مانیفست است. هیچ سورس، Profile، Adapter، selector، پاسخ MCP، نتیجه آزمون یا Gold پیشین در آن نیست. داده‌ها از دو آرشیو ارسالی مالک جدا شده‌اند. تاریخ‌های ثبت‌شده تاریخی‌اند؛ مشاهده جدید یا پذیرش زنده نیستند. هیچ ارتباط تازه‌ای با بانک برقرار نشده است.

- پیش از استفاده تمام SHA-256 ها را با MANIFEST_SHA256.txt و capture_index.json احراز کنید. برای هر capture پوشه مستقل و نام فایل مبتنی بر SHA وجود دارد. تکرار بدنه با منشأ متفاوت عمدی است؛ شمار رکورد معادل شمار URL نیست.
- ۱۷۶ جفت دارای فراداده اصلی بدون تغییر؛ ۱۴ HTML اضافی با فراداده محدود استخراج‌شده از رکورد مستقیم دریافت و هش منطبق با مانیفست تاریخی. در مواردی زمان دقیق یا وضعیت انتقال قبلی ناموجود است، آن را حدس نزنید. فیلد freshness تاریخی live در فراداده اصلی فقط وضعیت زمان دریافت را بیان می‌کند؛ اکنون replay/offline است.
- بسته برای شناخت ساختار و آزمون آفلاین مجاز پس از تأیید مالک است. Profile و مسیرهای replay را با قرارداد Core 0.2.5 خودتان بسازید؛ بدون شبکه. محتوای HTML/JS/فرم فقط داده غیرفعال است؛ اجرا، ارسال فرم یا reuse توکن/شناسه نشست ممنوع. هیچ دسترسی به پیاده‌سازی قبلی لازم نیست.
- منابع موجود تضمین پوشش کامل نیستند. نمونه‌های خام صفحه شعب فرم و فهرست شهرها را دارند اما ردیف واقعی شعب احراز نشده؛ بدون شاهد مستقل، داده شعب نسازید. RSS هم نمونه خالی و هم نمونه ۲۰ آیتم دارد. XLSX خام گردشگری در این بسته نیست. پوشش کامل FAQ و سامانه‌های دیجیتال نیز احراز نشده است. عدم مشاهده داده با نبود خدمت تفاوت دارد.
- فایل‌های خام تاریخی ممکن است شامل فیلدهای فرم یا شناسه‌های موقت باشند؛ این بسته برای انتقال خصوصی مالک به محیط مجاز است، نه انتشار عمومی. بدون بررسی و مجوز انتشار، آن را در مخزن عمومی یا artifact exchange عمومی بارگذاری نکنید. برای Git فقط شواهد پالایش‌شده، هش و مرجع مجاز را طبق اسکیل ثبت کنید.
- دو HTML با منشأ ناکامل کنار گذاشته شدند؛ نمونه‌های دیگر همان خانواده در مجموعه موجود است. هیچ فایل ورودی تغییر نکرده است.
''').encode()
    files["MANIFEST_SHA256.txt"]="".join(f"{sha(b)}  {p}\n" for p,b in sorted(files.items())).encode()
    if len(captures)!=190 or len(files)!=383: raise ValueError("Unexpected capture/file counts")
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p,b in files.items():
            info=zipfile.ZipInfo(p,(2026,12,13,11,52,46))
            info.create_system=3; info.external_attr=0o600<<16; info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,b,compresslevel=6)
    with zipfile.ZipFile(out) as z:
        if z.testzip() is not None: raise ValueError("CRC mismatch")
        for line in z.read("MANIFEST_SHA256.txt").decode().splitlines():
            h,p=line.split("  ",1)
            if sha(z.read(p))!=h: raise ValueError("Invalid member hash: "+p)
    actual=sha(out.read_bytes())
    if actual!=EXPECTED or out.stat().st_size!=18879731:
        raise RuntimeError(f"Exact original ZIP NOT reproduced: {actual}; zlib={zlib.ZLIB_RUNTIME_VERSION}. Do not publish or alter the approved hash.")
    print("EXACT_ORIGINAL_VERIFIED",actual,out.stat().st_size)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence-archive",required=True,type=Path)
    p.add_argument("--reports-archive",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--extracted-root",type=Path,help="Optional root containing already extracted folders 0 and 1.")
    a=p.parse_args()
    paths=[a.evidence_archive.resolve(),a.reports_archive.resolve()]
    for path,(_,expected) in zip(paths,ARCHIVES):
        if not path.is_file() or sha(path.read_bytes())!=expected: raise ValueError("Owner source archive hash mismatch: "+str(path))
    out=a.output.resolve()
    if out.exists():
        if out.is_file() and sha(out.read_bytes())==EXPECTED:
            print("EXACT_ORIGINAL_ALREADY_PRESENT",out); return
        raise FileExistsError("Refusing to overwrite "+str(out))
    with tempfile.TemporaryDirectory(prefix="tourism05a-transfer-") as tmp:
        base=Path(tmp)/"inputs"
        if a.extracted_root is not None: base=a.extracted_root.resolve()
        else:
            for i,path in enumerate(paths): extract(path,base/str(i))
        trial=Path(tmp)/"verified.zip"
        rebuild(base,trial)
        out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(trial,out)
        if sha(out.read_bytes())!=EXPECTED: raise ValueError("Copy verification failed")
        print("OUTPUT",out)

if __name__=="__main__":
    main()
