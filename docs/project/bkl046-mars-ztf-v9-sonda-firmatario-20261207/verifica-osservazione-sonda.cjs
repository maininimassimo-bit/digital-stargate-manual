"use strict";

const fs=require("node:fs"),crypto=require("node:crypto");
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const canon=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(canon):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,canon(x[key])]));
const encode=x=>Buffer.from(JSON.stringify(canon(x)));
function need(ok,reason){if(!ok)throw Error(reason);}
function binary(value,cap){
    need(typeof value==="string"&&value.length<=4*Math.ceil(cap/3),"ZTF_PROBE_OBSERVER_BYTES");
    const bytes=Buffer.from(value,"base64");
    need(bytes.length>0&&bytes.length<=cap&&bytes.toString("base64")===value,"ZTF_PROBE_OBSERVER_BYTES");
    return bytes;
}
function decode(raw){
    const row=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw));
    need(row&&typeof row==="object"&&!Array.isArray(row)&&encode(row).equals(raw),"ZTF_PROBE_OBSERVER_ENCODING");
    return row;
}
function fields(row,names){
    need(row&&typeof row==="object"&&!Array.isArray(row)&&Object.keys(row).sort().join()===names.sort().join(),
         "ZTF_PROBE_OBSERVER_FIELDS");
}
function check(input){
    fields(input,["observerPublic","observerSha256","operatorPublic","requestSha256","admission","claim","packet"]);
    const rawKey=binary(input.observerPublic,256);
    need(hash(rawKey)===input.observerSha256&&input.observerPublic!==input.operatorPublic,
         "ZTF_PROBE_OBSERVER_KEY_PIN");
    const key=crypto.createPublicKey({key:rawKey,type:"spki",format:"der"});
    need(key.asymmetricKeyType==="ed25519"&&key.export({type:"spki",format:"der"}).equals(rawKey),
         "ZTF_PROBE_OBSERVER_KEY");
    const packet=decode(binary(input.packet,8192));
    fields(packet,["body","signature"]);
    const signature=binary(packet.signature,64);
    need(signature.length===64&&crypto.verify(null,encode(packet.body),key,signature),"ZTF_PROBE_OBSERVER_SIGNATURE");
    const body=packet.body;
    fields(body,["schema","requestSha256","admission","claim","observedAtMs","expiresAtMs"]);
    need(body.schema==="BKL046_ZTF_ORIENTATION_OBSERVER_PERMIT_V1"&&body.requestSha256===input.requestSha256&&
        encode(body.admission).equals(encode(input.admission))&&encode(body.claim).equals(encode(input.claim)),
        "ZTF_PROBE_OBSERVER_SCOPE");
    const now=Date.now();
    need(Number.isSafeInteger(body.observedAtMs)&&Number.isSafeInteger(body.expiresAtMs)&&
        body.observedAtMs<=now&&now<body.expiresAtMs&&body.expiresAtMs-body.observedAtMs<=5000,
        "ZTF_PROBE_OBSERVER_TIME");
    return true;
}
try{
    const raw=fs.readFileSync(0);
    need(raw.length>0&&raw.length<=32768,"ZTF_PROBE_OBSERVER_BYTES");
    process.stdout.write(JSON.stringify({verified:check(decode(raw))}));
}catch(error){
    process.stdout.write(JSON.stringify({verified:false,reason:/^ZTF_PROBE_OBSERVER_[A-Z_]+$/.test(error.message)?
        error.message:"ZTF_PROBE_OBSERVER_REJECTED"}));
    process.exitCode=2;
}
