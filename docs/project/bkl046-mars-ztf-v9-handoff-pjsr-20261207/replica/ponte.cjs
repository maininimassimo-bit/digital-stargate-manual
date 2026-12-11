"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");

const [directory,scenario,endpoint]=process.argv.slice(2);
const accepted=[];
class SandboxFile {
    openForReadWrite(name){this.fd=fs.openSync(name,"r+");}
    read(type,size){
        assert.equal(type,1);
        const data=Buffer.alloc(size);
        for(let offset=0;offset<size;){
            const count=fs.readSync(this.fd,data,offset,size-offset,null);
            if(count===0) return data.subarray(0,offset);
            offset+=count;
        }
        if(size>4 && data[0]===123) {
            const value=JSON.parse(data.toString("ascii"));
            if(value.result && value.result.exportPin) accepted.push(value.result.exportPin.objectId);
        }
        return data;
    }
    write(data){assert.equal(fs.writeSync(this.fd,data),data.length);}
    flush(){}
    close(){fs.closeSync(this.fd);}
}

const context=require("node:vm").createContext({File:SandboxFile,DataType_ByteArray:1,
    ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
const packaged=fs.readFileSync(require.resolve("./candidata-pjsr.js"),"utf8");
require("node:vm").runInContext(packaged,context);
const bridge=fs.readFileSync(path.join(__dirname,"..","handoff.js"),"utf8");
require("node:vm").runInContext(bridge,context);
context.FileInfo=class {constructor(name){this.size=fs.statSync(name).size;}};
context.File.readFile=name=>fs.readFileSync(name);
context.CryptographicHash=class {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
};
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
const exactBundle="6cef69a1bf4179ea54807d35599328cb0f8c14dd771792d69f663fd181db67f4";
assert.equal(sha(fs.readFileSync(require.resolve("./bundle-pjsr.js"))),exactBundle);

const {bindZtfSpectralExports}=require("./esporta.js");
const {configureZtfWorkingXspd}=require("./profilo.js");
const hashBytes=value=>crypto.createHash("sha256").update(value).digest("hex");
const io={exists:fs.existsSync,size:leaf=>fs.statSync(leaf).size,read:fs.readFileSync,hashBytes};
const reservation=path.basename(directory);
const prefix=directory.replace(/\\/g,"/")+"/";
const fragment=prefix+"ztf-fragment.xspd";
const lookup={baseline:"factory.xspd",merged:"merged.xspd",altered:"altered.xspd"};
let merged=false;
class Filter {
    static Task_ExportXML=1;
    static Task_MergeXML=2;
    executeGlobal(){
        if(this.task===Filter.Task_MergeXML){
            assert.equal(this.path,fragment);
            merged=true;
            return true;
        }
        assert.equal(this.task,Filter.Task_ExportXML);
        const altered=scenario==="qeDrift" && this.path.endsWith("stage-2-after-spfc.xspd");
        const selected=merged ? altered?"altered":"merged" : "baseline";
        fs.writeFileSync(this.path,fs.readFileSync(prefix+lookup[selected]),{flag:"wx"});
        return true;
    }
}


function simulate(mode) {
    const scope={subjectSha256:"8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9",
        operation:"BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",request:"fixture",
        reservation,session:2};
    const descriptor="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7";
    const terminalEndpoint=endpoint.slice(0,-32)+crypto.randomBytes(16).toString("hex");
    const plan={scope,nonce:"3".repeat(32),launchDescriptorSha256:descriptor,endpoint:terminalEndpoint,xspdEndpoint:endpoint,xspd:{slot:221,reservation,directory:prefix,fragment,fragmentSha256:hashBytes(io.read(fragment))},
        gaiaCones,gaiaDatabasePaths,fields:{}};
    for(const field of ["Orion","M20"])
        plan.fields[field]={invocation:field.toLowerCase()+"-fixture",spfc:{field,inputFitsSha256:pin[field],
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
            if (mode!=="gaiaBitsAbsent")
                this.databaseSpectrumBits=mode==="gaiaBitsDifferent" ||
                    (mode==="gaiaBitsDrift" && counters.gaiaInfo===2)?16:8;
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
        captureSpfc(item,hooks){
            counters.calls.push("SPFC:"+item.field);
            hooks.assertEffectiveSpectra(item,{});
            if(mode!=="xspdMissingAfter") hooks.assertEffectiveSpectra(item,{});
            return item;
        },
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
                    if (value.schema==="BKL046_ZTF_ORION_TREATMENT_CLAIM_V2") treatmentPin=value.treatmentSha256;
                    ++counters.pipeSends;
                },
                receiveAcceptance() {
                    if (wire.length===1) {
                        const claim=JSON.parse(wire[0]);
                        assert.equal(claim.gaiaSha256,counters.gaiaPin.sha256);
                        assert.equal(claim.gaiaBytes,counters.gaiaPin.byteLength);
                        const expectedClaim = mode==="orionProofWrongGaia" ?
                            canon({...claim,gaiaSha256:"0".repeat(64)}) : wire[0];
                        const raw=canon({...original,schema:"BKL046_ZTF_ORION_TREATMENT_PROOF_V2",
                            claimSha256:sha(expectedClaim),treatmentSha256:claim.treatmentSha256,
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
        assertAuthorizedHandoff(scope,proof){return proof.bindingSha256===plan.signedBindingSha256 && proof.root===prefix.slice(0,-1);},
        assertPinnedInputs(){return mode!=="inputChanged";},
        assertM20Continuation(binding,token){return mode!=="lostM20" && token.startSha256===m20Start;},
        gaiaClass(){return Gaia;},
        attestGaia(_,observed,evidence){
            counters.gaiaAttested++;
            assert.equal(observed.before.paths.length,4);
            assert.equal(observed.after.paths.length,4);
            assert.equal(observed.before.spectrumBits,8);
            assert.equal(observed.after.spectrumBits,8);
            assert.equal(observed.cones.length,17);
            assert.ok(observed.cones.every(cone=>cone.withFiniteSpectrum===1));
            const record=JSON.parse(evidence);
            assert.equal(record.request,scope.request);
            assert.equal(record.reservation,scope.reservation);
            assert.equal(record.session,scope.session);
            assert.equal(record.descriptorSha256,plan.launchDescriptorSha256);
            assert.equal(record.nonce,plan.nonce);
            assert.equal(record.invocation,plan.fields.Orion.invocation);
            assert.deepEqual(record.cones.map(cone=>cone.withFiniteSpectrum),new Array(17).fill(1));
            let capture=make("gaia",evidence);
            if (mode==="gaiaCaptureForeignRequest") {
                const foreign={...record,request:"foreign"};
                capture={...capture,sha256:sha(JSON.stringify(foreign))};
            }
            if (mode==="gaiaCaptureWrongLength") capture.byteLength++;
            if (mode==="gaiaCaptureMissing") capture=null;
            counters.gaiaPin=capture;
            return result({catalogProfileVerified:true,queryCones:observed.cones.length,capture});
        },
        prepareSpectralProfile(){
            counters.xspdInit=(counters.xspdInit||0)+1;
            return mode==="xspdMismatchedFilter"?{...xspd,grayFilterName:"other"}:xspd;
        },
        readSpectralProfile(binding,original){
            counters.xspdReads=(counters.xspdReads||[]).concat(binding.field+":"+binding.phase);
            assert.equal(original.semanticCatalogSha256,xspd.semanticCatalogSha256);
            if(mode==="xspdQeDrift" && binding.field==="M20" && binding.phase==="after"){
                assert.equal(verifyProfile("live",{...exportsForTest,after:evidence.altered,receipt:storedXspd}).error,
                    "ZTF_PROFILE_CATALOG_READBACK");
                return null;
            }
            if(mode==="ok"){
                assert.equal(verifyProfile("live",{...exportsForTest,after:evidence.regenerated,receipt:storedXspd}).proof,true);
            }
            return {...binding,...xspd,session:mode==="xspdWrongSession"?binding.session+1:binding.session};
        },
        spfcHooks(){return {assertEffectiveSpectra(){return true;}};},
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
    const runtime={io,FilterManager:Filter,openLocalPipe:lib.openLocalPipe,remainsIsolated:(slot,id)=>slot===221&&id===reservation};
    const root=prefix.slice(0,-1);
    const binding={...scope,entrySha256:sha(packaged),workRoot:root,descriptorSha256:descriptor,
        nonce:plan.nonce,endpoint:plan.endpoint,xspdEndpoint:plan.xspdEndpoint,profileSlot:221,
        invocations:{Orion:plan.fields.Orion.invocation,M20:plan.fields.M20.invocation}};
    const byteBinding=JSON.stringify(binding);
    plan.signedBindingSha256=sha(byteBinding);
    const bytePlan=JSON.stringify(plan);
    const receipt={root,entrySha256:binding.entrySha256,
        bindingSha256:plan.signedBindingSha256,resolvedPlanSha256:sha(bytePlan)};
    const names={lib:path.join(root,"candidata-pjsr.js"),binding:path.join(root,"piano-firmato.json"),plan:path.join(root,"piano-risolto.json")};
    for(const [name,bytes] of [[names.lib,packaged],[names.binding,byteBinding],[names.plan,bytePlan]]) {
        fs.writeFileSync(name,bytes,{flag:"wx"});
    }
    if(scenario==="ordinary"){
        for(const [name,message,original] of [
            [names.binding,"ZTF_HANDOFF_FILE_PIN:piano-firmato.json",byteBinding],
            [names.plan,"ZTF_HANDOFF_FILE_PIN:piano-risolto.json",bytePlan],
            [names.lib,"ZTF_HANDOFF_FILE_PIN:candidata-pjsr.js",packaged],
        ]){
            fs.appendFileSync(name," ");
            assert.throws(context.bindCustodiedZtfHandoff(receipt,host,parent,runtime),{message});
            fs.writeFileSync(name,original);
        }
        assert.throws(context.bindCustodiedZtfHandoff(receipt,host,
            {...parent,assertAuthorizedHandoff:()=>false},runtime),{message:"ZTF_HANDOFF_ADMISSION"});
        assert.throws(context.bindCustodiedZtfHandoff(receipt,host,
            {...parent,assertCurrentAdmission:()=>false},runtime),{message:"ZTF_HANDOFF_ADMISSION"});
        assert.equal(counters.opened,0);
    }
    return {counters,execute:context.bindCustodiedZtfHandoff(receipt,host,parent,runtime)};
}


const fixture=simulate("entry");
let status="accepted";
try{
    assert.equal(fixture.execute().m20,"NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING");
    assert.equal(fixture.counters.pipeSends,5);
    assert.throws(fixture.execute,{message:"ZTF_HANDOFF_REPLAY"});
}catch(error){
    status=error.message;
}
if(scenario!=="ordinary"){
    assert.deepEqual(fixture.counters.calls,["Gaia","SPFC:Orion","MGC:Orion","apply:Orion","SPFC:M20"]);
    assert.equal(fixture.counters.pipeSends,3);
}
process.stdout.write(JSON.stringify({status,accepted})+"\n");
