from __future__ import annotations

import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

import httpx

from shahab_mcp_core.source import SourceClient, SourceError
from shahab_mcp_core.authorization import ReadAuthorization
from tests.test_independent_transport_observer import IndependentTransportObserver, make_profile


class SharedHostBudget:
    """Test host authority: one atomic allowance shared by independent clients."""
    def __init__(self, request_limit=1, byte_limit=1024):
        self.lock=threading.Lock();self.request_limit=request_limit;self.byte_limit=byte_limit
        self.requests=0;self.bytes=0;self.active={};self.settled=[]
    def reserve_dispatch(self, *, bank_id, operation, exact_url, method, request_bytes, max_response_bytes, deadline_seconds):
        with self.lock:
            if deadline_seconds<=0 or request_bytes>4096 or self.requests>=self.request_limit:return None
            if self.bytes+sum(x['reserved'] for x in self.active.values())+max_response_bytes>self.byte_limit:return None
            self.requests+=1;token=str(self.requests);self.active[token]={'reserved':max_response_bytes,'used':0}
            return token
    def record_response_bytes(self, token, count):
        with self.lock:
            row=self.active.get(token)
            if row is None or row['used']+count>row['reserved'] or self.bytes+count>self.byte_limit:return False
            row['used']+=count;self.bytes+=count;return True
    def settle_dispatch(self, token, *, response_bytes, outcome):
        with self.lock:
            row=self.active.pop(token,None)
            self.settled.append({'token':token,'bytes':response_bytes,'outcome':outcome,'used':row['used'] if row else None})


class _BlockingStream(httpx.SyncByteStream):
    def __init__(self):self.closed=threading.Event()
    def __iter__(self):
        self.closed.wait(2)
        yield b'late'
    def close(self):self.closed.set()


class Task041BudgetContractTests(unittest.TestCase):
    def test_shared_atomic_request_quota_spans_clients_and_sessions(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);host=SharedHostBudget(request_limit=1,byte_limit=100)
            events=[];lock=threading.Lock()
            def responder(request):
                with lock:events.append(str(request.url))
                return httpx.Response(200,headers={'content-type':'text/plain'},content=b'ok')
            clients=[]
            for _ in range(2):
                client=SourceClient(make_profile(root),transport=httpx.MockTransport(responder),budget_authority=host)
                clients.append(client)
            barrier=threading.Barrier(2);results=[]
            def call(client):
                barrier.wait()
                try:results.append(client.fetch('https://bank.example.test/same',accept='text/plain',max_bytes=50,force_refresh=True,ttl_seconds=0))
                except SourceError as exc:results.append(exc.code)
            threads=[threading.Thread(target=call,args=(client,)) for client in clients]
            [t.start() for t in threads];[t.join(2) for t in threads]
            self.assertEqual(len(events),1)
            self.assertEqual(host.requests,1)
            self.assertEqual(host.bytes,2)
            self.assertEqual(sum(not isinstance(x,str) for x in results),1)
            self.assertIn('request_budget_exhausted',[x for x in results if isinstance(x,str)])
            self.assertEqual(len(host.settled),1)
            [client.close() for client in clients]

    def test_retry_is_a_new_host_dispatch_and_is_denied_before_transport(self):
        with tempfile.TemporaryDirectory() as td:
            host=SharedHostBudget(request_limit=1,byte_limit=100)
            observer=IndependentTransportObserver(lambda request:httpx.Response(503,headers={'content-type':'text/plain'},content=b'busy'))
            client=SourceClient(make_profile(Path(td)),transport=observer,budget_authority=host)
            with self.assertRaises(SourceError) as caught:
                client.fetch('https://bank.example.test/retry',accept='text/plain',max_bytes=50,force_refresh=True)
            self.assertEqual(caught.exception.code,'request_budget_exhausted')
            self.assertEqual(caught.exception.network_attempts,1)
            self.assertEqual(len(observer.events),1)
            self.assertEqual(host.requests,1)
            self.assertEqual(host.bytes,4)
            client.close()

    def test_deadline_closes_a_blocked_response_without_delivering_partial_body(self):
        with tempfile.TemporaryDirectory() as td:
            stream=_BlockingStream();observer=IndependentTransportObserver(lambda request:httpx.Response(200,
                headers={'content-type':'text/plain'},stream=stream))
            client=SourceClient(make_profile(Path(td),runtime={'timeout_seconds':0.08,'connect_timeout_seconds':0.05}),transport=observer)
            started=time.monotonic()
            with self.assertRaises(SourceError) as caught:
                client.fetch('https://bank.example.test/slow',accept='text/plain',force_refresh=True,ttl_seconds=0)
            elapsed=time.monotonic()-started
            self.assertEqual(caught.exception.code,'deadline_exceeded')
            self.assertLess(elapsed,0.5)
            self.assertEqual(len(observer.events),1)
            client.close()

    def test_post_schema_and_payload_hash_fail_before_transport(self):
        from datetime import datetime, timedelta, timezone
        with tempfile.TemporaryDirectory() as td:
            host=SharedHostBudget(request_limit=5,byte_limit=10000)
            observer=IndependentTransportObserver(lambda request:httpx.Response(200,headers={'content-type':'application/json'},json={'ok':True}))
            client=SourceClient(make_profile(Path(td)),transport=observer,budget_authority=host)
            body=b'{"query":"x","unexpected":true}'
            grant=ReadAuthorization(bank_id='observer_fixture',session_id='session',operation='read_selected_destination',
                exact_url='https://bank.example.test/read',method='POST',authorization_ref='host-grant',
                expires_at_utc=(datetime.now(timezone.utc)+timedelta(minutes=1)).isoformat(),max_bytes=1000,
                request_body=body,request_schema={'type':'object','properties':{'query':{'type':'string'}},
                    'required':['query'],'additionalProperties':False},request_body_sha256=__import__('hashlib').sha256(body).hexdigest(),
                read_only_evidence_ref='synthetic-evidence')
            with self.assertRaises(SourceError) as caught:
                client.post_read(grant.exact_url,grant,bank_id='observer_fixture',session_id='session',operation='read_selected_destination')
            self.assertEqual(caught.exception.code,'post_read_authorization_invalid')
            self.assertEqual(observer.events,[])
            self.assertEqual(host.requests,0)
            client.close()


if __name__=='__main__':unittest.main(verbosity=2)
