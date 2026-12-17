const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const cp=require("node:child_process");
const readline=require("node:readline");
const [adapter,wire,python,probe,coordinator,state,ctx,packedPath,output,test]=process.argv.slice(2);
const {createStorage}=require(adapter);
const {createStorageProtocol}=require(wire);
const pin=value=>crypto.createHash("sha256").update(value).digest("hex");
const context=JSON.parse(fs.readFileSync(ctx));
const packed=fs.readFileSync(packedPath);
assert.equal(pin(packed),"49f0819a1c191914f161c3566cfa1e000587cb992931b1b8def0ca2e2e9c50a2");
const binding=Object.fromEntries(["requestId","reservation","subjectSha256","admissionBindingSha256"]
   .map(key=>[key,context[key]]));
let observed=0,rejected=0;
const storage=createStorage({root:output,admission:context,verifyCurrent(){
  const p=cp.spawnSync(python,["-I","-S","-B",probe,coordinator,state,ctx],{timeout:8000,encoding:"utf8"});
  if(p.error||p.status!==0){rejected++;return null;}
  observed++;
  return JSON.parse(p.stdout);
}});
const handle=createStorageProtocol(storage,binding);
let seq=0;
const call=(action,args)=>JSON.parse(handle(JSON.stringify({seq:++seq,action,arguments:args})));
assert(call("OPEN",binding).ok);
assert(call("BEGIN",{}).ok);
assert(call("RESOLVE",{name:"casi.json"}).ok);
console.log(JSON.stringify({stage:"READY",observed}));
function finish(){
  const box=path.join(output,context.requestId);
  const seal=()=>call("SEAL",{name:"uscite.bin",sha256:pin(packed),base64:packed.toString("base64")});
  if(test==="lost"){
    assert.throws(seal,/NOT_CURRENT/);
    assert(!fs.existsSync(path.join(box,"numerical-seal.json")));
    assert.equal(rejected,1);
  }else{
    assert.equal(seal().value.sha256,pin(packed));
    assert.deepEqual(fs.readFileSync(path.join(box,"numerical","uscite.bin")),packed);
    assert.equal(rejected,0);
  }
  console.log(JSON.stringify({stage:"DONE",observed,rejected,sealed:test!=="lost"}));
}
const lines=readline.createInterface({input:process.stdin,terminal:false});
lines.once("line",line=>{assert.equal(line,"seal");lines.close();finish();});
