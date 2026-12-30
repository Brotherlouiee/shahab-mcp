"""Actual native gate identity/cleanup regressions; no network or fixture acceptance."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from resource_runtime import RuntimeController, RuntimeUnavailable, write_atomic
from test_p08_r2_e2e import native_spec
from test_p17_candidate_runtime import prepare


@unittest.skipUnless(sys.platform == "win32", "Windows venv redirector")
class VerifierIdentity(unittest.TestCase):
    def run_gate(self, wrong_pid=False):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            policy,_=prepare(root)
            rule=policy["reads"][0]
            spec=native_spec()
            controller=RuntimeController(spec,"identity-test",sys.executable,time.monotonic()+60)
            original=controller.attach_ready
            observed={}
            handles=[]
            def inspect(owner,*,expected_pid=None):
                file=controller.gates[owner]["folder"]/"runtime.ready.json"
                if not file.is_file():return False
                if not observed:
                    response=json.loads(file.read_text())
                    observed.update(wrapper=expected_pid,child=response["pid"])
                    for pid in (expected_pid,response["pid"]):
                        h=controller.native.openproc(0x100000,False,pid)
                        self.assertTrue(h);handles.append(h)
                    if wrong_pid:
                        # Forged readiness points at this unrelated test process.
                        # It must never be attached or killed; genuine gate stays waiting.
                        write_atomic(file,dict(response,pid=os.getpid()))
                return original(owner,expected_pid=expected_pid)
            try:
                with patch.object(controller,"attach_ready",side_effect=inspect):
                    if wrong_pid:
                        with self.assertRaisesRegex(RuntimeUnavailable,"invalid bootstrap identity"):
                            controller.verify_static(rule,rule["steps"][0])
                    else:
                        result=controller.verify_static(rule,rule["steps"][0])
                        self.assertEqual(set(result),{"size","sha256"})
                self.assertTrue(observed)
                self.assertEqual(len(handles),2)
                self.assertEqual([controller.native.wait_process(h,0) for h in handles],[0,0])
                self.assertEqual(controller.native.snapshot()["active_processes"],0)
                self.assertFalse(controller.gates)
                self.assertFalse(controller.native.member(os.getpid()))
                print("VERIFIER_IDENTITY",json.dumps(dict(observed,forged_pid=os.getpid() if wrong_pid else None,
                    wait_codes=[controller.native.wait_process(h,0) for h in handles],active=0)),flush=True)
            finally:
                for h in handles:controller.native.close_handle(h)
                controller.close()

    def test_wrong_direct_interpreter_identity_never_admitted(self):
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);policy,_=prepare(root);rule=policy["reads"][0]
            controller=RuntimeController(native_spec(),"identity-wrong-prefix",sys.executable,time.monotonic()+60)
            original_prepare=controller.prepare_owned_launch;original_spawn=subprocess.Popen
            processes=[]
            def wrong_identity(folder,identity):
                original_prepare(folder,dict(identity,prefix=str(root)))
            def capture(*args,**kwargs):
                process=original_spawn(*args,**kwargs);processes.append(process);return process
            try:
                with patch.object(controller,"prepare_owned_launch",side_effect=wrong_identity),\
                     patch.object(subprocess,"Popen",side_effect=capture):
                    with self.assertRaisesRegex(RuntimeUnavailable,"verifier startup failed"):
                        controller.verify_static(rule,rule["steps"][0])
                self.assertEqual(len(processes),1)
                self.assertNotEqual(processes[0].returncode,0)
                self.assertIsNotNone(processes[0].returncode)
                self.assertEqual(controller.native.snapshot()["active_processes"],0)
                self.assertFalse(controller.gates)
                print("WRONG_DIRECT_ORIGIN_DENIED",json.dumps(dict(pid=processes[0].pid,
                      returncode=processes[0].returncode,active=0)),flush=True)
            finally:controller.close()

    def test_native_verifier_pid_identity(self):
        self.run_gate()

    def test_wrong_pid_refused_and_private_chain_reaped(self):
        self.run_gate(wrong_pid=True)


if __name__=="__main__":unittest.main()
