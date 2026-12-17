"use strict";
const vm=require("node:vm");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const assert=require("node:assert/strict");
const sha=value=>crypto.createHash("sha256").update(value).digest("hex");
const scope={operation:"BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",reservation:"4b243fb0-d21e-4e31-bd70-cefb4bc075cd",
    session:2,request:"fixture-terminal",subjectSha256:"b".repeat(64)};
const root="O:/fixture/"+scope.reservation;
const nonce="a".repeat(32);
const consent={invocation:"fixture-M20",startSha256:"1".repeat(64)};
const baselineRaw=Buffer.from("custodied XISF");
const pin=(objectId,bytes)=>({objectId:"ntfs:"+"0".repeat(16)+":"+objectId.repeat(32),
    sha256:sha(bytes),byteLength:bytes.length});
const baseline=pin("a",baselineRaw),after=pin("b",baselineRaw),consolePin=pin("c",Buffer.from("diagnostic"));
const m20=Object.freeze({...scope,field:"M20",invocation:consent.invocation,source:baseline,after,
    console:consolePin,attempted:true,validModel:false,treatmentPublished:false,startOrdinal:11,endOrdinal:12});
let opened=0,closed=0,revoked=false,mutated=false;
class File {
    openForReading(name){assert.equal(name,root+"/stage-2-after.xisf");opened++;this.isOpen=true;}
    get size(){return baselineRaw.length;}
    read(){return mutated ? Buffer.alloc(baselineRaw.length) : baselineRaw;}
    close(){this.isOpen=false;closed++;}
}
class Hash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>sha(bytes)};}
}
const env=vm.createContext({File,DataType_ByteArray:1,CryptographicHash:Hash,
    bindZtfScientificHooks(){
        return {parent:{attestModelAttempt(){return m20;}},close(){}};
    },
    bindZtfIdentityExport(){return ()=>{throw Error("UNEXPECTED_IDENTITY");};}
});
for(const f of ["lettura_pjsr.js","m20_capture.js","host_configurato.js"])
    vm.runInContext(fs.readFileSync(path.join(__dirname,f),"utf8"),env);
const row=endpoint=>({endpoint});
const config={nonce,confirmation:row("confirmation"),liveAdmission:row("admission"),channels:{
    terminal:"terminal",xspd:"xspd",gaia:row("gaia"),orion:row("orion"),
    spfc:{Orion:row("spfc-orion"),M20:row("spfc-m20")},mars:{Orion:row("mars-orion"),M20:row("mars-m20")},
    identity:{Orion:row("identity-orion"),M20:row("identity-m20")}
}};
const plan={nonce,scope,endpoint:"terminal",xspdEndpoint:"xspd",
    fields:{Orion:{invocation:"fixture-Orion"},M20:{invocation:consent.invocation,
        spfc:{outputXisf:root+"/stage-2-calibrated.xisf"}}}};
function setup(){
    const host=env.bindZtfConfiguredHost(root,{},{
        assertPinnedInputs:()=>true,assertCurrentAdmission:()=>!revoked,
        assertM20Continuation:(_,value)=>value.startSha256===consent.startSha256
    },config);
    assert.equal(host.parent.assertPinnedInputs(scope,plan),true);
    return host;
}
let denied=0;
function refuses(error,action){
    assert.throws(action,{message:error});
    denied++;
}
const host=setup();
refuses("ZTF_CONFIGURED_M20_ATTEMPT",()=>host.parent.collectM20(scope,{baseline,attempt:m20},consent));
const attempt=host.parent.attestModelAttempt(scope,{field:"M20"},m20);
refuses("ZTF_M20_CAPTURE_AUTHORITY",()=>host.parent.collectM20(scope,{baseline,attempt},consent));
assert(host.parent.assertM20Continuation(scope,consent));
refuses("ZTF_CONFIGURED_M20_ATTEMPT",()=>host.parent.collectM20(scope,{baseline,attempt:{...attempt}},consent));
refuses("ZTF_M20_CAPTURE_AUTHORITY",()=>host.parent.collectM20(scope,{baseline,attempt},{...consent,startSha256:"2".repeat(64)}));
assert.equal(opened,0);
const proof=host.parent.collectM20(scope,{baseline,attempt},consent);
assert.equal(proof.claim.artifacts.after.objectId,after.objectId);
assert.equal(proof.claim.artifacts.console.objectId,consolePin.objectId);
assert.equal(proof.claim.startOrdinal,11);
assert.equal(proof.claim.endOrdinal,12);
refuses("ZTF_M20_CAPTURE_AUTHORITY",()=>host.parent.collectM20(scope,{baseline,attempt},consent));
host.close();
const second=setup();
second.parent.assertM20Continuation(scope,consent);
second.parent.attestModelAttempt(scope,{field:"M20"},m20);
revoked=true;
refuses("ZTF_M20_CAPTURE_AUTHORITY",()=>second.parent.collectM20(scope,{baseline,attempt},consent));
revoked=false;
mutated=true;
refuses("ZTF_M20_CAPTURE_AFTER_PIN",()=>second.parent.collectM20(scope,{baseline,attempt},consent));
second.close();
assert.equal(denied,7);
assert.equal(opened,closed);
console.log(JSON.stringify({retainedAttemptAccepted:true,negativeControls:denied,opened,closed,
    pjsrFileSimulated:true,nativeAdmission:false,pixInsightStarted:false}));