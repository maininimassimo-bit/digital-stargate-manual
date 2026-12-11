const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const make = vm.runInNewContext(fs.readFileSync(__dirname + "/profilo_nativo.js", "utf8") + "\nbindZtfNativeProfile");
const profile = Object.freeze({slot:221,reservation:"efa57398-a564-4546-8a01-fdc06bdebb0c",configDirectory:"C:/Users/DSGSetup/AppData/Roaming/Pleiades"});
const observed = {instance:221,automationMode:true,versionMajor:1,versionMinor:9,versionRelease:6,
                  configDirPath:profile.configDirectory+"/",pid:"4242",otherInstancesRunning:()=>false};
let calls = 0;
const guard = make(observed, profile, function (evidence) {
    calls++;
    assert.equal(evidence.pid,4242);
    assert.equal(evidence.filters,profile.configDirectory+"/filters-221-pxi.xspd");
    assert.equal(evidence.whiteReferences,profile.configDirectory+"/white-references-221-pxi.xspd");
    assert.equal(evidence.reservation,profile.reservation);
    return true;
});
assert.equal(guard(profile.slot, profile.reservation),true);
assert.equal(guard(222,profile.reservation),false);
assert.equal(guard(221,"different"),false);
for (const [key,value] of [
    ["instance",1], ["automationMode",false], ["versionRelease",5], ["configDirPath","C:/other"],
    ["pid","0"], ["pid","4294967296"], ["otherInstancesRunning",()=>true],
]) {
    const saved = observed[key];
    observed[key] = value;
    assert.equal(guard(221,profile.reservation),false,key);
    observed[key] = saved;
}
assert.equal(calls,1);
assert.equal(make(observed,profile,()=>false)(221,profile.reservation),false);
assert.equal(make(observed,profile,()=>{observed.pid="4243";return true;})(221,profile.reservation),false);
assert.throws(()=>make(observed,{...profile,slot:257},()=>true),/PROFILE_CONTRACT/);
console.log(JSON.stringify({profileChecks:13,pixInsightStarted:false,admissionRequested:false}));
