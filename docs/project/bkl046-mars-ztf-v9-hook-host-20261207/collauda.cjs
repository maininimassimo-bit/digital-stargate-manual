"use strict";
const vm=require("node:vm");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const assert=require("node:assert/strict");
const sha=value=>crypto.createHash("sha256").update(value).digest("hex");
class Hash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>sha(bytes)};}
}
const env=vm.createContext({CryptographicHash:Hash,ByteArray:{stringToUTF8:x=>Buffer.from(x,"utf8")},Gaia:class{}});
for(const f of ["gaia_hooks.js","spfc_hooks.js","spfc_trasporto.js","mars_hooks.js",
    "trasporto_scientifico.js","scientific_hooks.js"])
    vm.runInContext(fs.readFileSync(path.join(__dirname,f),"utf8"),env);
const prefix="\\\\.\\pipe\\BKL046-MARS-PIPE-";
const nonce="e".repeat(32);
const token="a".repeat(64);
const atlas="ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19";
const scope={operation:"BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",request:"fixture-host-v9",
    reservation:"4b243fb0-d21e-4e31-bd70-cefb4bc075cd",session:2,subjectSha256:"b".repeat(64)};
const root="O:/scratch/"+scope.reservation;
const fields=["Orion","M20"];
const artifact=id=>({sha256:sha(id),byteLength:32,objectId:id});
const channels=new Map();
function make(protocol,field){
    const material="BKL046-ZTF-"+protocol+":"+(field?field+":" : "")+nonce;
    const endpoint=prefix+sha(material).slice(0,32);
    channels.set(endpoint,{protocol,field});
    return {endpoint,tokenSha256:sha(token)};
}
const gaiaPin=make("GAIA");
const spfcPins=Object.fromEntries(fields.map(field=>[field,make("SPFC",field)]));
const marsPins=Object.fromEntries(fields.map(field=>[field,make("MARS",field)]));
const plan={scope,nonce,endpoint:prefix+"1".repeat(32),xspdEndpoint:prefix+"2".repeat(32),fields:{}};
for(const [field,i] of fields.map((x,i)=>[x,i+1]))
    plan.fields[field]={invocation:"fixture-"+field,
        spfc:{field,inputFitsSha256:sha(field+"-fits"),inputFits:root+"/"+field+".fits",
            outputXisf:root+"/stage-"+i+"-calibrated.xisf",grayFilterName:"BKL046 ZTF r SVO Relative v1",
            deviceQECurveName:"Ideal QE curve"}};
const opened=[],frames=[],closed=[];
let active=true, m20=false, verifySpfc=true;
const library={openLocalPipe(endpoint){
    const {protocol,field}=channels.get(endpoint);
    opened.push(endpoint);
    let frame=[];
    return {
        send(raw){frame.push(raw);},
        receiveAcceptance(){
            const header=JSON.parse(frame.shift());
            const data=frame.join("");
            frame=[];
            assert.equal(header.sha256,sha(data));
            if(protocol==="GAIA")return JSON.stringify({schema:"BKL046_ZTF_GAIA_HELD_V1",token,
                catalogProfileVerified:true,queryCones:17,capture:{objectId:"ntfs:"+"0".repeat(16)+":"+"0".repeat(32),
                sha256:sha(data),byteLength:data.length}});
            const {action,scope:wire,detail}=JSON.parse(data);
            assert.equal(wire.field,field);
            assert.equal(wire.reservation,scope.reservation);
            assert(!("subjectSha256" in wire));
            const chosen=plan.fields[field];
            if(protocol==="SPFC")assert.equal(wire.inputSha256,chosen.spfc.inputFitsSha256);
            else assert.equal(wire.invocation,chosen.invocation);
            frames.push([protocol,field,action]);
            const baseline=artifact(field+"-baseline");
            let result=true;
            if(action==="hold")result=baseline;
            if(action==="readback" && protocol==="SPFC")
                result={field,xisfSha256:baseline.sha256,verifiedProperties:7,baseline};
            if(action==="descriptor")result={scope:wire,atlasSha256:atlas,step:{grayMARSFilter:"R"},
                inputXisf:chosen.spfc.outputXisf,outputXisf:chosen.spfc.outputXisf.replace("calibrated","model")};
            if(action==="readback" && protocol==="MARS"){
                assert.equal(detail.observation.field,field);
                result={field,source:baseline,atlasSha256:atlas,channel:"R",
                    attempted:true,treatmentPublished:false,validModel:field==="Orion",nativeReason:null};
            }
            return JSON.stringify({schema:"BKL046_ZTF_"+protocol+"_REPLY_V1",seq:header.seq,token,
                requestSha256:header.sha256,result});
        },
        close(){closed.push(endpoint);}
    };
}};
const options={root,gaiaPin,spfcPins,marsPins,otherEndpoints:[prefix+"3".repeat(32)],
    artifactIO:{readPin(){throw Error("FIXTURE_ARTIFACT_READ");},writeOnce(){throw Error("FIXTURE_ARTIFACT_WRITE");}},
    m20Allowed:(_,i)=>m20&&i===plan.fields.M20.invocation,
    verifySpfcReadback:(_,field,descriptor,receipt)=>verifySpfc && descriptor===plan.fields[field].spfc &&
        receipt.baseline.objectId===field+"-baseline"};
let rejects=0;
function refuses(code,fn){assert.throws(fn,{message:code}); rejects++;}
function makeHost(changes={}){
    return env.bindZtfScientificHooks({assertCurrentAdmission:()=>active},library,plan,{...options,...changes});
}
refuses("ZTF_SCIENCE_HOOK_PIPE_ALIAS",()=>makeHost({otherEndpoints:[plan.endpoint]}));
refuses("ZTF_SPFC_TRANSPORT_CONFIG",()=>makeHost({spfcPins:{Orion:spfcPins.M20,M20:spfcPins.Orion}}));
const host=makeHost();
try{
    const p=host.parent;
    refuses("ZTF_SCIENCE_HOOK_ADMISSION",()=>p.spfcHooks(scope,"M20",plan.fields.M20.spfc));
    refuses("ZTF_SCIENCE_HOOK_ADMISSION",()=>p.spfcHooks({...scope,request:"other"},"Orion",plan.fields.Orion.spfc));
    assert.equal(opened.length,0);
    assert.equal(p.attestGaia(scope,{cones:Array(17).fill({})},"fixture Gaia evidence").queryCones,17);
    refuses("ZTF_GAIA_CHANNEL_REPLAY",()=>p.attestGaia(scope,{cones:Array(17).fill({})},"fixture Gaia evidence"));
    for(const field of fields){
        const {spfc}=plan.fields[field];
        const hooks=p.spfcHooks(scope,field,spfc);
        assert.equal(hooks.assertReferencePins(spfc),true);
        active=false;
        refuses("ZTF_NATIVE_SPFC_ADMISSION",()=>hooks.assertAdmittedInput(spfc,spfc.inputFits));
        active=true;
        hooks.assertAdmittedInput(spfc,spfc.inputFits);
        hooks.assertFreshOutput(spfc,spfc.outputXisf);
        const held=hooks.holdSavedOutput(spfc,spfc.outputXisf);
        const capture=hooks.publishSpfcObservation(spfc,held,{field});
        refuses("ZTF_SCIENCE_SPFC_READBACK",()=>p.attestSpfc(scope,field,{...capture}));
        verifySpfc=false;
        refuses("ZTF_SCIENCE_SPFC_READBACK",()=>p.attestSpfc(scope,field,capture));
        verifySpfc=true;
        const baseline=p.attestSpfc(scope,field,capture).baseline;
        const arg={field,baseline,atlasSha256:atlas,channel:"R"};
        refuses("ZTF_SCIENCE_MARS_BASELINE",()=>p.modelDescriptor(scope,{...arg,baseline:artifact("wrong")}));
        const item=p.modelDescriptor(scope,arg);
        assert.equal(p.assertModelReference(scope,arg,item),true);
        const mars=p.mgcHooks(scope,field,item);
        const result=mars.publishMgcEvidence(item,{field});
        refuses("ZTF_SCIENCE_MARS_READBACK",()=>p.attestModelAttempt(scope,arg,{...result}));
        const receipt=p.attestModelAttempt(scope,arg,result);
        assert.equal(receipt.validModel,field==="Orion");
        assert.equal(receipt.nativeReason,null);
        refuses("ZTF_SCIENCE_MARS_READBACK",()=>p.attestModelAttempt(scope,arg,result));
        if(field==="Orion")m20=true;
    }
}finally{host.close();}
assert.deepEqual(opened.slice().sort(),closed.slice().sort());
assert.equal(opened.length,5);
assert.equal(rejects,17);
console.log(JSON.stringify({channels:opened.length,closed:closed.length,negativeControls:rejects,frames,
    pipeSimulated:true,nativeApisSimulated:true,admissionRequested:false,pixInsightStarted:false},null,2));