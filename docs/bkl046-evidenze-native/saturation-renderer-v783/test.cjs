"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const {spawnSync}=require("node:child_process");
const {render}=require("./source_factory.cjs");
const [work]=process.argv.slice(2);
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const subjectBytes=fs.readFileSync(path.join(__dirname,"subject.json"));
const subjectSha256=sha(subjectBytes);
assert.equal(subjectSha256,"d37869debdd834221c8b70a2cf89731453b80b6214aac306dffa31301f7c0e1c");
const subject=JSON.parse(subjectBytes), modules={};
for(const [n,p] of Object.entries(subject.memberSha256)){
  const bytes=fs.readFileSync(path.join(__dirname,n));
  assert.equal(sha(bytes),p);
  modules[n]=bytes;
}
const binding={operation:subject.operation,requestId:"10000000-1000-4000-9000-000000000001",
  reservation:"20000000-2000-4000-9000-000000000001",subjectSha256,admissionBindingSha256:"b".repeat(64)};
const nodeExecutable=fs.realpathSync.native(process.execPath);
const layout={root:path.join(work,"storage"),kit:path.join(work,"kit"),dispatchRoot:path.join(work,"dispatch"),
  runDir:path.join(work,"dispatch",binding.requestId),moduleDir:__dirname,trustFile:path.join(work,"trust.json"),
  trustSha256:"c".repeat(64),nodeExecutable,nodeSha256:sha(fs.readFileSync(nodeExecutable))};
fs.mkdirSync(layout.runDir,{recursive:true});
const value={subjectBytes,subjectSha256,modules,binding,layout};
const first=render(value), second=render(value);
for(const label of ["descriptor","entry","script"]){
  assert(first[label+"Bytes"].equals(second[label+"Bytes"]));
  assert.equal(sha(first[label+"Bytes"]),first[label+"Sha256"]);
}
const desc=JSON.parse(first.descriptorBytes);
assert.equal(desc.schema,"BKL046_CAL9560_GENERATED_DESCRIPTOR_V1");
assert.deepEqual(desc.policy.expected,{
  requestId:binding.requestId,reservation:binding.reservation,subjectSha256,
  admissionBindingSha256:binding.admissionBindingSha256,root:layout.root,kit:layout.kit});
assert(!Object.keys(desc.bridgePins).includes("replica-endpoint.cjs"));
assert.throws(()=>render({...value,subjectSha256:"0".repeat(64)}),/SUBJECT_PIN/);
assert.throws(()=>render({...value,binding:{...binding,operation:"BKL046_OTHER"}}),/COORDINATION_BINDING/);
assert.throws(()=>render({...value,layout:{...layout,runDir:layout.dispatchRoot}}),/REQUEST_DIRECTORY/);
assert.throws(()=>render({...value,modules:{...modules,"evaluate.js":Buffer.from("changed")}}),/MEMBER_PIN/);
const descriptor=path.join(layout.runDir,"bridge-descriptor.json"), entry=path.join(layout.runDir,"bridge-entry.cjs");
fs.writeFileSync(descriptor,first.descriptorBytes,{flag:"wx"});
fs.writeFileSync(entry,first.entryBytes,{flag:"wx"});
const scriptText=first.scriptBytes.toString("utf8");
assert(scriptText.startsWith("#engine v8-private\n"));
const script=new vm.Script(scriptText.split("\n").slice(1).join("\n"));
const ctx=(build,images)=>vm.createContext({
  CoreApplication:{versionBuild:build}, ImageWindow:{windows:images},
  File:{readFile:p=>fs.readFileSync(p)}, CryptographicHash:class {
    hash(b){return {toHex:()=>sha(b)};}
  },
  ExternalProcess:class {
    start(exe,args){
      assert.equal(exe,nodeExecutable);
      assert.deepEqual(Array.from(args),[entry,descriptor]);
      throw Error("REPLICA_STOP_BEFORE_PROCESS_START");
    }
    closeStandardInput(){}
    waitForFinished(){return true;}
    get isRunning(){return false;}
    get exitCode(){return 0;}
    get exitStatus(){return 0;}
  },
  ProcessExitStatus:{Normal:0},console:{writeln(){throw Error("UNEXPECTED_TERMINAL");},flush(){}}
});
assert.throws(()=>script.runInContext(ctx(1706,[])),/BUILD_OR_OPEN_IMAGES/);
assert.throws(()=>script.runInContext(ctx(1719,[{}])),/BUILD_OR_OPEN_IMAGES/);
const safe=ctx(1719,[]);
assert.throws(()=>script.runInContext(safe),/REPLICA_STOP_BEFORE_PROCESS_START/);
assert.throws(()=>script.runInContext(safe),/ALREADY_ATTEMPTED/);
fs.appendFileSync(descriptor,"\n");
assert.throws(()=>script.runInContext(ctx(1719,[])),/SCRIPT_DEPLOYMENT_PIN/);
const bad=spawnSync(nodeExecutable,[entry,descriptor],{encoding:"utf8",timeout:6000,windowsHide:true});
assert.equal(bad.status,1,bad.stderr);
assert.match(bad.stderr,/IGAPS_ENTRY_PIN/);
assert(!fs.existsSync(desc.policy.claimDirectory));
console.log(JSON.stringify({deterministicRender:true,candidateModules:Object.keys(modules).length,
  acceptanceGuards:9,tamperedDescriptorRefusedByRealNode:true,fixtureSha256:subject.inputManifestSha256,
  subjectSha256,productionAdmission:false,pixInsightStarted:false}));