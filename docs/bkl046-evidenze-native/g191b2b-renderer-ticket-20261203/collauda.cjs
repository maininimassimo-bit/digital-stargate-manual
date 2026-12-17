const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const {spawnSync}=require("node:child_process");

const [kit,work]=process.argv.slice(2);
const {render}=require(path.join(kit,"source_factory.cjs"));
const {createTicketIssuer}=require(path.join(kit,"ticket-issuer.cjs"));
const {verify}=require(path.join(kit,"ticket.cjs"));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const bytes=value=>Buffer.from(JSON.stringify(value));
const operation="BKL046_G191B2B_9661_DSG_SHARED_001";
const fixture="5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19";
const names=["storage_external_process.js","adattatore.js","valuta.js","bootstrap.js","terminale.js",
    "bootstrap_entry.cjs","ticket.cjs","endpoint.cjs","storage_wire.cjs","lease_channel.cjs","storage.cjs","startup_ticket.cjs"];
const modules=Object.fromEntries(names.map(name=>[name,fs.readFileSync(path.join(kit,name))]));
const candidate={operation,scope:"BKL046_G191B2B_NATIVE_RENDER_CANDIDATE",inputManifestSha256:fixture,
    memberSha256:Object.fromEntries(names.map(name=>[name,sha(modules[name])]))};
const subjectHash=sha(bytes(candidate));
const requestId="51515151-5151-4151-9151-515151515151";
const reservation="46464646-4646-4464-9464-464646464646";
const dispatch=path.join(work,"dispatch"), runDir=path.join(dispatch,requestId);
const storage=path.join(work,"storage"), trustFile=path.join(work,"trust.json");
for(const dir of [dispatch,runDir,storage]) fs.mkdirSync(dir);
const {privateKey,publicKey}=crypto.generateKeyPairSync("ed25519");
const trust={schema:"BKL046_G191B2B_BOOTSTRAP_ROLE_TRUST_V1",subjectSha256:subjectHash,
    supervisorPublic:publicKey.export({format:"der",type:"spki"}).toString("base64")};
fs.writeFileSync(trustFile,bytes(trust),{flag:"wx"});
const ui={requestId,reservation,operation,subjectSha256:subjectHash,admissionBindingSha256:"b".repeat(64)};
const layout={root:storage,kit,dispatchRoot:dispatch,runDir,moduleDir:kit,trustFile,trustSha256:sha(bytes(trust)),
    nodeExecutable:process.execPath,nodeSha256:sha(fs.readFileSync(process.execPath))};
const request={subjectBytes:bytes(candidate),subjectSha256:subjectHash,modules,binding:ui,layout};
const generated=render(request);
const descriptor=JSON.parse(generated.descriptorBytes);
assert.equal(descriptor.schema,"BKL046_G191B2B_GENERATED_DESCRIPTOR_V1");
assert.equal(descriptor.policy.expected.requestId,requestId);
assert.equal(generated.scriptSha256,sha(generated.scriptBytes));
assert.ok(generated.scriptBytes.toString().startsWith("#engine v8-private\n"));
assert.match(generated.scriptBytes.toString(),/finishG191B2BApertureBootstrap/);
new vm.Script(generated.scriptBytes.toString().replace(/^#engine[^\n]*\n/,""));
assert.throws(()=>render({...request,binding:{...ui,operation:"BKL046_SATURATION_CAL9560_DSG_SHARED_001"}}),/COORDINATION_BINDING/);
const wrongFixture=bytes({...candidate,inputManifestSha256:"c".repeat(64)});
assert.throws(()=>render({...request,subjectBytes:wrongFixture,subjectSha256:sha(wrongFixture),
    binding:{...ui,subjectSha256:sha(wrongFixture)}}),/SUBJECT_SCOPE/);
assert.throws(()=>render({...request,modules:{...modules,"storage.cjs":Buffer.from("changed")}}),/MEMBER_PIN/);
assert.throws(()=>render({...request,layout:{...layout,runDir:dispatch}}),/REQUEST_DIRECTORY/);
const entry=path.join(runDir,"bridge-entry.cjs"), file=path.join(runDir,"bridge-descriptor.json");
fs.writeFileSync(entry,generated.entryBytes,{flag:"wx"});
const tampered=Buffer.from(generated.descriptorBytes); tampered[0]^=1;
fs.writeFileSync(file,tampered,{flag:"wx"});
const guarded=spawnSync(process.execPath,[entry,file],{encoding:"utf8",timeout:10000,windowsHide:true});
assert.equal(guarded.status,1,guarded.stderr);
assert.match(guarded.stderr,/IGAPS_ENTRY_PIN/);

const time="134400000010000000", peer={pid:process.pid,creationFiletime:time};
const original=Buffer.from('{"pid":'+peer.pid+',"creationFiletime":'+time+',"callerPid":4321}');
const active=bytes({protocol:"DSG_PI_SERIAL_V1",milestone:"BKL-046",operation,reservation,coordinatorPid:1234});
const binding={...ui,nativePeer:peer,pid:peer.pid,creationFiletime:time,guardianPid:1234,operatorPid:4321,
    activeSha256:sha(active),originalSha256:sha(original)};
const launchContext={root:storage,kit,config:{binding}};
const policy=descriptor.policy;
let checks=0;
const options={policy,launchContext,privateKey,deadlineMs:Date.now()+60000,
    readHeld:()=>({active,original,released:null}),
    isOriginalAlive:identity=>{assert.deepEqual(identity,peer);++checks;return true;}};
assert.throws(createTicketIssuer({...options,readHeld:()=>({active,original:Buffer.from("{}"),released:null})}),/HELD_BYTES/);
assert.throws(createTicketIssuer({...options,deadlineMs:Date.now()-1}),/DEADLINE/);
const before=checks;
const issue=createTicketIssuer(options);
const ticket=issue();
assert.equal(checks-before,2);
assert.equal(fs.statSync(path.join(runDir,"ticket.ready")).size,0);
assert.equal(sha(fs.readFileSync(policy.ticketFile)),ticket.ticketSha256);
assert.throws(issue,/ALREADY_ATTEMPTED/);
assert.throws(()=>verify({...policy,now:Date.now(),parentPid:peer.pid+1}),/PROCESS_BINDING/);
const makeChild=()=>spawnSync(process.execPath,["-e",
    "const v=require(process.argv[1]).consume(JSON.parse(process.argv[2])); console.log(v.config.binding.nativePeer.pid);",
    path.join(kit,"ticket.cjs"),JSON.stringify(policy)],{encoding:"utf8",timeout:10000,windowsHide:true});
const consumed=makeChild();
assert.equal(consumed.status,0,consumed.stderr);
assert.equal(consumed.stdout.trim(),String(peer.pid));
assert.equal(fs.readdirSync(policy.claimDirectory).length,1);
const replay=makeChild();
assert.equal(replay.status,1,replay.stderr);
assert.match(replay.stderr,/EEXIST/);

console.log(JSON.stringify({rendered:true,parsesAfterEngineDirective:true,rendererScopeRefusals:4,
    realNodeRefusedAlteredDescriptor:true,ticketLifeChecks:2,realChildConsumed:true,
    duplicateClaimRefused:true,wrongParentRefused:true,alteredOriginalRefused:true,
    expiredIssuerRefused:true,ephemeralSigner:true,pixInsightStarted:false,nativeAdmission:false}));
