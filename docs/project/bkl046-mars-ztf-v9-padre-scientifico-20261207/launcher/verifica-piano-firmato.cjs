"use strict";

const fs=require("node:fs");
const crypto=require("node:crypto");
const hash=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const pin=/^[a-f0-9]{64}$/;
function need(ok,reason){if(!ok)throw Error(reason);}
const canon=value=>value===null||typeof value!=="object"?value:Array.isArray(value)?value.map(canon):
    Object.fromEntries(Object.keys(value).sort().map(key=>[key,canon(value[key])]));
const encode=value=>Buffer.from(JSON.stringify(canon(value)),"utf8");
function fields(row,names){
    need(row&&typeof row==="object"&&!Array.isArray(row)&&Object.keys(row).sort().join()===names.sort().join(),
         "ZTF_BOUND_PLAN_FIELDS");
}
function binary(text){
    need(typeof text==="string"&&0<text.length&&text.length<=65536,"ZTF_BOUND_PLAN_BYTES");
    const bytes=Buffer.from(text,"base64");
    need(bytes.toString("base64")===text,"ZTF_BOUND_PLAN_BYTES");
    return bytes;
}
function decode(raw){
    const row=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw));
    need(encode(row).equals(raw),"ZTF_BOUND_PLAN_ENCODING");
    return row;
}
function check(input){
    fields(input,["trust","trustSha256","envelope","bindingSha256","claim","admission"]);
    const trustRaw=binary(input.trust);
    need(pin.test(input.trustSha256)&&hash(trustRaw)===input.trustSha256,"ZTF_BOUND_PLAN_TRUST_PIN");
    const trust=decode(trustRaw);
    const roles=["arb","rq","deployment","operator"];
    fields(trust,["schema",...roles]);
    need(trust.schema==="ZTF_SCIENCE_ROLE_TRUST_V1"&&new Set(roles.map(role=>trust[role])).size===roles.length,
         "ZTF_BOUND_PLAN_TRUST_ROLES");
    const publicKey=crypto.createPublicKey({key:binary(trust.operator),type:"spki",format:"der"});
    need(publicKey.asymmetricKeyType==="ed25519"&&publicKey.export({type:"spki",format:"der"}).toString("base64")===trust.operator,
         "ZTF_BOUND_PLAN_KEY");
    const packet=decode(binary(input.envelope));
    fields(packet,["body","signature"]);
    const signature=binary(packet.signature);
    need(signature.length===64&&crypto.verify(null,encode(packet.body),publicKey,signature),"ZTF_BOUND_PLAN_SIGNATURE");
    const body=packet.body;
    fields(body,["schema","claimSha256","sessionNonce","binding"]);
    need(body.schema==="BKL046_ZTF_SIGNED_R4_PLAN_V1"&&input.claim.action==="ACQUIRE"&&
         pin.test(body.claimSha256)&&body.claimSha256===input.claim.claimSha256&&
         /^[a-f0-9]{32}$/.test(body.sessionNonce)&&body.sessionNonce===input.claim.sessionNonce,"ZTF_BOUND_PLAN_CLAIM");
    const binding=encode(body.binding);
    need(pin.test(input.bindingSha256)&&hash(binding)===input.bindingSha256&&
         Object.entries(input.admission).every(([key,value])=>body.binding[key]===value),"ZTF_BOUND_PLAN_SCOPE");
    return binding.toString("base64");
}
try{
    const raw=fs.readFileSync(0);
    need(0<raw.length&&raw.length<=128*1024,"ZTF_BOUND_PLAN_INPUT");
    process.stdout.write(JSON.stringify({binding:check(decode(raw))}));
}catch(error){
    process.stdout.write(JSON.stringify({reason:/^ZTF_BOUND_PLAN_[A-Z_]+$/.test(error.message)?
        error.message:"ZTF_BOUND_PLAN_REFUSED"}));
    process.exitCode=2;
}
