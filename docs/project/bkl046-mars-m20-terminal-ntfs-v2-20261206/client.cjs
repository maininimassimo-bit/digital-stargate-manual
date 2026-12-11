"use strict";
const net=require("node:net");
const crypto=require("node:crypto");
const {bindM20Terminal}=require("./terminale.js");
const assert=require("node:assert/strict");
const [address,input,mode]=process.argv.slice(2);
const {scope,startSha256,artifacts}=JSON.parse(Buffer.from(input,"base64"));
const hash=data=>crypto.createHash("sha256").update(data).digest("hex");
const pipe=net.createConnection(address);
const seen=Buffer.alloc(0);
let pending=seen, received=false;
const channel={send(raw){
    if(mode==="extraDiagnostic")raw=raw.replace(/^\{/,'{"independentDiagnostic":{},');
    if(mode==="wrongAfterDigest")raw=raw.replace(/("after":\{[^}]*"sha256":")[0-9a-f]{64}/, (_, prefix)=>prefix+"0".repeat(64));
    if(mode==="aliasOnWire")raw=raw.replace(artifacts.after.objectId,artifacts.before.objectId);
    if(mode==="foreignBaseline")raw=raw.replace(artifacts.before.objectId,"ntfs:"+"0".repeat(16)+":"+"0".repeat(32));
    if(mode==="olderSchema")raw=raw.replace("TERMINAL_CLAIM_V2","TERMINAL_CLAIM_V1");
    pipe.write(raw, "ascii");
}};
const bound=bindM20Terminal(mode==="foreignRequest"?{...scope,request:"other"}:scope,
    mode==="foreignStart"?"0".repeat(64):startSha256,hash,channel,()=>true);
pipe.once("connect",()=>{
    bound.submit({attempted:true,modelValid:false,unexpectedModelFile:false,treatmentPublished:false,
        startOrdinal:8,endOrdinal:9,artifacts});
    assert.throws(()=>bound.submit({}),/M20_TERMINAL_JS_REPLAY/);
});
pipe.on("data",chunk=>{
    pending=Buffer.concat([pending,chunk]);
    if(pending.length<4)return;
    const prefix=pending.subarray(0,4).toString("ascii");
    assert.match(prefix,/^[a-f0-9]{4}$/);
    const size=parseInt(prefix,16);
    if(pending.length<size+4)return;
    assert.equal(pending.length,size+4);
    assert.equal(received,false);
    received=true;
    const receipt=pending.subarray(4).toString("ascii");
    console.log(bound.accept(receipt));
    assert.throws(()=>bound.accept(receipt),/M20_TERMINAL_JS_RECEIPT_ORDER/);
    const reject=bindM20Terminal(scope,startSha256,hash,{send(){}},()=>true);
    reject.submit({attempted:true,modelValid:false,unexpectedModelFile:false,treatmentPublished:false,
        startOrdinal:8,endOrdinal:9,artifacts});
    assert.throws(()=>reject.accept(receipt.replace(/"claimSha256":"[0-9a-f]{64}"/,
        '"claimSha256":"'+"0".repeat(64)+'"')),/M20_TERMINAL_JS_RECEIPT_DIFFERS/);
});
pipe.setTimeout(8000);
pipe.once("error",err=>{if(err.code!=="EPIPE"&&err.code!=="ECONNRESET")throw err;});
pipe.once("timeout",()=>{pipe.destroy();process.exitCode=2;});
