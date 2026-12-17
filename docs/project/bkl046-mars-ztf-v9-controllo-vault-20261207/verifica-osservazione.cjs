"use strict";

const fs=require("node:fs"), crypto=require("node:crypto");
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
function need(ok,reason){if(!ok)throw Error(reason);}
const canon=value=>value===null||typeof value!=="object"?value:Array.isArray(value)?value.map(canon):
    Object.fromEntries(Object.keys(value).sort().map(key=>[key,canon(value[key])]));
const encode=value=>Buffer.from(JSON.stringify(canon(value)),"utf8");
function decode(raw){
    const value=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw));
    need(value && !Array.isArray(value) && encode(value).equals(raw),"ZTF_OBSERVER_CANONICAL");
    return value;
}
function binary(value,cap){
    need(typeof value==="string" && value.length>0 && value.length<=4*Math.ceil(cap/3),"ZTF_OBSERVER_BYTES");
    const buffer=Buffer.from(value,"base64");
    need(buffer.length<=cap && buffer.toString("base64")===value,"ZTF_OBSERVER_BYTES");
    return buffer;
}
function fields(value,names){
    need(value && Object.keys(value).sort().join()===names.slice().sort().join(),"ZTF_OBSERVER_FIELDS");
}
function check(input){
    const observerKey=binary(input.observerPublic,256);
    need(hash(observerKey)===input.observerSha256 &&
        input.observerPublic!==input.operatorPublic,"ZTF_OBSERVER_KEY_PIN");
    const key=crypto.createPublicKey({key:observerKey,type:"spki",format:"der"});
    need(key.asymmetricKeyType==="ed25519" && key.export({type:"spki",format:"der"}).equals(observerKey),
        "ZTF_OBSERVER_KEY_TYPE");
    const raw=binary(input.packet,8192);
    const envelope=decode(raw);
    fields(envelope,["body","signature"]);
    const signed=binary(envelope.signature,64);
    need(signed.length===64 && crypto.verify(null,encode(envelope.body),key,signed),"ZTF_OBSERVER_SIGNATURE");
    const snapshot=envelope.body;
    fields(snapshot,["schema","scope","pendingPermit","pendingPermitSha256","observedAtMs","validUntilMs"]);
    need(snapshot.schema==="BKL046_ZTF_V9_PERMIT_OBSERVATION_V1" &&
        encode(snapshot.scope).equals(encode(input.scope)),"ZTF_OBSERVER_SCOPE");
    const now=Date.now();
    need([snapshot.observedAtMs,snapshot.validUntilMs].every(Number.isSafeInteger) &&
        snapshot.observedAtMs<=now && now<snapshot.validUntilMs &&
        snapshot.validUntilMs-snapshot.observedAtMs<=5000,"ZTF_OBSERVER_TIME");
    const permit=binary(snapshot.pendingPermit,4096);
    const body=decode(permit);
    need(hash(permit)===snapshot.pendingPermitSha256 && body.action===input.action &&
        body.operation===input.scope.operation && body.reservation===input.scope.reservation &&
        body.session===input.scope.session && body.sessionNonce===input.scope.sessionNonce &&
        body.operatorGrantSha256===input.scope.operatorGrantSha256,"ZTF_OBSERVER_PERMIT");
    return {permit:permit.toString("base64"),observedAtMs:snapshot.observedAtMs,
        validUntilMs:snapshot.validUntilMs};
}
try{
    const raw=fs.readFileSync(0);
    need(raw.length>0&&raw.length<=32768,"ZTF_OBSERVER_INPUT");
    process.stdout.write(JSON.stringify({ok:true,result:check(decode(raw))}));
}catch(error){
    process.stdout.write(JSON.stringify({ok:false,reason:/^ZTF_OBSERVER_[A-Z_]+$/.test(error.message)?
        error.message:"ZTF_OBSERVER_REJECTED"}));
}
