from __future__ import annotations
import json
from pathlib import Path
from bs4 import BeautifulSoup
from saman_mcp.service_catalog import parse_service_index_cards
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/"reports"/"v4_service_family_live_acceptance.json"
data=json.loads(REPORT.read_text(encoding="utf-8"))
for family in data["families"]:
    aggregate={}; indexes=[]
    for source in family.get("source_pages",[]):
        body_path=ROOT/"evidence"/"raw"/(source["sha256"]+".body")
        raw=body_path.read_bytes()
        if __import__("hashlib").sha256(raw).hexdigest()!=source["sha256"]:
            raise RuntimeError("source body hash mismatch: "+str(source["url"]))
        soup=BeautifulSoup(raw,"html.parser")
        page_title=soup.title.get_text(" ",strip=True) if soup.title else None
        cards=parse_service_index_cards(raw,source_url=source["url"],observed_at=source["observed_at"])
        indexes.append({"url":source["url"],"official_page_title":page_title,"sha256":source["sha256"],
                        "observed_at":source["observed_at"],"response_bytes":source.get("response_bytes"),
                        "parsed_cards":len(cards)})
        for card in cards:
            entry=aggregate.get(card["service_id"])
            if entry is None:
                aggregate[card["service_id"]]={**card,"family_ids":[card["family_id"]],"source_relations":[card["source_family_id"]]}
            else:
                if card["family_id"] not in entry["family_ids"]:entry["family_ids"].append(card["family_id"])
                if card["source_family_id"] not in entry["source_relations"]:entry["source_relations"].append(card["source_family_id"])
    rows=[item for item in aggregate.values() if family["family_id"] in item["family_ids"]]
    family["official_indexes"]=indexes
    family["index_count"]=len(indexes)
    family["observed_cards"]= [{"service_id":row["service_id"],"title":row["title"],"service_type":row["service_type"],
                               "family_ids":row["family_ids"],"source_family_ids":row["source_relations"],
                               "source_url":row["source_url"],"source_index_url":row["source_index_url"]} for row in rows]
    family["standalone_service_count"]=sum(row["service_type"]=="official_service_page" for row in rows)
    family["nested_index_count"]=sum(row["service_type"]=="official_index" for row in rows)
    family["parsed_service_count_matches_mcp"]=len(rows)==family.get("service_count")
    detail=family.get("representative_detail",{})
    if not rows:
        family["status"]="PARTIAL"
        family["status_reason"]="official index was fetched but this card parser observed no service candidates; inspect the page structure before concluding the family has no offerings"
    elif family["standalone_service_count"]==0:
        family["status"]="PASS_WITH_SOURCE_LIMITATION"
        family["status_reason"]="the observed entries are nested official indexes, not standalone product pages"
    elif detail.get("identity_match") and detail.get("structured_fields"):
        family["status"]="PASS_WITH_SOURCE_LIMITATION" if detail.get("detail_status")=="partial" else "PASS"
        family["status_reason"]="a real standalone service page was read and structured fields matched its registered identity; unobserved published fields remain partial"
    else:
        family["status"]="PARTIAL"
        family["status_reason"]="standalone service pages were listed, but the detail parser returned only generic page text or did not expose structured family fields"
data["summary"]["pass_or_source_limited"]=sum(x["status"] in {"PASS","PASS_WITH_SOURCE_LIMITATION"} for x in data["families"])
data["summary"]["partial_or_blocked"]=sum(x["status"] in {"PARTIAL","BLOCKED_OR_ERROR"} for x in data["families"])
data["summary"]["standalone_service_pages"]=sum(x["standalone_service_count"] for x in data["families"])
data["summary"]["nested_official_indexes"]=sum(x["nested_index_count"] for x in data["families"])
data["summary"]["families_with_structured_detail"]=sum(bool(x.get("representative_detail",{}).get("structured_fields")) for x in data["families"])
REPORT.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(data["summary"],ensure_ascii=False))
print(json.dumps([{k:x.get(k) for k in ("family_id","official_indexes","service_count","standalone_service_count","nested_index_count","status","status_reason")} for x in data["families"]],ensure_ascii=False))