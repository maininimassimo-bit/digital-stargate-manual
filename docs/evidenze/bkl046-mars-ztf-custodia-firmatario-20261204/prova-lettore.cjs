"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {bindTerminalReader}=require("./lettore.cjs");
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const ordered=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(ordered):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,ordered(x[key])]));
const encode=x=>JSON.stringify(ordered(x));
let body="";
process.stdin.setEncoding("utf8");
process.stdin.on("data",chunk=>body+=chunk);
process.stdin.once("end",()=>{
    const parent=JSON.parse(body), original=JSON.parse(parent.packet);
    const configuration=parent.configuration;
    let live=true;
    const setup=(packet=parent.packet,options={})=>bindTerminalReader(()=>packet,
        {...configuration,packetSha256:hash(packet),assertCurrent:()=>live,...options});
    const read=setup();
    const attestation=read();
    assert.equal(attestation.receiptSha256,hash(original.receipt));
    assert.equal(attestation.receiptReadSha256,hash(original.readback));
    assert.equal(attestation.continuationStartSha256,hash(original.continuation));
    assert.equal(attestation.readbackVerified,true);
    const mutate=(field,key,value)=>{
        const tag=JSON.parse(original[field]);tag[key]=value;
        return encode({...original,[field]:encode(tag)});
    };
    assert.throws(setup(mutate("readback","receiptSha256","0".repeat(64))),/M20_READER_READBACK/);
    assert.throws(setup(mutate("receipt","claimSha256","0".repeat(64))),/M20_READER_RECEIPT/);
    assert.throws(setup(mutate("claim","invocation","foreign")),/M20_READER_CLAIM/);
    assert.throws(setup(mutate("continuation","reservation","foreign")),/M20_READER_CONTINUATION/);
    assert.throws(setup(mutate("receipt","outcome","INCONCLUSIVE_MISSING_DIAGNOSTIC")),/M20_READER_TERMINAL_OUTCOME/);
    assert.throws(setup(encode({...original,pid:original.pid+1})),/M20_READER_ORIGINAL/);
    assert.throws(setup(parent.packet,{packetSha256:"0".repeat(64)}),/M20_READER_PACKET_PIN/);
    live=false;
    assert.throws(read,/M20_READER_ADMISSION_LOST/);
    console.log(JSON.stringify({boundRealTranscript:true,readbackVerified:true,negativeCases:8,
        originalProcessBound:true,outcome:attestation.outcome}));
});
