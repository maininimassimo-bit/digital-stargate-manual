"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const env=vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname,"spfc_hooks.js"),"utf8"),env);
const scope={operation:"BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",reservation:"fixture",session:2,request:"fixture"};
const plan={field:"Orion",inputFits:"input.fits",inputFitsSha256:"a".repeat(64),outputXisf:"output.xisf",
    grayFilterName:"BKL046 ZTF r SVO Relative v1",deviceQECurveName:"Ideal QE curve"};
const pin={sha256:"b".repeat(64),byteLength:1024};
const verified={field:"Orion",xisfSha256:pin.sha256,verifiedProperties:7,baseline:pin};
const cases=[];
function init(){
    let live=true,reply=verified;
    const calls=[];
    const hooks=env.bindNativeSpfcHooks(scope,"Orion",plan,{
        assertLive(candidate){assert.equal(candidate.inputSha256,plan.inputFitsSha256);return live;},
        request(name,identity,args){
            assert.equal(identity.reservation,scope.reservation);
            assert.equal(identity.field,"Orion");
            calls.push([name,args]);
            if(name==="hold")return pin;
            if(name==="readback")return reply;
            return true;
        }
    });
    return {hooks,calls,stop(){live=false;},changeReply(value){reply=value;}};
}
const nominal=init();
assert.equal(nominal.hooks.assertReferencePins(plan),true);
nominal.hooks.assertAdmittedInput(plan,plan.inputFits);
nominal.hooks.assertFreshOutput(plan,plan.outputXisf);
const held=nominal.hooks.holdSavedOutput(plan,plan.outputXisf);
assert.equal(nominal.hooks.publishSpfcObservation(plan,held,{}),verified);
held.close();
assert.deepEqual(nominal.calls.map(([name])=>name),["reference","source","reserve","hold","readback"]);
cases.push("ordinary");
assert.throws(()=>nominal.hooks.publishSpfcObservation(plan,held,{}),/ZTF_NATIVE_SPFC_READBACK/);
cases.push("repeatReadback");
const early=init();
assert.throws(()=>early.hooks.holdSavedOutput(plan,plan.outputXisf),/ZTF_NATIVE_SPFC_HOLD/);
cases.push("holdBeforeReserve");
const drift=init();
drift.hooks.assertFreshOutput(plan,plan.outputXisf);
const saved=drift.hooks.holdSavedOutput(plan,plan.outputXisf);
drift.stop();
assert.throws(()=>drift.hooks.publishSpfcObservation(plan,saved,{}),/ZTF_NATIVE_SPFC_ADMISSION/);
cases.push("lostAdmission");
const foreign=init();
foreign.hooks.assertFreshOutput(plan,plan.outputXisf);
const original=foreign.hooks.holdSavedOutput(plan,plan.outputXisf);
foreign.changeReply({...verified,xisfSha256:"c".repeat(64)});
assert.throws(()=>foreign.hooks.publishSpfcObservation(plan,original,{}),/ZTF_NATIVE_SPFC_READBACK/);
cases.push("foreignBaseline");
console.log(JSON.stringify({cases,pjsrHostSimulated:true,nativeAdmission:false,pixInsightStarted:false}));
