"use strict";

const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const input=JSON.parse(fs.readFileSync(process.argv[4],"utf8"));

function loader(path) {
    const sandbox=vm.createContext({});
    vm.runInContext(fs.readFileSync(path,"utf8"),sandbox,{filename:path});
    return sandbox.DSGCheckCalibrationRuntimeBinding;
}
const old=loader(process.argv[2]);
const candidate=loader(process.argv[3]);

function call(check, data, guard) {
    return check(data.binding,data.plan,data.config.operationRef,data.config.producerPlanSha256,
        guard,data.config.calibrationStorage);
}

let guardCount=0;
assert.throws(()=>call(old,input,()=>{}),/CALIBRATION_BINDING_STORAGE_CONTEXT/);
const result=call(candidate,input,()=>{++guardCount;});
assert.equal(guardCount,12);
assert.equal(result.rows.length,10);
assert.equal(result.nativeExecutionAuthorized,false);
assert.equal(result.sourceClaimsAuthenticated,false);

function groupedLists(data) {
    return [data.plan.groups[0].sources,data.binding.selectedRows,data.binding.rows,data.config.calibrationStorage.sources];
}

const failures={
    oldCardinality(data) {for(const list of groupedLists(data))list.splice(5);},
    allSourcesReordered(data) {
        for(const list of groupedLists(data)) [list[0],list[1]]=[list[1],list[0]];
    },
    consistentReplacementHash(data) {
        const [sources,selected,rows,storage]=groupedLists(data);
        sources[0].sha256=selected[0].sha256=rows[0].sourceSha256=storage[0].sha256="0".repeat(64);
    },
    changedOperation(data) {data.config.operationRef=data.binding.operationRef="a".repeat(32);},
    differentGroup(data) {data.plan.groups[0].groupRef=data.binding.selectedGroupRef="CAL-SERIES-07";},
    changedProposal(data) {data.config.calibrationStorage.proposalSha256=data.binding.proposalCanonicalSha256="b".repeat(64);},
    noStorage(data) {delete data.config.calibrationStorage;},
};
for(const [name,mutate] of Object.entries(failures)){
    const fixture=structuredClone(input);
    mutate(fixture);
    assert.throws(()=>call(candidate,fixture,()=>{}),/CALIBRATION_BINDING_M51_REVIEW_SCOPE/,
        "unexpected decision for "+name);
}
const cross=structuredClone(input);
cross.config.calibrationStorage.sources[0].path=cross.config.calibrationStorage.sources[0].path.replace(".xisf","-foreign.xisf");
assert.throws(()=>call(candidate,cross,()=>{}),/CALIBRATION_BINDING_SOURCE/);
let failedGuard=0;
assert.throws(()=>call(candidate,input,()=>{if(++failedGuard===5)throw Error("ORIGINAL_LOCK_LOST");}),/ORIGINAL_LOCK_LOST/);
console.log(JSON.stringify({nativeBindingsAccepted:result.rows.length,exactGuards:guardCount,
    legacyBindingRefused:true,rejections:[...Object.keys(failures),"foreignStoragePath","lostGuard"],
    executedUnderNode:true,pixInsightStarted:false}));