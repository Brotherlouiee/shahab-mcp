from __future__ import annotations
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from saman_mcp.bank_profile import entity_id, load_bank_profile
from saman_mcp.http import _cache_key

ROOT=Path(__file__).resolve().parents[1]


def make_profile(bank_id, prefix, domain, namespace):
    return {
        "bank_id":bank_id,"bank_name":bank_id.title(),"tool_prefix":prefix,
        "official_domains":[domain],"base_url":f"https://{domain}",
        "source_routes":{"home":f"https://{domain}/","loans":f"https://{domain}/credit",
                         "service_families":{},"digital_systems":[],"contact":[],"branches":[],
                         "documents":[],"news":[],"rss":[],"faq":f"https://{domain}/faq"},
        "parser_profile":{"service_index":"bank_specific","loan_detail":"bank_specific"},
        "runtime":{"server_name":f"{bank_id}-public-read-mcp","state_namespace":namespace,
                   "fixture_html":None,"fixture_metadata":None,"id_scheme":"bank_scoped_v1"}}


def parameters(profile_path,state_dir):
    env=dict(os.environ);env["SHAHAB_BANK_PROFILE"]=str(profile_path)
    env["SAMAN_MCP_STATE_DIR"]=str(state_dir);env["SAMAN_MCP_OFFLINE"]="1"
    env.pop("SAMAN_MCP_REPLAY_DIR",None);env.pop("SAMAN_MCP_CAPTURE",None)
    env["PYTHONPATH"]=str(ROOT/"src")
    return StdioServerParameters(command=sys.executable,args=["-m","saman_mcp.server"],cwd=str(ROOT),env=env)


class BankProfileIsolationTests(unittest.TestCase):
    def test_profiles_namespace_ids_cache_state_and_tool_names(self):
        with tempfile.TemporaryDirectory(prefix="saman_profile_isolation_") as tmp:
            base=Path(tmp); paths=[];states=[];profiles=[]
            for bank_id,prefix,domain,namespace in (("alpha_bank","al","alpha.example","AlphaState"),
                                                       ("beta_bank","bt","beta.example","BetaState")):
                profile=make_profile(bank_id,prefix,domain,namespace)
                path=base/f"{bank_id}.json";path.write_text(json.dumps(profile),encoding="utf-8")
                state=base/f"state_{bank_id}";state.mkdir()
                loaded=load_bank_profile(path)
                self.assertEqual(loaded["state_namespace"],namespace)
                profiles.append((profile,prefix,domain,loaded));paths.append(path);states.append(state)
            page_url="https://shared.example/page"
            alpha_id=entity_id(page_url,"alpha_bank","bank_scoped_v1")
            beta_id=entity_id(page_url,"beta_bank","bank_scoped_v1")
            self.assertNotEqual(alpha_id,beta_id)
            self.assertEqual(_cache_key(page_url,"text/html","alpha_bank")[0],"alpha_bank")
            self.assertNotEqual(_cache_key(page_url,"text/html","alpha_bank"),
                                _cache_key(page_url,"text/html","beta_bank"))
            outputs=[]
            for (profile,prefix,domain,_),path,state in zip(profiles,paths,states):
                async def run():
                    async with Client(parameters(path,state),read_timeout_seconds=30) as client:
                        listed=await client.list_tools()
                        names={tool.name for tool in listed.tools}
                        self.assertEqual(len(names),15)
                        self.assertIn(f"{prefix}_sitemap",names)
                        self.assertNotIn("sb_sitemap",names)
                        catalog=(await client.call_tool(f"{prefix}_sitemap",{})).structured_content
                        search=(await client.call_tool(f"{prefix}_search",{"query":"equipment"})).structured_content
                        return catalog,search
                catalog,search=asyncio.run(run())
                urls=[node.get("url") for node in catalog["data"]["nodes"] if isinstance(node,dict)]
                self.assertTrue(any(domain in url for url in urls if url))
                self.assertFalse(any("sb24.com" in url for url in urls if url))
                self.assertNotEqual(search["data"].get("searched_captured_services"),1)
                outputs.append((catalog,search))
            self.assertNotEqual(states[0],states[1])
            self.assertFalse(list(states[0].glob("*")))
            self.assertFalse(list(states[1].glob("*")))

    def test_foreign_source_route_is_rejected_by_profile_loader(self):
        with tempfile.TemporaryDirectory(prefix="saman_profile_invalid_") as tmp:
            profile=make_profile("blocked_bank","bk","allowed.example","BlockedState")
            profile["source_routes"]["loans"]="https://foreign.example/credit"
            path=Path(tmp)/"bad.json";path.write_text(json.dumps(profile),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"source_route_outside_official_domains"):
                load_bank_profile(path)

if __name__=="__main__":unittest.main(verbosity=2)