"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const path=require("node:path");
const {readReceipt}=require("./pubblica-ricevuta.cjs");
const {openProbeAuthority}=require("./autorita-sonda.cjs");
const {canonical}=require("./prepara-ricevute.cjs");
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");

const [rootArg,batch,trustSha256,subjectSha256]=process.argv.slice(2);
const root=path.resolve(rootArg);
assert(process.argv.length===6&&path.resolve(root,"..").toLowerCase()===
    path.resolve("C:/Program Files/DSG-MARS-ZTF-R3-Lab").toLowerCase(),"ZTF_AUDIT_ROOT");
for(const value of [batch,trustSha256,subjectSha256]) assert(/^[a-f0-9]{64}$/.test(value),"ZTF_AUDIT_PIN");
const subjectRaw=readReceipt(path.join(root,"subject.json"));
const trustRaw=readReceipt(path.join(root,"roles","arb","trust.json"));
const subject=JSON.parse(subjectRaw);
const installed=Object.fromEntries(Object.entries(subject).filter(([field])=>field.endsWith("Sha256")));
const roles=["arb","rq","deployment","operator"];
const bytes=roles.map(role=>readReceipt(path.join(root,"out",role,batch+".json")));
const [arbRaw,rqRaw,enrollmentRaw,ownerRaw]=bytes;
let stateCalls=0;
function untouched(){
    stateCalls++;
    throw Error("ZTF_AUDIT_STATE_CHECK");
}
const inputs={trustRaw,trustSha256,subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,installed,
    claimStore:{claim:untouched,bind:untouched,join:untouched},readLive:untouched,readPrepared:untouched,
    readCloseEvidence:untouched,readExitEvidence:untouched,signInsideVault:untouched};
assert.ok(openProbeAuthority(inputs));
assert.throws(()=>openProbeAuthority({...inputs,arbRaw:rqRaw}),/MARS_AUTH_SIGNATURE/);
const altered=JSON.parse(ownerRaw);
altered.body.maxStarts=2;
assert.throws(()=>openProbeAuthority({...inputs,ownerRaw:Buffer.from(canonical(altered))}),/MARS_AUTH_SIGNATURE/);
assert.equal(stateCalls,0);
process.stdout.write(JSON.stringify({
    bridgeVerified:true,crossRoleRefused:true,alteredGrantRefused:true,stateCalls,
    authoritySha256:sha(readReceipt(path.join(__dirname,"autorita-sonda.cjs"))),
    subjectSha256,trustSha256,receiptHashes:Object.fromEntries(roles.map((role,i)=>[role,sha(bytes[i])]))
}));
