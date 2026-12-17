"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const crypto=require("node:crypto");
const source=fs.readFileSync(path.join(__dirname,"capture.js"));
const realm=vm.createContext({Uint8Array});
vm.runInContext(source.toString("utf8"),realm);
const create=realm.createCenteredDrizzleCapture;
const hash=x=>crypto.createHash("sha256").update(x).digest("hex");
const context={childPid:271,childCreationFiletime:"134391688979084669",reservation:"synthetic",
               descriptorSha256:hash("synthetic-descriptor")};
const endpoint="identity-a-float32.integration.f32le";
function test(scenario) {
    const files=new Map();
    let closes=0;
    let seenViews=0;
    let token="owned-handle";
    const state=JSON.stringify(context);
    const output=Buffer.alloc(scenario==="short-plane"?16380:16384,1);
    const sentinel=Buffer.from([0,0,128,63,0,0,0,128,0,0,0,62]);
    if (scenario==="reversed-endian")
        sentinel.reverse();
    if (scenario==="existing") files.set(endpoint,Buffer.alloc(16384));
    const io={
        hash,exists:leaf=>files.has(leaf),
        writeOnce:(leaf,bytes)=>{
            assert(!files.has(leaf));
            files.set(leaf,Buffer.from(bytes));
            if (scenario==="tampered-readback") files.get(leaf)[0]=2;
            if (scenario==="replaced-after-write") token="replacement";
        },
        read:leaf=>files.get(leaf)
    };
    const ownership={
        verifyProcess:()=>scenario!=="foreign-process",
        findView:(ctx,id)=>{
            seenViews++;
            return {id,contextJson:scenario==="foreign-view"?state+" ":state,stableToken:token,
                handle:{isNull:false,mainView:{fullId:id,image:{
                    width:64,height:64,numberOfChannels:1,isReal:true,
                    bitsPerSample:scenario==="wrong-bits"?64:32,pixelData:()=>output}}}};
        },
        sameView:(ctx,id,expected)=>token===expected,
        closeView:()=>{closes++;}
    };
    const layout={observe:()=>({contextJson:scenario==="foreign-layout"?state+" ":state,
        bitsPerSample:32,numberOfChannels:1,width:3,height:1,byteData:sentinel})};
    const run=()=>{
        const adapter=create(context,{io,ownership,layout});
        if (scenario==="no-capture-before-close") {
            adapter.closeOwned("owned");
            return;
        }
        const saved=adapter.capture("owned",scenario==="unsafe-leaf"?"../plane.f32le":endpoint);
        assert.equal(saved.sha256,hash(output));
        if (scenario==="replaced-before-close") token="replacement";
        if (scenario==="changed-before-close") files.get(endpoint)[0]=4;
        adapter.closeOwned("owned");
    };
    if (scenario==="success") {
        run();
        assert.equal(seenViews,1);
        assert.equal(closes,1);
        return "CAPTURED_AND_CLOSED";
    }
    let reason;
    assert.throws(run,err=>{reason=err.message; return true;});
    assert.equal(closes,0);
    return reason;
}
const results={};
for (const key of ["success","foreign-process","foreign-layout","reversed-endian","foreign-view",
    "wrong-bits","short-plane","existing","tampered-readback","replaced-after-write","replaced-before-close",
    "changed-before-close","unsafe-leaf","no-capture-before-close"])
    results[key]=test(key);
console.log(JSON.stringify({schema:"BKL046_CENTERED_DRIZZLE_RAW_CAPTURE_MOCK_V1",
    adapterSha256:hash(source),results,nativeExecutions:0,liveCaptureQualified:false,
    scientificClosures:0,admissionRequested:false}));
