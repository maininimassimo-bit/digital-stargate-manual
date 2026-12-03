const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const {spawnSync}=require("node:child_process");
const [kit,work,report]=process.argv.slice(2);
const {render}=require(path.join(kit,"source_factory.cjs"));
const hash=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const subjectBytes=fs.readFileSync(path.join(kit,"subject.json"));
const subject=JSON.parse(subjectBytes);
const subjectSha256=hash(subjectBytes);
const root=path.join(work,"storage"),dispatchRoot=path.join(work,"dispatch");
const requestId="51515151-5151-4151-9151-515151515151";
const runDir=path.join(dispatchRoot,requestId);
for(const p of [root,dispatchRoot,runDir])fs.mkdirSync(p);
const binding={requestId,reservation:"46464646-4646-4464-9464-464646464646",subjectSha256,
   operation:subject.operation,admissionBindingSha256:"b".repeat(64),
   inputManifestSha256:subject.inputManifestSha256,candidateManifestSha256:subject.candidateManifestSha256};
const layout={root,kit,dispatchRoot,runDir,moduleDir:kit,trustFile:path.join(work,"fixture-trust.json"),
             trustSha256:"a".repeat(64),nodeExecutable:process.execPath,nodeSha256:hash(fs.readFileSync(process.execPath))};
const modules=Object.fromEntries(Object.keys(subject.memberSha256).map(name=>[name,fs.readFileSync(path.join(kit,name))]));
const config={subjectBytes,subjectSha256,modules,binding,layout};
const result=render(config);
assert.deepEqual(result,render(config));
const native=result.scriptBytes.toString("utf8");
assert(native.startsWith("#engine v8-private\n"));
new vm.Script(native.slice(native.indexOf("\n")+1));
const desc=JSON.parse(result.descriptorBytes);
assert.equal(desc.policy.expected.candidateManifestSha256,subject.candidateManifestSha256);
assert.equal(desc.policy.expected.inputManifestSha256,subject.inputManifestSha256);
assert(native.includes("finishVariable15Bootstrap"));
assert.throws(()=>render({...config,binding:{...binding,candidateManifestSha256:"0".repeat(64)}}),/COORDINATION_BINDING/);
assert.throws(()=>render({...config,binding:{...binding,operation:"BKL046_G191B2B_9661_DSG_SHARED_001"}}),/COORDINATION_BINDING/);
assert.throws(()=>render({...config,modules:{...modules,"raccogli.js":Buffer.from("altered")}}),/MEMBER_PIN/);
assert.throws(()=>render({...config,layout:{...layout,runDir:dispatchRoot}}),/REQUEST_DIRECTORY/);
const entry=path.join(runDir,"bridge-entry.cjs"), file=path.join(runDir,"bridge-descriptor.json");
fs.writeFileSync(entry,result.entryBytes,{flag:"wx"});
fs.writeFileSync(file,Buffer.concat([result.descriptorBytes,Buffer.from("\n")]),{flag:"wx"});
const run=()=>spawnSync(process.execPath,[entry,file],{timeout:10000,encoding:"utf8",windowsHide:true});
const bad=run();
assert.equal(bad.status,1,bad.stderr);
assert.match(bad.stderr,/IGAPS_ENTRY_PIN/);
fs.writeFileSync(file,result.descriptorBytes);
const ticketModule=path.join(kit,"ticket.cjs");
const old=fs.readFileSync(ticketModule);
fs.writeFileSync(ticketModule,Buffer.concat([old,Buffer.from("\n")]));
try {
   const no=run();
   assert.equal(no.status,1,no.stderr);
   assert.match(no.stderr,/IGAPS_ENTRY_PIN/);
} finally {fs.writeFileSync(ticketModule,old);}
fs.writeFileSync(report,JSON.stringify({subjectSha256,modules:Object.keys(modules).length,
  scriptParsesUnderNode:true,rendererDeterministic:true,realNodeRefusedAlteredDescriptor:true,
  realNodeRefusedAlteredTicketModule:true,refusals:["operation","candidate","module","requestDirectory"],
  noNativeLaunch:true,canonicalRegistryAccessed:false},null,2)+"\n",{flag:"wx"});
