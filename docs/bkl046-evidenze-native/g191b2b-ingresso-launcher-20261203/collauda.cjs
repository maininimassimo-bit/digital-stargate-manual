const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");

const [kit,renderer,subjectFile,work]=process.argv.slice(2);
const {prepareLaunch}=require(path.join(kit,"ingresso.cjs"));
const {render}=require(path.join(kit,"source_factory.cjs"));
const bytes=value=>Buffer.from(JSON.stringify(value));
const digest=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const operation="BKL046_G191B2B_9661_DSG_SHARED_001";
const subjectBytes=fs.readFileSync(subjectFile), subjectSha256=digest(subjectBytes);
assert.equal(subjectSha256,"deac26f8f2921b62504630b7f3a3a76e5b0ab2b8fa8c50d5b0667ba35a3c219e");
const manifest=JSON.parse(subjectBytes);
const runtimeNames=["storage_external_process.js","adattatore.js","valuta.js","bootstrap.js","terminale.js",
    "bootstrap_entry.cjs","ticket.cjs","endpoint.cjs","storage_wire.cjs","lease_channel.cjs","storage.cjs","startup_ticket.cjs"];
const modules=Object.fromEntries(runtimeNames.map(name=>[name,fs.readFileSync(path.join(renderer,name))]));
const keys=Object.fromEntries(["arb","rq","supervisor"].map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
const pub=role=>keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64");
const trustBytes=bytes({schema:"BKL046_G191B2B_DEPLOYMENT_TRUST_V1",operation,subjectSha256,
    arbPublic:pub("arb"),rqPublic:pub("rq"),supervisorPublic:pub("supervisor")});
const trustSha256=digest(trustBytes);
const nodeSha256=digest(fs.readFileSync(process.execPath));
const launcherSha256=digest(fs.readFileSync(path.join(kit,"ingresso.cjs")));
const inputManifestSha256="5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19";
const reviewArchiveSha256="b13b327929d0800384c7dd6269368ad107840c032c865befe96b0e7042f12104";
const pixInsightSha256="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943";
const actual={host:"DSG-SHARED",session:1,bootId:24,subjectSha256,reviewArchiveSha256,inputManifestSha256,
    launcherSha256,pixInsightSha256,coordinatorSha256:manifest.coordinatorSha256,
    nodeSha256,pythonSha256:"5".repeat(64)};
const approved={schema:"BKL046_G191B2B_REVIEW_V1",decision:"APPROVED",operation,subjectSha256,
    launcherSha256,trustSha256,reviewArchiveSha256,inputManifestSha256};
function sign(body,role){
    return bytes({body,signature:crypto.sign(null,bytes(body),keys[role].privateKey).toString("base64")});
}
const arbBytes=sign({...approved,role:"ARB",arbSha256:null},"arb");
const arbSha256=digest(arbBytes);
const rqBytes=sign({...approved,role:"RQ",arbSha256},"rq");
const now=1796300000000;
const descriptorBytes=bytes({schema:"BKL046_G191B2B_DEPLOYMENT_V1",operation,...actual,
    startsMs:now-1000,expiresMs:now+1000,trustSha256,arbSha256,rqSha256:digest(rqBytes)});
const authorization={descriptorBytes,anchor:digest(descriptorBytes),trustBytes,arbBytes,rqBytes,actual};

const guardianPid=1234;
const requestId="51515151-5151-4151-9151-515151515151";
const reservation="46464646-4646-4464-9464-464646464646";
const record={protocol:"DSG_PI_SERIAL_V1",milestone:"BKL-046",operation,reservation,
    coordinatorPid:guardianPid,startedUTC:"2026-12-03T08:00:00Z"};
const active=bytes(record);
const readyBinding={operation,requestId,reservation,subjectSha256,guardianPid,activeSha256:digest(active)};
const binding={operation,requestId:"51515151-5151-4151-9151-515151515151",
    reservation,subjectSha256,admissionBindingSha256:digest(bytes(readyBinding))};
const dispatchRoot=path.join(work,"dispatch"),runDir=path.join(dispatchRoot,binding.requestId);
fs.mkdirSync(dispatchRoot);fs.mkdirSync(runDir);
const trustFile=path.join(work,"trust.json");
fs.writeFileSync(trustFile,bytes({schema:"BKL046_G191B2B_BOOTSTRAP_ROLE_TRUST_V1",
    subjectSha256,supervisorPublic:pub("supervisor")}),{flag:"wx"});
const layout={root:path.join(work,"requests"),kit:path.join(work,"fixture"),dispatchRoot,runDir,
    moduleDir:renderer,trustFile,trustSha256:digest(fs.readFileSync(trustFile)),
    nodeExecutable:process.execPath,nodeSha256};
const rendered=render({subjectBytes,subjectSha256,modules,binding,layout});
for(const [name,raw] of [["native.js",rendered.scriptBytes],["bridge-entry.cjs",rendered.entryBytes],
    ["bridge-descriptor.json",rendered.descriptorBytes]]) fs.writeFileSync(path.join(runDir,name),raw,{flag:"wx"});
const artificial=bytes({scope:"BKL046_G191B2B_NATIVE_RENDER_CANDIDATE",operation,inputManifestSha256});
assert.throws(()=>render({subjectBytes:artificial,subjectSha256:digest(artificial),modules,binding,layout}),
    /REVIEW_SUBJECT_PIN/);
const argv=["C:\\Program Files\\PixInsight\\bin\\PixInsight.exe","-n","--no-startup-scripts",
    "--no-startup-check-updates","--no-focus-stealing","--run="+path.join(runDir,"native.js").replaceAll("\\","/")];
const held={ack:{status:"LEASE_READY",reservation:binding.reservation},guardianPid,active,acquired:active,
    original:null,released:null};
const options={authorization,readReady:()=>held,checkGuardian:pid=>pid===guardianPid,binding,argv,runDir,
    rendered,clock:()=>now};
const result=prepareLaunch(options);
assert.equal(result.activeSha256,digest(active));
assert.equal(result.executableSha256,pixInsightSha256);
assert.equal(result.supervisorPublic,pub("supervisor"));
let count=0,timeReads=0;
const changed=bytes({...record,startedUTC:"2026-12-03T08:00:01Z"});
const errors=[
    ["noLease",{readReady:()=>null},/LAUNCH_GUARDIAN/],
    ["guardianEnded",{checkGuardian:()=>false},/LAUNCH_GUARDIAN/],
    ["previousOriginal",{readReady:()=>({...held,original:Buffer.from("{}")})},/HELD_RECORDS/],
    ["recordsDiffer",{readReady:()=>({...held,acquired:changed})},/HELD_RECORDS/],
    ["unboundAdmissionDigest",{binding:{...binding,admissionBindingSha256:"0".repeat(64)}},/ADMISSION_BINDING_PIN/],
    ["wrongOperation",{readReady:()=>({...held,active:bytes({...record,operation:"OTHER"}),
        acquired:bytes({...record,operation:"OTHER"})})},/WRONG_LEASE/],
    ["leaseChanged",{readReady:()=>++count===1?held:{...held,active:changed,acquired:changed}},/LEASE_CHANGED/],
    ["expiredAfterReadback",{clock:()=>++timeReads===1?now:now+1000},/DEPLOYMENT_EXPIRED/],
    ["extraArgument",{argv:[...argv,"--force-exit"]},/START_ARGUMENTS/],
];
for(const [,mutation,pattern] of errors)assert.throws(()=>prepareLaunch({...options,...mutation}),pattern);
const priorTrust=fs.readFileSync(trustFile);
fs.writeFileSync(trustFile,bytes({...JSON.parse(priorTrust),supervisorPublic:pub("arb")}));
assert.throws(()=>prepareLaunch(options),/SUPERVISOR_BINDING/);
fs.writeFileSync(trustFile,priorTrust);
fs.writeFileSync(path.join(runDir,"ticket.ready"),"",{flag:"wx"});
assert.throws(()=>prepareLaunch(options),/EARLY_TICKET_OR_CLAIM/);
console.log(JSON.stringify({exactArchivedSubject:true,pixInsightBytesVerified:true,launchPlanVerified:true,
    refusalCases:["syntheticSubject",...errors.map(([name])=>name),"wrongSupervisor","earlyTicket"],emulatedGuardian:true,
    nativeAdmission:false,pixInsightStarted:false}));
