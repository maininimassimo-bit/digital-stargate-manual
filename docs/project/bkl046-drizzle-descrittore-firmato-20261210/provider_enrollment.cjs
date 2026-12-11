"use strict";
const assert=require("node:assert/strict"), crypto=require("node:crypto"), path=require("node:path");
const {assertTerminalControlLabel}=require("./terminal_control.cjs");
const protocol="BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V4";
const readiness="BKL046_DRIZZLE_PROVIDER_READINESS_V1";
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const encode=row=>Buffer.from(JSON.stringify(row));
const der=key=>key.export({type:"spki",format:"der"}).toString("base64");
const validatedEnrollments=new WeakSet();
function pub(value){
    const key=crypto.createPublicKey({key:Buffer.from(value,"base64"),type:"spki",format:"der"});
    assert(key.asymmetricKeyType==="ed25519"&&der(key)===value,"provider key encoding");
    return key;
}
function signed(body,key){return {body,signature:crypto.sign(null,encode(body),key).toString("base64")};}
function check(packet,key){
    assert(crypto.verify(null,encode(packet.body),key,Buffer.from(packet.signature,"base64")),
        "provider signature invalid");
    return packet.body;
}
function enrolled(raw,authority,expected,now=Date.now()){
    assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=16384&&hash(raw)===authority.providerEnrollmentSha256,
        "provider enrollment digest differs from signed deployment");
    const v=check(JSON.parse(raw),authority.deploymentPublicKey);
    assert(v.schema===protocol&&v.subjectSha256===expected.subjectSha256&&v.providerSha256===expected.providerSha256&&
        typeof v.descriptorSha256==="string"&&/^[a-f0-9]{64}$/.test(v.descriptorSha256)&&
        v.descriptorSha256===expected.descriptorSha256&&
        v.operation==="BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001"&&v.host==="DSG-SHARED"&&
        typeof v.sessionNonce==="string"&&/^[a-f0-9]{64}$/.test(v.sessionNonce)&&
        path.isAbsolute(v.directory)&&path.normalize(v.directory)===path.normalize(expected.directory),
        "provider enrollment scope differs");
    assert(Number.isSafeInteger(v.expiresMs)&&v.expiresMs>now,"provider enrollment expired");
    assert(typeof v.witnessAppId==="string"&&v.witnessAppId.trim()===v.witnessAppId&&
        v.witnessAppId.length>0&&v.witnessAppId.length<=512&&
        Number.isSafeInteger(v.witnessSession)&&v.witnessSession>0&&v.witnessSession<=4294967295,
        "signed witness scope missing");
    assert(v.ownerPublic!==v.peerPublic,"provider and owner key reused");
    assertTerminalControlLabel(v.terminalControlLabel);
    assert(typeof v.runDirectory==="string" &&
        /^O:[\\/]BKL046-Drizzle-pipe-smoke-[a-f0-9]{32}$/.test(v.runDirectory) &&
        v.runDirectory===expected.runDirectory,"signed run directory differs");
    pub(v.ownerPublic); pub(v.peerPublic);
    const enrollment=Object.freeze({...v});
    validatedEnrollments.add(enrollment);
    return enrollment;
}
function terminalControlFor(enrollment){
    assert(validatedEnrollments.has(enrollment),"verified provider enrollment required");
    return enrollment.terminalControlLabel;
}
function runDirectoryFor(enrollment){
    assert(validatedEnrollments.has(enrollment),"verified provider enrollment required");
    return enrollment.runDirectory;
}
async function confirmProvider(v,ownerPrivate,exchange,now=Date.now){
    assert(der(crypto.createPublicKey(ownerPrivate))===v.ownerPublic,"provider owner key differs");
    const issued=now(),expires=Math.min(issued+5000,v.expiresMs);
    assert(issued<expires,"provider enrollment expired");
    const request=signed({schema:readiness,subjectSha256:v.subjectSha256,sessionNonce:v.sessionNonce,
        nonce:crypto.randomBytes(32).toString("hex"),issued,expires},ownerPrivate);
    const reply=check(await exchange(request,expires),pub(v.peerPublic));
    const current=now();
    assert(reply.schema===readiness&&reply.requestSha256===hash(encode(request.body))&&reply.ready===true&&
        Number.isSafeInteger(reply.observed)&&reply.observed>=issued&&reply.observed<=current&&current<expires,
        "provider readiness not current for this request");
    return true;
}
async function replyProvider(v,peerPrivate,request,probe,now=Date.now){
    assert(der(crypto.createPublicKey(peerPrivate))===v.peerPublic,"provider peer key differs");
    const body=check(request,pub(v.ownerPublic));
    const current=now();
    assert(body.schema===readiness&&body.subjectSha256===v.subjectSha256&&body.sessionNonce===v.sessionNonce&&
        Number.isSafeInteger(body.issued)&&Number.isSafeInteger(body.expires)&&
        body.issued<=current&&current<body.expires&&body.expires<=v.expiresMs&&body.expires-body.issued<=5000&&
        /^[a-f0-9]{64}$/.test(body.nonce),"provider readiness challenge out of scope");
    assert.equal(await probe(),true,"provider observation unavailable");
    const observed=now();
    assert(observed<body.expires,"provider readiness expired");
    return signed({schema:readiness,requestSha256:hash(encode(body)),ready:true,observed},peerPrivate);
}
module.exports={enrolled,terminalControlFor,runDirectoryFor,confirmProvider,replyProvider};
