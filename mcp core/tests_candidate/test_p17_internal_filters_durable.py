"""P17 scoped real PostgreSQL regression: local selection + fresh continuation."""
import json,queue,subprocess,sys,tempfile,threading,unittest,uuid
from pathlib import Path
from test_p16_postgres_store import make_store
from test_read_flow import fixture,FILTERS
from test_wire import server
import test_p16_durable_host as prior

class InternalDurable(unittest.TestCase):
    def test_selected_rows_checkpoint_and_fresh_host(self):
        make_store().migrate()
        received=[]
        def oracle(body):
            req=json.loads(body);assert set(req)=={"after"}
            page=req["after"]
            return json.dumps(dict(items=[dict(id=str(page),name=FILTERS["query"] if page>1 else "excluded")],next=page+1 if page<3 else None)).encode()
        with tempfile.TemporaryDirectory(prefix="p17_filtered_continuation_") as td,server("1.0",received,oracle) as (port,ca):
            root=Path(td);policy,*_=fixture(root)
            rule=prior.configure(policy)
            step=rule["steps"][0];step["mapping"].pop("query")
            step["codec"]["schema"]["properties"].pop("q")
            step["codec"]["schema"]["required"].remove("q")
            rule["internal_filters"]={"query":"name"}
            props={"code":{"type":"string"},"name":{"type":"string"}}
            rule["result"].update(version=1,schema=dict(type="object",properties=props,required=list(props),additionalProperties=False))
            cfg=dict(rule=rule,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,first_session=uuid.uuid4().hex,second_session=uuid.uuid4().hex)
            path=root/"binding.json";path.write_text(json.dumps(cfg))
            args=[sys.executable,"-B",str(Path(prior.__file__).resolve()),"child",str(path),str(port),str(ca)]
            with subprocess.Popen(args+["writer"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
                try:
                    ready=queue.Queue(maxsize=1);threading.Thread(target=lambda:ready.put(proc.stdout.readline()),daemon=True).start()
                    line=ready.get(timeout=40)
                    if not line:self.fail("writer failed: "+proc.stderr.read())
                    first=json.loads(line)
                    self.assertEqual(first["status"],"partial")
                    self.assertEqual(first["rows"],[{"code":"2","name":FILTERS["query"]}])
                    self.assertEqual(first["requests"],2);self.assertTrue(first["settled"])
                    cfg.update(first_run=first["run"],delivered_through=1);path.write_text(json.dumps(cfg));proc.kill();proc.wait(timeout=10)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait(timeout=10)
            resumed=subprocess.run(args+["resume"],check=True,capture_output=True,text=True,timeout=40)
            second=json.loads(resumed.stdout)
            self.assertEqual(second["status"],"ok")
            self.assertEqual(second["rows"],[{"code":"3","name":FILTERS["query"]}])
            self.assertEqual(second["requests"],1);self.assertTrue(second["settled"])
            self.assertNotEqual(first["session"],second["session"])
            self.assertEqual([json.loads(body)["after"] for _,body in received],[1,2,3])
            print("P17_INTERNAL_DURABLE_PASS",first["requests"],second["requests"],flush=True)

if __name__=="__main__":unittest.main()
