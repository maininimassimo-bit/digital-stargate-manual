"use strict";
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const footer = fs.readFileSync(0,"utf8");
const profileSource = fs.readFileSync(path.join(__dirname,"profilo_nativo.js"),"utf8");
const nativeProfile = {slot:221,reservation:"13620957-d70c-4c0a-a89a-70621a8421f9",configDirectory:"C:/Pleiades"};
function test(mode) {
    let calls=0, imports=0, closed=0, originalGuardCalls=0;
    const context={
        config:{nativeProfile,handoff:{},confirmation:{},nonce:"mock"},
        MarsZtfComponents:{},
        CoreApplication:{instance:mode==="slot"?222:221,pid:"1234",automationMode:true,
            versionMajor:1,versionMinor:9,versionRelease:6,
            configDirPath:"C:/Pleiades",otherInstancesRunning:()=>false},
        makeBkl046ZtfNativeHost:()=>({parent:{
            assertPinnedInputs:()=>true,assertCurrentAdmission:()=>true,
        },runtime:{remainsIsolated(){originalGuardCalls++;return true;}}}),
        bindHandoffConfirmation:()=>()=>true,
        bindZtfLiveAdmission:()=>({assertCurrentAdmission:()=>true,
            assertProfileCustody(proof){
                calls++;
                assert.equal(proof.reservation,nativeProfile.reservation);
                assert.equal(proof.pid,1234);
                return mode!=="denied";
            },
            close(){closed++;}}),
        bindZtfConfiguredHost:(_r,_l,parent)=>({library:{},parent,close(){}}),
        bindCustodiedZtfHandoff:(_r,_l,parent,runtime)=>()=>{
            if(mode!=="unordered") assert.equal(parent.assertCurrentAdmission(nativeProfile),true);
            if(!runtime.remainsIsolated(221,nativeProfile.reservation)) throw Error("ISOLATION");
            imports++;
            return true;
        }
    };
    const run=()=>vm.runInNewContext(profileSource+"\n"+footer,context);
    if(mode==="valid")assert.equal(run(),true);
    else assert.throws(run,/ISOLATION/);
    assert.equal(imports,mode==="valid"?1:0);
    assert.equal(calls,["valid","denied"].includes(mode)?1:0);
    assert.equal(closed,mode==="unordered"?0:1);
    assert.equal(originalGuardCalls,0);
    return {mode,calls,imports,closed};
}
console.log(JSON.stringify(["valid","denied","slot","unordered"].map(test)));
