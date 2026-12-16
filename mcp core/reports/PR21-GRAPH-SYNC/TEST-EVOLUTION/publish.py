"""Copy verified native outputs into the isolated build branch; no product changes."""
import csv,hashlib,json,pathlib,shutil,sys
repo=pathlib.Path.cwd()
out=pathlib.Path(sys.argv[1])
core=repo/"mcp core"
evidence=core/"reports/PR21-GRAPH-SYNC/TEST-EVOLUTION"
docs=core/"docs"
names=("Graphify_MCP_Documents_Graph.json","Graphify_MCP_Documents_Graph.md","Graphify_MCP_Documents_Graph.manifest.json")
m=json.loads((out/names[2]).read_text(encoding="utf-8"))
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert m["source_commit"]=="6547b98deef6bce23d355d8e974d6199b35746ea"
assert m["status"]=="NATIVE_BUILD_AND_RETRIEVAL_PASS; OWNER_REVIEW_PENDING"
assert m["acceptance"]["historical_retrieval_regression"]==[46,46]
assert m["acceptance"]["cli_new_claim_queries"]==[12,12] and m["acceptance"]["prior_r17_cli_queries"]==[17,17]
for n,sha in m["inputs"].items():assert h(docs/n)==sha
for n,sha in m["outputs"].items():assert h(out/n)==sha
for n,sha in m["evidence"].items():
    p=pathlib.PurePosixPath(n)
    assert not p.is_absolute() and ".." not in p.parts
    assert h(out/n)==sha
    dest=evidence/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(out/n,dest)
for n in names:shutil.copyfile(out/n,docs/n)
mp=core/"PROJECT_FILE_MANIFEST.csv"
raw=mp.read_bytes()
lines=raw.decode("utf-8-sig").splitlines(keepends=True)
changed=[docs/n for n in names]+[p for p in evidence.rglob("*") if p.is_file()]
def row(p):return f"{p.relative_to(core).as_posix()},{p.stat().st_size},{h(p)}"
for p in changed:
    rel=p.relative_to(core).as_posix()
    hits=[i for i,line in enumerate(lines) if line.startswith(rel+",")]
    assert len(hits)<=1
    if hits:
        i=hits[0]; ending="\r\n" if lines[i].endswith("\r\n") else "\n" if lines[i].endswith("\n") else ""
        lines[i]=row(p)+ending
    else:
        if not lines[-1].endswith("\n"):lines[-1]+="\n"
        lines.append(row(p)+"\n")
mp.write_bytes(("".join(lines)).encode("utf-8-sig"))
print(json.dumps({"manifest_entries_updated":len(changed),"counts":m["graph_counts"],"acceptance":m["acceptance"]}))
