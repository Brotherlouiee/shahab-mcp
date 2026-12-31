from __future__ import annotations
import json
import os
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4
from typing import Any
from urllib.parse import urlsplit
from .banking import RELATION_TYPES, category_identifier
from .parsers import entity_id
from .profile import LoadedProfile, LoadedSiteProfile

_REGISTRY_LOCK_GUARD = RLock()
_REGISTRY_LOCKS: dict[str,RLock] = {}


def _shared_registry_lock(path: Path) -> RLock:
    key=str(path.resolve())
    with _REGISTRY_LOCK_GUARD:
        return _REGISTRY_LOCKS.setdefault(key,RLock())


class StateError(RuntimeError): pass

class AtomicJsonState:
    """Shared atomic JSON persistence primitive for public metadata registries."""
    def __init__(self, path: str | Path):
        self.path=Path(path);self.lock=_shared_registry_lock(self.path)

    def read(self) -> dict[str, Any] | None:
        with self.lock:
            if not self.path.exists(): return None
            try: payload=json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError,ValueError) as exc: raise StateError("registry_unreadable") from exc
            if not isinstance(payload,dict): raise StateError("registry_shape_invalid")
            return payload

    def write(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload,dict): raise StateError("registry_shape_invalid")
        try: encoded=json.dumps(payload,ensure_ascii=False,sort_keys=True,indent=2)+"\n"
        except (TypeError,ValueError) as exc: raise StateError("registry_shape_invalid") from exc
        with self.lock:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            tmp=self.path.parent/(self.path.name+"."+uuid4().hex+".tmp")
            tmp.write_text(encoded,encoding="utf-8")
            os.replace(tmp,self.path)

class PublicRegistry:
    """Metadata-only registry; each bank or transient public site has its own namespace."""
    BUCKETS=("pages","categories","services","documents","feeds","external_references","systems")
    VERSION=2
    def __init__(self, profile: LoadedProfile | LoadedSiteProfile):
        self.profile=profile
        self.bank_id=profile.profile.site_id if isinstance(profile, LoadedSiteProfile) else profile.profile.bank_id
        self.root=profile.resolve_project_path(profile.profile.runtime.state_dir)
        self.path=self.root/"public-catalog.json"; self.store=AtomicJsonState(self.path); self.lock=self.store.lock
        self._loaded_mtime_ns=None
        self.data={"version":self.VERSION,"bank_id":self.bank_id,"updated_at":None,
                   **{k:{} for k in self.BUCKETS},"relations":{}}
        if self.path.exists():self._load()

    def _load(self, payload: dict[str, Any] | None = None):
        if payload is None:
            payload=self.store.read()
        if payload is None: raise StateError("registry_unreadable")
        version=payload.get("version")
        if version not in {1,self.VERSION} or payload.get("bank_id")!=self.bank_id:
            raise StateError("registry_identity_mismatch")
        for bucket in self.BUCKETS:
            rows=payload.get(bucket,{})
            if not isinstance(rows,dict):raise StateError("registry_shape_invalid")
            self.data[bucket]=rows
        relations=payload.get("relations",{})
        if not isinstance(relations,dict):raise StateError("registry_shape_invalid")
        self.data["relations"]=relations
        self.data["version"]=self.VERSION
        self.data["updated_at"]=payload.get("updated_at")
        try:self._loaded_mtime_ns=self.path.stat().st_mtime_ns
        except OSError:self._loaded_mtime_ns=None
        for bucket,kind,field in (("pages","page","page_id"),("categories","category","category_id"),("services","service","service_id"),("documents","document","document_id"),("feeds","feed","feed_id"),("external_references","external","reference_id"),("systems","system","system_id")):
            for key,row in self.data[bucket].items():
                if not isinstance(row,dict): raise StateError("registry_record_shape_invalid")
                url=row.get("url")
                semantic_key=row.get("category_key") if bucket=="categories" else None
                expected=category_identifier(self.bank_id,semantic_key) if semantic_key else entity_id(self.bank_id,kind,url or "")
                if not url or key!=row.get(field) or key!=expected:
                    raise StateError("registry_record_identity_invalid")
                if bucket=="categories" and not semantic_key:
                    # Preserve legacy URL IDs without inventing a semantic key.
                    row.setdefault("identity_status","legacy_semantic_key_unresolved")
        for key,row in self.data["relations"].items():
            if not isinstance(row,dict) or key!=row.get("relation_id") or key!=self._relation_id(
                    row.get("relation_type"),row.get("source_id"),row.get("target_id")):
                raise StateError("registry_relation_identity_invalid")
            self._validate_relation_record(row, verify_endpoints=True)

    def put(self,bucket: str,kind: str,url: str,row: dict[str,Any],id_field: str,*,identity_key: str|None=None,observation_only: bool=False) -> dict:
        if bucket not in self.BUCKETS:raise StateError("registry_bucket_invalid")
        if not isinstance(url,str) or not url:raise StateError("registry_url_invalid")
        if identity_key is not None and (bucket!="categories" or kind!="category"):
            raise StateError("registry_identity_key_not_supported")
        identifier=category_identifier(self.bank_id,identity_key) if identity_key is not None else entity_id(self.bank_id,kind,url)
        clean={k:v for k,v in row.items() if k not in {"body","raw_body","cookies","authorization","secret"}}
        if "search_content" in clean:
            clean.setdefault("search_index_version", 2)
        clean["url"]=url;clean[id_field]=identifier;clean["bank_id"]=self.bank_id
        if identity_key is not None:clean["category_key"]=identity_key
        if observation_only and (bucket != "pages" or kind != "page"
                or clean.get("evidence_status") not in {"observed_link", "observed_asset", "observed_api_candidate"}):
            raise StateError("registry_observation_kind_invalid")
        with self.lock:
            self._refresh_if_changed()
            if observation_only:
                old = self.data[bucket].get(identifier)
                # A link or asset occurrence is not a content fetch. Retain the
                # exact previously fetched record under the shared registry lock;
                # the new occurrence is returned independently with its own
                # source witness by SiteDiscoveryAdapter.
                if (old and old.get("evidence_status") == "fetched"
                        and all(old.get(field) for field in (
                            "content_source_url", "content_source_sha256",
                            "content_observed_at", "actual_content_type"))):
                    return old.copy()
            if bucket=="categories" and identity_key is not None:
                old=self.data[bucket].get(identifier,{})
                incoming=list(clean.get("source_urls",[]))
                previous=list(old.get("source_urls",[]))
                if not previous and old.get("url"):
                    previous=[{"url":old["url"],"source_url":old.get("source_url"),
                               "source_sha256":old.get("source_sha256"),"observed_at":old.get("observed_at"),
                               "evidence_status":old.get("evidence_status")}]
                source_by_url={x.get("url"):x for x in previous if isinstance(x,dict) and x.get("url")}
                for source in incoming:
                    if isinstance(source,dict) and source.get("url"):
                        old_source=source_by_url.get(source["url"],{})
                        merged={**old_source,**source}
                        for field in ("source_url","source_sha256","observed_at"):
                            if source.get(field) is None and old_source.get(field) is not None:
                                merged[field]=old_source[field]
                        if source.get("evidence_status")=="configured_not_fetched" and old_source.get("evidence_status")=="observed":
                            merged["evidence_status"]="observed"
                        source_by_url[source["url"]]=merged
                if url not in source_by_url:
                    source_by_url[url]={"url":url,"source_url":clean.get("source_url") or url,
                        "source_sha256":clean.get("source_sha256"),"observed_at":clean.get("observed_at"),
                        "evidence_status":clean.get("evidence_status")}
                clean["source_urls"]=list(source_by_url.values())
                if old:
                    clean={**old,**clean,"source_urls":list(source_by_url.values())}
                    for field in ("source_url","source_sha256","observed_at"):
                        if row.get(field) is None and old.get(field) is not None:
                            clean[field]=old[field]
                    if row.get("evidence_status")=="configured_not_fetched" and old.get("evidence_status")=="observed":
                        clean["evidence_status"]="observed"
            self.data[bucket][identifier]=clean
            self._persist()
        return clean

    def _relation_id(self,relation_type: str|None,source_id: str|None,target_id: str|None) -> str:
        if relation_type not in RELATION_TYPES or not source_id or not target_id:
            raise StateError("registry_relation_identity_invalid")
        return entity_id(self.bank_id,"relation",relation_type+"\0"+source_id+"\0"+target_id)

    def _entity(self,kind: str,identifier: str) -> dict|None:
        bucket={"page":"pages","category":"categories","service":"services",
                "document":"documents","system":"systems"}.get(kind)
        if not bucket:return None
        return self.data[bucket].get(identifier)

    def _validate_witness(self,witness: dict) -> dict:
        if not isinstance(witness,dict):raise StateError("registry_relation_witness_invalid")
        source_url=witness.get("source_url");digest=witness.get("source_sha256")
        observed=witness.get("observed_at");evidence_type=witness.get("evidence_type")
        if not isinstance(source_url,str):raise StateError("registry_relation_witness_invalid")
        try:parsed=urlsplit(source_url);port=parsed.port;host=parsed.hostname
        except ValueError as exc:raise StateError("registry_relation_witness_source_invalid") from exc
        if (parsed.scheme!="https" or host not in self.profile.profile.official_domains
                or parsed.username or parsed.password or port not in (None,443) or parsed.fragment):
            raise StateError("registry_relation_witness_source_invalid")
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
            raise StateError("registry_relation_witness_hash_invalid")
        try:observed_time=datetime.fromisoformat(str(observed).replace("Z","+00:00"))
        except ValueError as exc:raise StateError("registry_relation_witness_time_invalid") from exc
        if observed_time.tzinfo is None:raise StateError("registry_relation_witness_time_invalid")
        if not isinstance(evidence_type,str) or not evidence_type.strip():
            raise StateError("registry_relation_witness_type_invalid")
        details=witness.get("details",{})
        if not isinstance(details,dict):raise StateError("registry_relation_witness_invalid")
        return {"source_url":source_url,"source_sha256":digest,"observed_at":observed,
                "evidence_type":evidence_type,"details":details}

    def _validate_relation_record(self,row: dict,*,verify_endpoints: bool) -> None:
        relation_type=row.get("relation_type")
        if relation_type not in RELATION_TYPES:raise StateError("registry_relation_type_invalid")
        source_kind,target_kind=RELATION_TYPES[relation_type]
        if row.get("source_kind")!=source_kind or row.get("target_kind")!=target_kind:
            raise StateError("registry_relation_endpoint_type_invalid")
        if row.get("bank_id")!=self.bank_id or row.get("validity_status") not in {"observed","uncertain","retracted"}:
            raise StateError("registry_relation_scope_or_status_invalid")
        if verify_endpoints and row.get("validity_status")!="retracted":
            source=self._entity(source_kind,row.get("source_id"));target=self._entity(target_kind,row.get("target_id"))
            if not source or not target or source.get("bank_id")!=self.bank_id or target.get("bank_id")!=self.bank_id:
                raise StateError("registry_relation_endpoint_missing_or_cross_bank")
        witnesses=row.get("witnesses")
        if not isinstance(witnesses,list) or not witnesses:
            raise StateError("registry_relation_witness_required")
        for witness in witnesses:self._validate_witness(witness)

    def put_relation(self,relation_type: str,source_id: str,target_id: str,witness: dict,*,validity_status: str="observed") -> dict:
        if relation_type not in RELATION_TYPES:raise StateError("registry_relation_type_invalid")
        source_kind,target_kind=RELATION_TYPES[relation_type]
        identifier=self._relation_id(relation_type,source_id,target_id)
        clean_witness=self._validate_witness(witness)
        with self.lock:
            self._refresh_if_changed()
            row={"relation_id":identifier,"bank_id":self.bank_id,"relation_type":relation_type,
                 "source_kind":source_kind,"source_id":source_id,"target_kind":target_kind,
                 "target_id":target_id,"witnesses":[],"validity_status":validity_status}
            existing=self.data["relations"].get(identifier)
            if existing:row={**existing,"validity_status":validity_status}
            row.pop("retracted_at",None);row.pop("retraction_reason",None)
            if clean_witness not in row["witnesses"]:row["witnesses"].append(clean_witness)
            self._validate_relation_record(row,verify_endpoints=True)
            self.data["relations"][identifier]=row
            self._persist()
        return dict(row)

    def relations(self,*,source_id: str|None=None,target_id: str|None=None,relation_type: str|None=None,
                  include_non_current: bool=False) -> list[dict]:
        if relation_type is not None and relation_type not in RELATION_TYPES:
            raise StateError("registry_relation_type_invalid")
        with self.lock:
            self._refresh_if_changed()
            rows=list(self.data["relations"].values())
            return [dict(row) for row in rows
                    if (source_id is None or row.get("source_id")==source_id)
                    and (target_id is None or row.get("target_id")==target_id)
                    and (relation_type is None or row.get("relation_type")==relation_type)
                    and (include_non_current or row.get("validity_status")=="observed")]

    def retract_relation(self,relation_id: str,*,reason: str) -> bool:
        if not isinstance(reason,str) or not reason.strip():raise StateError("registry_relation_retraction_reason_required")
        with self.lock:
            self._refresh_if_changed();row=self.data["relations"].get(relation_id)
            if not row:return False
            row["validity_status"]="retracted";row["retracted_at"]=datetime.now(timezone.utc).isoformat()
            row["retraction_reason"]=reason
            self.data["relations"][relation_id]=row;self._persist();return True

    def delete_entity(self,bucket: str,identifier: str,*,reason: str) -> bool:
        if bucket not in self.BUCKETS:raise StateError("registry_bucket_invalid")
        if not isinstance(reason,str) or not reason.strip():raise StateError("registry_entity_deletion_reason_required")
        kind={"pages":"page","categories":"category","services":"service","documents":"document",
              "systems":"system"}.get(bucket)
        with self.lock:
            self._refresh_if_changed();row=self.data[bucket].pop(identifier,None)
            if not row:return False
            now=datetime.now(timezone.utc).isoformat()
            if bucket=="categories":
                for linked_bucket in ("pages","services","documents"):
                    for linked in self.data[linked_bucket].values():
                        if linked.get("category_id")==identifier:
                            linked["category_id"]=None
                            linked["category_identity_status"]="category_deleted"
                        if identifier in linked.get("category_ids",[]):
                            linked["category_ids"]=[x for x in linked["category_ids"] if x!=identifier]
                        if identifier in linked.get("parent_ids",[]):
                            linked["parent_ids"]=[x for x in linked["parent_ids"] if x!=identifier]
            for relation in self.data["relations"].values():
                if ((relation.get("source_kind")==kind and relation.get("source_id")==identifier)
                        or (relation.get("target_kind")==kind and relation.get("target_id")==identifier)):
                    relation["validity_status"]="retracted";relation["retracted_at"]=now
                    relation["retraction_reason"]="endpoint_deleted: "+reason
            self._persist();return True

    def get(self,bucket: str,identifier: str) -> dict|None:
        if bucket not in self.BUCKETS:return None
        with self.lock:
            self._refresh_if_changed()
            value=self.data[bucket].get(identifier)
            return dict(value) if value else None

    def values(self,bucket: str) -> list[dict]:
        if bucket not in self.BUCKETS:return []
        with self.lock:
            self._refresh_if_changed()
            return [dict(row) for row in self.data[bucket].values()]

    def _refresh_if_changed(self):
        # Timestamp-only invalidation loses rapid atomic replacements on filesystems
        # whose timestamp granularity is coarser than concurrent registry writes.
        # The registry is intentionally small metadata; compare its persisted value
        # before each operation so another instance's committed witness is not lost.
        payload=self.store.read()
        if payload is not None and payload!=self.data:
            self._load(payload)

    def _persist(self):
        self.data["version"]=self.VERSION
        self.data["updated_at"]=datetime.now(timezone.utc).isoformat()
        self.store.write(self.data)
        try:self._loaded_mtime_ns=self.path.stat().st_mtime_ns
        except OSError:self._loaded_mtime_ns=None

