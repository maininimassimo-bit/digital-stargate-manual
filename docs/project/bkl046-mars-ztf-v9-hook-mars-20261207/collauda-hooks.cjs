"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const env=vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname,"mars_hooks.js"),"utf8"),env);
const scope={operation:"BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",reservation:"fixture",session:2,request:"fixture",field:"Orion"};
const input="O:/example/stage-1-calibrated.xisf",output="O:/example/stage-1-model.xisf",consolePath="O:/example/stage-1-console.txt";
const atlas="U:/example/MARS-DR2-1.0.3-s08.xmars";
const baseline={sha256:"a".repeat(64),byteLength:1024};
const model={sha256:"b".repeat(64),byteLength:4096};
const receipt={validModel:true};
const desc={scope:scope,inputXisf:input,outputXisf:output,atlasPath:atlas,atlasSha256:"c".repeat(64)};
const cases=[];
function init(){
    let live=true,reply=model;
    const hooks=env.bindNativeMarsHooks(scope,"Orion",{
        assertLive(candidate){assert.equal(candidate.field,"Orion");return live;},
        request(action,context,details){
            assert.equal(context.reservation,scope.reservation);
            if(action==="descriptor"){assert.equal(details.baseline.sha256,baseline.sha256);return desc;}
            if(action==="holdModel"){assert.equal(details.file.sha256,model.sha256);return reply;}
            if(action==="mark")return 3;
            if(action==="readback"){assert.equal(details.observation.model.file.sha256,model.sha256);return receipt;}
            return true;
        }
    },{
        readPin(candidate,limit){assert.equal(candidate,output);assert.equal(limit,80*1024*1024);return model;},
        writeOnce(candidate,bytes){assert.equal(candidate,consolePath);return {sha256:"d".repeat(64),byteLength:bytes.length};}
    });
    return {hooks,stop(){live=false;},changeReply(value){reply=value;}};
}
const nominal=init();
const plan=nominal.hooks.modelDescriptor(baseline);
nominal.hooks.assertAdmittedInput(plan,input);
assert.equal(nominal.hooks.assertAtlasIdentity(plan,atlas),true);
assert.equal(nominal.hooks.assertAtlasIdentity(plan,"U:/foreign"),false);
nominal.hooks.assertConsoleExclusive(plan);
nominal.hooks.assertFreshOutput(plan,output);
assert.equal(nominal.hooks.mark("MGC_START"),3);
assert.equal(nominal.hooks.retainConsole(plan,Buffer.from("Test")).byteLength,4);
const held=nominal.hooks.holdSavedModel(plan,output);
const captured=nominal.hooks.retainModelEvidence(plan,held,{readWithoutNormalization:true,image:{}});
held.close();
assert.equal(nominal.hooks.publishMgcEvidence(plan,{model:captured}),receipt);
cases.push("ordinary");
assert.throws(()=>nominal.hooks.holdSavedModel(plan,output),/ZTF_NATIVE_MARS_MODEL/);
cases.push("repeatHold");
assert.throws(()=>nominal.hooks.retainModelEvidence(plan,held,{readWithoutNormalization:false}),/ZTF_NATIVE_MARS_MODEL/);
cases.push("normalizedReadback");
assert.throws(()=>nominal.hooks.assertAdmittedInput(plan,"foreign.xisf"),/ZTF_NATIVE_MARS_BASELINE/);
cases.push("foreignBaseline");
const foreign=init();
const foreignPlan=foreign.hooks.modelDescriptor(baseline);
foreign.changeReply({...model,sha256:"0".repeat(64)});
assert.throws(()=>foreign.hooks.holdSavedModel(foreignPlan,output),/ZTF_NATIVE_MARS_MODEL/);
cases.push("foreignModelPin");
foreign.stop();
assert.throws(()=>foreign.hooks.assertFreshOutput(foreignPlan,output),/ZTF_NATIVE_MARS_ADMISSION/);
cases.push("lostAdmission");
console.log(JSON.stringify({cases,pjsrHostSimulated:true,nativeAdmission:false,pixInsightStarted:false}));
