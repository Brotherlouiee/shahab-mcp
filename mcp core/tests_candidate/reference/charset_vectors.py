"""Offline generator using glibc iconv. Does not import the candidate."""
import json
import subprocess

vectors = {}
def add(name, text, codec=None):
    raw = subprocess.run(["iconv", "-f", "UTF-8", "-t", codec or name],
                         input=text.encode(), check=True, capture_output=True).stdout
    vectors[name] = dict(hex=raw.hex(), text=text, reference=codec or name)

add("ascii","A\n~")
for number,text in enumerate(["Ł","Ж","€","Ω","ğ","א","پ","Ā","đ"]):
    add(f"cp{1250+number}",text)
for number, text in {1:"é",2:"Ł",3:"Ħ",4:"Ā",5:"Я",6:"ع",7:"Ω",8:"א",9:"ğ",
                     10:"Ŋ",11:"ก",13:"Ā",14:"Ŵ",15:"€",16:"Ș"}.items():
    add(f"iso8859-{number}",text)
for name in ("big5","gb18030","gbk"):
    add(name,"漢")
add("euc_kr","한","EUC-KR")
for name in ("shift_jis","euc_jp","shift_jis_2004","euc_jis_2004","shift_jisx0213","euc_jisx0213"):
    codec = ("SHIFT_JIS" if name.startswith("shift") else "EUC-JP")
    if name.endswith(("2004","0213")):
        codec = "SHIFT_JISX0213" if name.startswith("shift") else "EUC-JISX0213"
    add(name,"水",codec)
for name in ("utf-8","utf-7","utf-16","utf-32","utf-16-le","utf-16-be","utf-32-le","utf-32-be"):
    add(name,"آب\u200f水e\u0301🌐",name.replace("-le","LE").replace("-be","BE"))
vectors["utf-8-sig"] = dict(vectors["utf-8"],hex="efbbbf"+vectors["utf-8"]["hex"],reference="UTF-8 + BOM")
print(json.dumps(vectors, ensure_ascii=False, indent=2))
