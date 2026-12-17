"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const context=require("node:vm").createContext({});
const packaged=fs.readFileSync(require.resolve("./candidata-pjsr.js"),"utf8");
require("node:vm").runInContext(packaged,context);
const lib=context.MarsZtfComponents;
const bindZtfPjsrAttempt=context.bindZtfPjsrAttempt;
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const canon=value=>JSON.stringify(Object.fromEntries(Object.keys(value).sort().map(key=>[key,value[key]])));
const referenceBytes=fs.readFileSync(require.resolve("./riferimento-orientamento.json"));
assert.equal(sha(referenceBytes),"f91aa4e7ddeef5c10cc1aabbf1808cef700bc62fc811c75ee5a7523e532a1725");
const subject=JSON.parse(referenceBytes);
const coneBytes=fs.readFileSync(require.resolve("./geometria-coni.json"));
assert.equal(sha(coneBytes),"16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740");
const gaiaCones=JSON.parse(coneBytes);
const gaiaDatabasePaths=Object.freeze([1,2,3,4].map(number=>
    "U:/coordinatore-r4-bkl046/Gaia-DR3-SP-PixInsight-small-1.0.0/gdr3sp-1.0.0-s-0"+number+".xpsd"));
const pin=Object.fromEntries(Object.entries(subject.fields).map(([field,row])=>[field,row.input.sha256]));
const exactBundle="9256640ca12cb0137c696690e5998f7b0ce35e51b99d499a04b9ac523d57a26a";
assert.equal(sha(fs.readFileSync(require.resolve("./bundle-pjsr.js"))),exactBundle);

function simulate(mode) {
    const scope={subjectSha256:"4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994",
        operation:"BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",request:"fixture",
        reservation:"5e655438-47bd-4c89-b728-a9009e805bbb",session:1};
    const plan={scope,nonce:"b".repeat(32),launchDescriptorSha256:sha("fixture"),endpoint:"fixture-endpoint",
        gaiaCones,gaiaDatabasePaths,fields:{}};
    for(const field of ["Orion","M20"])
        plan.fields[field]={invocation:field+"-invocation",spfc:{field,inputFitsSha256:pin[field],
            reference:{input:{sha256:pin[field]}},grayFilterName:"BKL046 ZTF r SVO Relative v1",deviceQECurveName:"Ideal QE curve"}};
    const counters={opened:0,closed:0,calls:[],pipeSends:0,gaiaInfo:0,gaiaSearch:0,gaiaAttested:0};
    function Gaia(){}
    Gaia.DataRelease_3_SP=4;
    Gaia.sources_ra=0;
    Gaia.sources_dec=1;
    Gaia.sources_magG=2;
    Gaia.sources_flux=3;
    Gaia.prototype.executeGlobal=function(){
        assert.equal(this.dataRelease,Gaia.DataRelease_3_SP);
        if(this.command==="get-info"){
            counters.gaiaInfo++;
            this.isValid=true;
            this.databaseHasMeanSpectrumData=true;
            this.databaseFilePaths=[...gaiaDatabasePaths];
            this.databaseSpectrumStart=336;
            this.databaseSpectrumStep=2;
            this.databaseSpectrumCount=mode==="gaiaGridDifferent"?342:343;
            if(mode==="gaiaDifferentRoot" || (mode==="gaiaProfileDrift" && counters.gaiaInfo===2)){
                this.databaseFilePaths[0]=this.databaseFilePaths[0].replace(/^U:/,"K:");
            }
            return true;
        }
        assert.equal(this.command,"search");
        counters.gaiaSearch++;
        this.sources=[[this.centerRA,this.centerDec,10,new Array(343).fill(1)]];
        return true;
    };
    const wire=[];
    const make=(key,data=key)=>({objectId:"ntfs:"+"0".repeat(16)+":"+sha(key).slice(0,32),
        sha256:sha(data),byteLength:Buffer.byteLength(data)});
    const result=data=>({...scope,...data});
    const original = {...scope}; delete original.subjectSha256;
    Object.assign(original,{descriptorSha256:plan.launchDescriptorSha256,nonce:plan.nonce,field:"Orion",invocation:plan.fields.Orion.invocation});
    let channel=null, m20Start=null, proofHash=null, grantHash=null, treatmentPin=null;
    const host={
        ...lib,
        captureGaia(...args){counters.calls.push("Gaia");return lib.captureGaia(...args);},
        captureSpfc(item){counters.calls.push("SPFC:"+item.field);return item;},
        invokeModel(item){counters.calls.push("MGC:"+item.field);return {field:item.field};},
        applyOrion(item){counters.calls.push("apply:"+item.field);return {artifact:make("treated")};},
        openLocalPipe(endpoint) {
            assert.equal(endpoint,plan.endpoint);
            ++counters.opened;
            channel={
                send(raw) {
                    const value=JSON.parse(raw);
                    if(value.schema==="BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V2"){
                        assert.equal(value.receiptSha256,counters.expectedReceiptSha);
                        counters.receiptRead=true;
                    }
                    wire.push(raw);
                    if (value.schema==="BKL046_ZTF_ORION_TREATMENT_CLAIM_V1") treatmentPin=value.treatmentSha256;
                    ++counters.pipeSends;
                },
                receiveAcceptance() {
                    if (wire.length===1) {
                        const claim=JSON.parse(wire[0]);
                        const raw=canon({...original,schema:"BKL046_ZTF_ORION_TREATMENT_PROOF_V1",
                            claimSha256:sha(wire[0]),treatmentSha256:claim.treatmentSha256,
                            treatmentBytes:claim.treatmentBytes,comparedPixels:9461760,wcsSamples:1089});
                        proofHash=sha(raw);
                        return raw;
                    }
                    const m20={...original,field:"M20",invocation:plan.fields.M20.invocation,sequence:2,
                        orionProofSha256:proofHash,treatmentSha256:treatmentPin};
                    if (wire.length===2) {
                        const ack=JSON.parse(wire[1]); assert.equal(ack.proofSha256,proofHash);
                        const raw=canon({...m20,schema:"BKL046_ZTF_M20_CONTINUATION_GRANT_V1"});
                        grantHash=sha(raw);
                        return raw;
                    }
                    if(wire.length===4) {
                        const claim=JSON.parse(wire[3]);
                        assert.equal(claim.schema,"BKL046_ZTF_M20_TERMINAL_CLAIM_V2");
                        assert.equal(claim.continuationStartSha256,m20Start);
                        assert.equal(claim.invocation,plan.fields.M20.invocation);
                        assert.equal(claim.artifacts.before.sha256,claim.artifacts.after.sha256);
                        assert.equal(claim.artifacts.before.byteLength,claim.artifacts.after.byteLength);
                        assert.equal(new Set(Object.values(claim.artifacts).map(row=>row.objectId)).size,3);
                        const {operation,request,reservation,session,invocation,field,nonce,descriptorSha256,
                            continuationStartSha256}=claim;
                        const receipt=canon({operation,request,reservation,session,invocation,field,nonce,descriptorSha256,
                            continuationStartSha256,schema:"BKL046_ZTF_M20_TERMINAL_RECEIPT_V2",
                            claimSha256:mode==="badTerminalAck"?"0".repeat(64):sha(wire[3]),
                            outcome:mode==="missingDiagnostic"?"INCONCLUSIVE_MISSING_DIAGNOSTIC":
                                "NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"});
                        counters.expectedReceiptSha=sha(receipt);
                        return receipt;
                    }
                    const ack=JSON.parse(wire[2]); assert.equal(ack.grantSha256,grantHash);
                    const start=canon({...m20,grantSha256:grantHash,schema:"BKL046_ZTF_M20_CONTINUATION_START_V1"});
                    m20Start=sha(start);
                    return mode==="changedStart" ? start.replace(treatmentPin,"0".repeat(64)) : start;
                },
                close(){++counters.closed;if(mode==="closeAlsoFails")throw Error("CLOSE_EXCEPTION");}
            };
            return channel;
        }
    };
    const parent={
        assertCurrentAdmission(){return mode!=="held" && !(mode==="gaiaAdmissionLost" && counters.gaiaSearch>=5);},
        assertPinnedInputs(){return mode!=="inputChanged";},
        assertM20Continuation(binding,token){return mode!=="lostM20" && token.startSha256===m20Start;},
        gaiaClass(){return Gaia;},
        attestGaia(_,observed){
            counters.gaiaAttested++;
            assert.equal(observed.before.paths.length,4);
            assert.equal(observed.after.paths.length,4);
            assert.equal(observed.cones.length,17);
            assert.ok(observed.cones.every(cone=>cone.withFiniteSpectrum===1));
            return result({catalogProfileVerified:true,queryCones:observed.cones.length,capture:make("gaia")});
        },
        spfcHooks(){return {};},
        attestSpfc(_,field,capture){
            return result({field,stage:"POST_SPFC_BEFORE_MGC",activeFilter:capture.grayFilterName,activeQe:capture.deviceQECurveName,
                verifiedDnMapping:true,effectiveResponseVerified:true,baseline:field==="M20"&&mode==="m20BaselineAlias"?make("Orionbase"):make(field+"base")});
        },
        attestIdentityExport(_,arg){return result({field:arg.field,stage:"POST_SPFC_BEFORE_MGC",source:arg.pin,
            artifact:make(arg.field+"identity"),matchesEncoding:true});},
        modelDescriptor(_,arg){return {field:arg.field,atlasSha256:arg.atlasSha256,step:{grayMARSFilter:arg.channel}};},
        assertModelReference(){return mode!=="wrongModelReference";},
        mgcHooks(){return {};},
        attestModelAttempt(_,arg,raw){return result({field:raw.field,atlasSha256:arg.atlasSha256,channel:arg.channel,
            source:arg.baseline,attempted:true,validModel:raw.field==="Orion",model:raw.field==="Orion"?make("model"):null,treatmentPublished:false});},
        orionWorkingCopy(){return {objects:{},hooks:{}};},
        attestTreatment(_,arg,product){return result({field:arg.field,source:arg.baseline,artifact:product.artifact});},
        assertOrionReadyForPublication(){return mode!=="orionUnheld";},
        hashAscii:sha,
        attestOrion(){return result({field:"Orion",sameOriginalCustody:true});},
        collectM20(_,arg,token){
            assert.equal(token.startSha256,m20Start);
            if(mode==="closeAlsoFails") throw Error("ORIGINAL_TERMINAL_FAILURE");
            const console=mode==="m20ConsoleAlias"?arg.baseline:make("console");
            const after=make("m20-after","M20base");
            const bytes=({objectId,sha256,byteLength})=>({objectId,sha256,byteLength});
            return {console,after,claim:{attempted:true,modelValid:mode==="falseAttempt",
                treatmentPublished:false,unexpectedModelFile:false,startOrdinal:8,endOrdinal:9,
                artifacts:{before:bytes(mode==="badCustody"?make("not-original","M20base"):arg.baseline),
                    after:bytes(after),console:bytes(console)}}};
        }
    };
    return {counters,execute:bindZtfPjsrAttempt(plan,host,parent)};
}

const ok=simulate("ok");
assert.equal(ok.execute().m20,"NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING");
assert.deepEqual(ok.counters.calls,["Gaia","SPFC:Orion","MGC:Orion","apply:Orion","SPFC:M20","MGC:M20"]);
assert.deepEqual([ok.counters.opened,ok.counters.closed,ok.counters.pipeSends],[1,1,5]);
assert.equal(ok.counters.receiptRead,true); assert.throws(ok.execute,/ZTF_PJSR_ATTEMPT_REPLAY/);
assert.deepEqual([ok.counters.gaiaInfo,ok.counters.gaiaSearch,ok.counters.gaiaAttested],[2,17,1]);
const gaiaFailures=[
    ["gaiaDifferentRoot","GAIA_CONFIGURED_FILES_DIFFER",0,1],
    ["gaiaGridDifferent","GAIA_SPECTRAL_GRID_DIFFERS",0,1],
    ["gaiaProfileDrift","GAIA_CONFIGURED_FILES_DIFFER",17,2],
    ["gaiaAdmissionLost","ADMISSION_LOST",5,1]
];
for(const [mode,error,searched,info] of gaiaFailures){
    const fixture=simulate(mode);
    assert.throws(fixture.execute,new RegExp(error));
    assert.deepEqual(fixture.counters.calls,["Gaia"]);
    assert.deepEqual([fixture.counters.gaiaSearch,fixture.counters.gaiaInfo,fixture.counters.gaiaAttested,
                      fixture.counters.opened,fixture.counters.pipeSends],[searched,info,0,0,0]);
}
const inconclusive=simulate("missingDiagnostic");
assert.equal(inconclusive.execute().m20,"INCONCLUSIVE_OR_UNEXPECTED_RETAIN_EVIDENCE");
assert.deepEqual([inconclusive.counters.opened,inconclusive.counters.closed,inconclusive.counters.pipeSends],[1,1,5]);
const failures=[
    ["held","ADMISSION_LOST",0],["inputChanged","INPUTS_UNVERIFIED",0],
    ["wrongModelReference","MODEL_REFERENCE_DIFFERS",2],["orionUnheld","ORION_NOT_IN_CUSTODY",4],
    ["changedStart","M20_START_DIFFERS",4],["lostM20","M20_CONTINUATION_LOST",4],
    ["closeAlsoFails","ORIGINAL_TERMINAL_FAILURE",6],
    ["badTerminalAck","M20_TERMINAL_JS_RECEIPT_DIFFERS",6],
    ["badCustody","M20_CAPTURE_DIFFERS",6],["falseAttempt","M20_CAPTURE_DIFFERS",6],
    ["m20BaselineAlias","MARS_ARTIFACT_ALIAS:M20:baseline:Orion:baseline",5],
    ["m20ConsoleAlias","M20_TERMINAL_JS_ALIAS",6]
];
for(const [mode,error,count] of failures){
    const fixture=simulate(mode);
    assert.throws(fixture.execute,new RegExp(error));
    assert.equal(fixture.counters.calls.length,count);
    assert.equal(fixture.counters.opened,fixture.counters.closed);
    if(["badCustody","m20ConsoleAlias","m20BaselineAlias"].includes(mode))
        assert.equal(fixture.counters.pipeSends,3);
    assert.throws(fixture.execute,/ZTF_PJSR_ATTEMPT_REPLAY/);
}
console.log(JSON.stringify({schema:"BKL046_MARS_ZTF_PJSR_DRIVER_FIXTURE_V1",
    driverSha256:sha(fs.readFileSync(require.resolve("./chiamante.js"))), bundleSha256:exactBundle, combinedSha256:sha(packaged),
    successfulSequence:ok.counters.calls,negativeCases:failures.map(row=>row[0]),gaiaNegativeCases:gaiaFailures.map(row=>row[0]),realGaiaImplementation:true,gaiaProcessSimulated:true,
    terminalClaimSentOnOriginalChannel:true,terminalReadbackSent:true,noDiagnosticRemainedInconclusive:true,realComponentSequenceAndProtocol:true,nativeHostSimulated:true,nativeExecutions:0,admissionRequested:false},null,2));