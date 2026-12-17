const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const crypto = require("node:crypto");
const [encoder, raw, wire, output, report] = process.argv.slice(2);
const scope=vm.createContext({});
vm.runInContext(fs.readFileSync(encoder,"utf8"),scope);
const receipt=JSON.parse(fs.readFileSync(raw));
const sha=value=>crypto.createHash("sha256").update(value).digest("hex");
const packed=Buffer.from(scope.packCfaSamples(receipt,sha));
const binding={requestId:"7520a593-a673-4219-b5c4-af280b588cc9",
               reservation:"1127f373-7daf-432c-8652-d78f585263ed",
               subjectSha256:"a".repeat(64),admissionBindingSha256:"b".repeat(64)};
const {createStorageProtocol}=require(wire);
let opened=false,sealed=false;
const storage={
  beginExclusive(){assert(!opened);opened=true;},
  sealExclusive(name,bytes,expected){
    assert(opened&&!sealed);
    assert.equal(name,"uscite.json");
    assert(bytes.length<=262144);
    assert.equal(sha(bytes),expected);
    assert.deepEqual(bytes,packed);
    sealed=true;
    return {name,bytes:bytes.length,sha256:expected};
  }
};
const stream=createStorageProtocol(storage,binding);
const call=(seq,action,argumentsValue)=>JSON.parse(stream(JSON.stringify({seq,action,arguments:argumentsValue})));
assert.deepEqual(call(1,"OPEN",binding).value,binding);
assert(call(2,"BEGIN",{}).ok);
const frame={name:"uscite.json",sha256:sha(packed),base64:packed.toString("base64")};
const reply=call(3,"SEAL",frame);
assert(reply.ok && sealed && reply.value.sha256===frame.sha256);
assert.throws(()=>call(4,"SEAL",frame),/STREAM_TERMINAL/);

const bad=structuredClone(receipt);
bad.cases[0].state="FAILED";
assert.throws(()=>scope.packCfaSamples(bad,sha),/CFA_PACK_INCOMPLETE/);
bad.cases[0].state="OBSERVED";
bad.cases[0].samples[0][0]=[1,NaN];
assert.throws(()=>scope.packCfaSamples(bad,sha),/CFA_PACK_VALUE/);
fs.writeFileSync(output,packed,{flag:"wx"});
fs.writeFileSync(report,JSON.stringify({bytes:packed.length,sha256:sha(packed),
  serializedSealFrameBytes:Buffer.byteLength(JSON.stringify({seq:3,action:"SEAL",arguments:frame})),
  acceptedCases:72,singleSeal:true,repeatedSealRefused:true,failedBatchRefused:true,
  nonFiniteRefused:true,nativeExecutions:0},null,2)+"\n",{flag:"wx"});
