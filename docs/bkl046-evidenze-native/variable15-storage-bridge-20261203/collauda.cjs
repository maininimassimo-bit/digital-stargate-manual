const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const [adapter,wire,packedPath,scratch,results]=process.argv.slice(2);
const {createStorage}=require(adapter);
const {createStorageProtocol}=require(wire);
const hash=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const packed=fs.readFileSync(packedPath);
const result={negative:{},nativeExecutions:0,canonicalRegistryAccessed:false,actualNtfsWrites:true};
let counter=0;
function fixture(){
  const root=path.join(scratch,"registry-"+(++counter));
  fs.mkdirSync(root);
  const admission={requestId:"7520a593-a673-4219-b5c4-af280b588cc9",
    reservation:"1127f373-7daf-432c-8652-d78f585263ed",subjectSha256:"a".repeat(64),
    admissionBindingSha256:"b".repeat(64),pid:12345,creationFiletime:"134400000000000000"};
  const binding=Object.fromEntries(["requestId","reservation","subjectSha256","admissionBindingSha256"]
    .map(key=>[key,admission[key]]));
  let current=true;
  const store=createStorage({root,admission,verifyCurrent:expected=>current?expected:{...expected,reservation:"wrong"}});
  const stream=createStorageProtocol(store,binding);
  let seq=0;
  const call=(action,args)=>JSON.parse(stream(JSON.stringify({seq:++seq,action,arguments:args})));
  const seal=(bytes=packed,filename="uscite.bin",digest=hash(bytes))=>
    call("SEAL",{name:filename,sha256:digest,base64:bytes.toString("base64")});
  assert(call("OPEN",binding).ok);
  assert(call("BEGIN",{}).ok);
  const box=path.join(root,admission.requestId);
  return {call,seal,box,expire:()=>current=false};
}
const valid=fixture();
assert.equal(path.normalize(valid.call("RESOLVE",{name:"casi.json"}).value),
             path.normalize("O:/BKL046-Variable15-bound-20261203/casi.json"));
const sealed=valid.seal();
assert.equal(sealed.value.sha256,hash(packed));
assert.deepEqual(fs.readFileSync(path.join(valid.box,"numerical","uscite.bin")),packed);
const sealFile=JSON.parse(fs.readFileSync(path.join(valid.box,"numerical-seal.json")));
assert.equal(sealFile.cases,72);
assert.equal(sealFile.manifestSha256,hash(packed));
assert.throws(()=>valid.seal(),/STREAM_TERMINAL/);
result.negative.secondSeal=true;
function reject(name,pattern,op){
  const trial=fixture();
  assert.throws(()=>op(trial),pattern);
  assert(!fs.existsSync(path.join(trial.box,"numerical-seal.json")));
  result.negative[name]=true;
}
reject("stale",/NOT_CURRENT/,t=>{t.expire();t.seal();});
reject("name",/SEAL_BINDING/,t=>t.seal(packed,"other.bin"));
reject("digest",/SEAL_BINDING/,t=>t.seal(packed,"uscite.bin","0".repeat(64)));
reject("length",/PACKED_EXTENT/,t=>t.seal(packed.subarray(0,packed.length-1)));
reject("nanWithRecomputedHash",/PACKED_VALUE/,t=>{
  const modified=Buffer.from(packed);
  modified.writeFloatLE(NaN,modified.length-4);
  t.seal(modified);
});
reject("readOutside",/RESOLVE_SCOPE/,t=>t.call("RESOLVE",{name:"../outside"}));
reject("foreignOutput",/OUTPUT_SET/,t=>{
  fs.writeFileSync(path.join(t.box,"numerical","already-present"),"hold",{flag:"wx"});
  t.seal();
});
result.payloadSha256=hash(packed);
result.verifiedOnReadback=72;
fs.writeFileSync(results,JSON.stringify(result,null,2)+"\n",{flag:"wx"});
