from __future__ import annotations
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4
from typing import Any
from .parsers import entity_id
from .profile import LoadedProfile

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
    """Persistent metadata-only registry; each bank has its own path and ID namespace."""
    BUCKETS=("pages","categories","services","documents","feeds","external_references")
    def __init__(self, profile: LoadedProfile):
        self.profile=profile; self.bank_id=profile.profile.bank_id
        self.root=profile.resolve_project_path(profile.profile.runtime.state_dir)
        self.path=self.root/"public-catalog.json"; self.store=AtomicJsonState(self.path); self.lock=self.store.lock
        self._loaded_mtime_ns=None
        self.data={"version":1,"bank_id":self.bank_id,"updated_at":None,**{k:{} for k in self.BUCKETS}}
        if self.path.exists():self._load()

    def _load(self):
        payload=self.store.read()
        if payload is None: raise StateError("registry_unreadable")
        if payload.get("version")!=1 or payload.get("bank_id")!=self.bank_id:
            raise StateError("registry_identity_mismatch")
        for bucket in self.BUCKETS:
            rows=payload.get(bucket,{})
            if not isinstance(rows,dict):raise StateError("registry_shape_invalid")
            self.data[bucket]=rows
        self.data["updated_at"]=payload.get("updated_at")
        try:self._loaded_mtime_ns=self.path.stat().st_mtime_ns
        except OSError:self._loaded_mtime_ns=None
        for bucket,kind,field in (("pages","page","page_id"),("categories","category","category_id"),("services","service","service_id"),("documents","document","document_id"),("feeds","feed","feed_id"),("external_references","external","reference_id")):
            for key,row in self.data[bucket].items():
                if not isinstance(row,dict): raise StateError("registry_record_shape_invalid")
                url=row.get("url")
                if not url or key!=row.get(field) or key!=entity_id(self.bank_id,kind,url):
                    raise StateError("registry_record_identity_invalid")

    def put(self,bucket: str,kind: str,url: str,row: dict[str,Any],id_field: str) -> dict:
        if bucket not in self.BUCKETS:raise StateError("registry_bucket_invalid")
        identifier=entity_id(self.bank_id,kind,url)
        clean={k:v for k,v in row.items() if k not in {"body","raw_body","cookies","authorization","secret"}}
        clean["url"]=url;clean[id_field]=identifier;clean["bank_id"]=self.bank_id
        with self.lock:
            self._refresh_if_changed()
            self.data[bucket][identifier]=clean
            self._persist()
        return clean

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
        try:mtime=self.path.stat().st_mtime_ns
        except OSError:return
        if mtime!=self._loaded_mtime_ns:self._load()

    def _persist(self):
        self.data["updated_at"]=datetime.now(timezone.utc).isoformat()
        self.store.write(self.data)
        try:self._loaded_mtime_ns=self.path.stat().st_mtime_ns
        except OSError:self._loaded_mtime_ns=None

