"use strict";
const fs=require("node:fs"), assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const {submitPhotometryReadback}=require("./risultati.js");
const hash=text=>createHash("sha256").update(text).digest("hex");
const [readback,output]=process.argv.slice(2);
const packets=JSON.parse(fs.readFileSync(readback,"utf8"));
const first=packets[0].receipt;
const scope={operation:"BKL046_NATIVE_PHOTOMETRY_COMPARISON",reservation:first.reservation,request:first.request};
const cases=[];
for(const packet of packets){
    const steps=[];
    submitPhotometryReadback({request(action,current,detail){
        assert.deepEqual(current,scope);
        steps.push({action,detail});
        const base={field:detail.field,visit:detail.visit};
        if(action==="result-start") return {...base,status:"receiving"};
        if(action==="result-chunk") return {...base,status:"chunk",offset:detail.offset+detail.text.length};
        return {...base,status:"accepted",sha256:packet.receipt.resultSha256};
    }},scope,packet,hash);
    cases.push(steps);
}
assert.equal(cases.length,14);
assert.throws(()=>submitPhotometryReadback({request(){throw Error("DISPATCHED");}},
    {...scope,request:"x".repeat(32)},packets[0],hash),/PHOTO_RESULT_SCOPE/);
fs.writeFileSync(output,JSON.stringify({scope,cases},null,2)+"\n",{flag:"wx"});
