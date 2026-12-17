const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const cp=require("node:child_process");
const [adapter,wire,python,probe,coordinator,state,ctx,fixture,output]=process.argv.slice(2);
const {createStorage}=require(adapter);
const {createStorageProtocol}=require(wire);
const pin=value=>crypto.createHash("sha256").update(value).digest("hex");
const context=JSON.parse(fs.readFileSync(ctx));
const packed=fs.readFileSync(path.join(fixture,"numerical","uscite.bin"));
const diagnostics=fs.readFileSync(path.join(fixture,"diagnostics.json"));
const reference=JSON.parse(fs.readFileSync(path.join(fixture,"diagnostics-seal.json")));
assert.equal(reference.sha256,pin(diagnostics));
const binding=Object.fromEntries(["requestId","reservation","subjectSha256","admissionBindingSha256"]
   .map(key=>[key,context[key]]));
const expected={
    packed:pin(packed),
    diagnostics:pin(diagnostics)
};
let observed=0;
const storage=createStorage({root:output,admission:context,verifyCurrent(){
  const p=cp.spawnSync(python,["-I","-S","-B",probe,coordinator,state,ctx],{timeout:8000,encoding:"utf8"});
  if(p.error||p.status!==0)return null;
  observed++;
  return JSON.parse(p.stdout);
}});
const handle=createStorageProtocol(storage,binding);
let seq=0;
const call=(action,args)=>JSON.parse(handle(JSON.stringify({seq:++seq,action,arguments:args})));
const upload=(action,name,bytes)=>call(action,{name,sha256:pin(bytes),base64:bytes.toString("base64")});
assert(call("OPEN",binding).ok);
assert(call("BEGIN",{}).ok);
assert(call("RESOLVE",{name:"casi.json"}).ok);
const n=15376;
const chunks=Math.ceil(diagnostics.length/n);
for(let i=0;i<chunks;++i){
  const block=Buffer.alloc(n);
  diagnostics.copy(block,0,i*n,(i+1)*n);
  assert(upload("STAGE","diagnostica-"+String(i).padStart(3,"0"),block).ok);
}
const index=Buffer.alloc(n);
index.write(JSON.stringify({bytes:diagnostics.length,sha256:expected.diagnostics,chunks}),"ascii");
assert.equal(upload("STAGE","diagnostica-indice",index).value.sha256,expected.diagnostics);
assert.equal(upload("SEAL","uscite.bin",packed).value.sha256,expected.packed);
console.log(JSON.stringify({observed,packedSha256:expected.packed,diagnosticSha256:expected.diagnostics}));
