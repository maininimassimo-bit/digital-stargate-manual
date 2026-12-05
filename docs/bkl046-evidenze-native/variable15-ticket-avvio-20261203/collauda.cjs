const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {spawnSync}=require("node:child_process");
const [kit,work,report]=process.argv.slice(2);
const {createTicketIssuer}=require(path.join(kit,"ticket-issuer.cjs"));
const {verify}=require(path.join(kit,"ticket.cjs"));
const other=require(path.join(kit,"old-ticket.cjs"));
const hash=value=>crypto.createHash("sha256").update(value).digest("hex");
const operation="BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001";
const inputManifestSha256="1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec";
const candidate=path.join(kit,"manifest-candidato.json");
const candidateRaw=fs.readFileSync(candidate);
const candidateManifestSha256=hash(candidateRaw);
const {privateKey,publicKey}=crypto.generateKeyPairSync("ed25519");
const requestId="51515151-5151-4151-9151-515151515151";
const reservation="46464646-4646-4464-9464-464646464646";
const run=path.join(work,requestId);
fs.mkdirSync(run);
const storage=path.join(work,"storage");
fs.mkdirSync(storage);
const trustFile=path.join(work,"trust.json");
const subjectSha256=hash(candidateRaw);
const trust={schema:"BKL046_VARIABLE15_BOOTSTRAP_ROLE_TRUST_V1",subjectSha256,
             supervisorPublic:publicKey.export({format:"der",type:"spki"}).toString("base64")};
const trustRaw=Buffer.from(JSON.stringify(trust));
fs.writeFileSync(trustFile,trustRaw,{flag:"wx"});
const creationFiletime="134400000010000000";
const peer={pid:process.pid,creationFiletime};
const original=Buffer.from('{"pid":'+peer.pid+',"creationFiletime":'+creationFiletime+',"callerPid":4321}');
const active=Buffer.from(JSON.stringify({protocol:"DSG_PI_SERIAL_V1",milestone:"BKL-046",operation,reservation,coordinatorPid:1234}));
const expected={requestId,reservation,subjectSha256,admissionBindingSha256:"b".repeat(64),
   inputManifestSha256,candidateManifestSha256,root:storage,kit};
const binding={...expected,nativePeer:peer,operation,pid:peer.pid,creationFiletime,guardianPid:1234,operatorPid:4321,
   activeSha256:hash(active),originalSha256:hash(original)};
const launchContext={root:storage,kit,config:{binding}};
const policy={trustFile,trustSha256:hash(trustRaw),ticketFile:path.join(run,"ticket.json"),
              claimDirectory:path.join(run,"claims"),expected};
let liveChecks=0;
const options={policy,launchContext,privateKey,deadlineMs:Date.now()+60000,
  readHeld:()=>({active,original,released:null}),isOriginalAlive:id=>{
    assert.deepEqual(id,peer);
    process.kill(id.pid,0);
    liveChecks++;
    return true;
}};
assert.throws(createTicketIssuer({...options,readHeld:()=>({active,original:Buffer.from("{}"),released:null})}),/HELD_BYTES/);
assert.throws(createTicketIssuer({...options,isOriginalAlive:()=>false}),/ORIGINAL_UNAVAILABLE/);
assert.throws(createTicketIssuer({...options,deadlineMs:Date.now()-1}),/DEADLINE/);
assert.throws(()=>createTicketIssuer({...options,launchContext:{...launchContext,
    config:{binding:{...binding,inputManifestSha256:"0".repeat(64)}}}}),/BINDING/);
const count=liveChecks;
const issue=createTicketIssuer(options);
const issued=issue();
assert.equal(liveChecks-count,2);
assert.throws(issue,/ALREADY_ATTEMPTED/);
assert.equal(hash(fs.readFileSync(policy.ticketFile)),issued.ticketSha256);
assert.equal(verify({...policy,now:Date.now(),parentPid:peer.pid}).ticketSha256,issued.ticketSha256);
assert.throws(()=>verify({...policy,now:Date.now(),parentPid:peer.pid+1}),/PROCESS_BINDING/);
assert.throws(()=>verify({...policy,now:Date.now()+180000,parentPid:peer.pid}),/EXPIRED/);
assert.throws(()=>other.verify({...policy,now:Date.now(),parentPid:peer.pid}),/TRUST_SCHEMA/);
fs.writeFileSync(candidate,Buffer.concat([candidateRaw,Buffer.from(" ")]));
try {
  assert.throws(()=>verify({...policy,now:Date.now(),parentPid:peer.pid}),/CANDIDATE_PIN/);
} finally {fs.writeFileSync(candidate,candidateRaw);}
const child=()=>spawnSync(process.execPath,["-e",
  "const x=require(process.argv[1]).consume(JSON.parse(process.argv[2])); console.log(x.config.binding.nativePeer.pid);",
  path.join(kit,"ticket.cjs"),JSON.stringify(policy)],{encoding:"utf8",timeout:10000,windowsHide:true});
const accepted=child();
assert.equal(accepted.status,0,accepted.stderr);
assert.equal(accepted.stdout.trim(),String(peer.pid));
const replay=child();
assert.equal(replay.status,1,replay.stderr);
assert.match(replay.stderr,/EEXIST/);
assert.equal(fs.readdirSync(policy.claimDirectory).length,1);
fs.writeFileSync(report,JSON.stringify({realChildConsumed:true,oneClaim:true,liveChecksAtIssuance:2,
    rejects:["wrongParent","expired","otherDomain","candidateChanged","manifestChanged","originalChanged","peerNotLive","repeat"],
    canonicalRegistryAccessed:false,ephemeralSigner:true,nativeExecutions:0},null,2)+"\n",{flag:"wx"});
