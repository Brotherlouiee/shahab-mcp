import assert from "node:assert/strict";
import { buildSchema, parse, validate, getOperationAST, getVariableValues } from "graphql";

const schema=buildSchema("type Query { catalog(limit: Int!): [Item!]! } type Item { name: String! }");
const document="query Lookup($limit: Int!) { catalog(limit: $limit) { ...Fields } } fragment Fields on Item { name }";
const ast=parse(document);
assert.equal(getOperationAST(ast,"Lookup").operation,"query");
assert.deepEqual(validate(schema,ast),[]);
assert.equal(getVariableValues(schema,getOperationAST(ast,"Lookup").variableDefinitions,{limit:2}).errors,undefined);
assert.ok(getVariableValues(schema,getOperationAST(ast,"Lookup").variableDefinitions,{limit:"2"}).errors?.length);

const batch=[{data:{name:"first"}},{errors:[{message:"member failed"}]}];
const batchResult={items:batch.filter(x=>x.data).map(x=>x.data),partial:batch.some(x=>x.errors)};
assert.deepEqual(batchResult,{items:[{name:"first"}],partial:true});

const parts=[
  {data:{catalog:[{name:"first"}],meta:{}},hasNext:true},
  {incremental:[{path:["catalog",2],items:[{name:"third"}]},{path:["meta"],data:{city:"Tehran"}}],hasNext:true},
  {incremental:[{path:["catalog",1],items:[{name:"second"}]}],hasNext:false}
];
const data=structuredClone(parts[0].data), pending=new Map(), patches=[];
for(const part of parts.slice(1)) {
  for(const patch of part.incremental??[]) {
    if("data" in patch) {
      let target=data;
      for(const key of patch.path) target=target[key];
      for(const [key,value] of Object.entries(patch.data)) { assert.ok(!(key in target)); target[key]=value; }
      patches.push({path:patch.path,data:patch.data});
    } else {
      const parentPath=patch.path.slice(0,-1), index=patch.path.at(-1);
      let target=data;
      for(const key of parentPath) target=target[key];
      const key=JSON.stringify(parentPath);
      if(!pending.has(key)) pending.set(key,{target,items:new Map()});
      const queue=pending.get(key);
      assert.ok(index>=target.length && !queue.items.has(index));
      queue.items.set(index,patch.items);
      while(queue.items.has(queue.target.length)) {
        const start=queue.target.length, items=queue.items.get(start);
        queue.items.delete(start); queue.target.push(...items);
        patches.push({path:[...parentPath,start],items});
      }
      if(!queue.items.size)pending.delete(key);
    }
  }
}
assert.equal(pending.size,0);
process.stdout.write(JSON.stringify({
  graph:{operation:"Lookup",variables:{limit:2},fragment:"Fields"},
  batchResponse:batch,\n  batch:batchResult,
  incremental:{data,patches}
}));
