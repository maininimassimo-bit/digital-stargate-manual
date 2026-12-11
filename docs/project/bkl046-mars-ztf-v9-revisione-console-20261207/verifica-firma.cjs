"use strict";

const crypto=require("node:crypto");
const fs=require("node:fs");
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const hash=/^[a-f0-9]{64}$/;
function fail(ok,code){if(!ok)throw Error(code);}
function canonical(value){
    if(value===null||typeof value!=="object")return JSON.stringify(value);
    if(Array.isArray(value))return "["+value.map(canonical).join(",")+"]";
    return "{"+Object.keys(value).sort().map(key=>JSON.stringify(key)+":"+canonical(value[key])).join(",")+"}";
}
function decode(raw){
    fail(raw.length>0&&raw.length<=32768,"M20_DIAG_BOUNDS");
    const txt=raw.toString("ascii"),result=JSON.parse(txt);
    fail(Buffer.from(canonical(result),"ascii").equals(raw),"M20_DIAG_CANONICAL");
    return result;
}
function binary(value){
    fail(typeof value==="string"&&value.length<=65536,"M20_DIAG_BASE64");
    const bytes=Buffer.from(value,"base64");
    fail(bytes.toString("base64")===value,"M20_DIAG_BASE64");
    return bytes;
}
function fields(row,wanted,code){
    fail(row&&typeof row==="object"&&!Array.isArray(row)&&Object.keys(row).sort().join()===wanted.sort().join(),code);
}
function verify(input){
    fields(input,["trust","trustSha256","envelope","expected"],"M20_DIAG_INPUT");
    const trustRaw=binary(input.trust);
    fail(hash.test(input.trustSha256)&&sha(trustRaw)===input.trustSha256,"M20_DIAG_TRUST_PIN");
    const trust=decode(trustRaw);
    fields(trust,["schema","reviewer","publicKey"],"M20_DIAG_TRUST_FIELDS");
    fail(trust.schema==="BKL046_M20_DIAGNOSTIC_TRUST_V1"&&typeof trust.reviewer==="string"&&
         /^[!-~]{1,128}$/.test(trust.reviewer),"M20_DIAG_TRUST_ROLE");
    const publicKey=crypto.createPublicKey({key:binary(trust.publicKey),type:"spki",format:"der"});
    fail(publicKey.asymmetricKeyType==="ed25519"&&publicKey.export({type:"spki",format:"der"}).toString("base64")===
         trust.publicKey,"M20_DIAG_PUBLIC_KEY");
    const packet=decode(binary(input.envelope));
    fields(packet,["body","signature"],"M20_DIAG_ENVELOPE");
    const signature=binary(packet.signature);
    const bodyRaw=Buffer.from(canonical(packet.body),"ascii");
    fail(signature.length===64&&crypto.verify(null,bodyRaw,publicKey,signature),"M20_DIAG_SIGNATURE");
    const expected={...input.expected,schema:"BKL046_M20_DIAGNOSTIC_REVIEW_V1",reviewer:trust.reviewer};
    fail(canonical(expected)===canonical(packet.body),"M20_DIAG_SCOPE");
    return true;
}
if(require.main===module){
    try{
        const raw=fs.readFileSync(0);
        fail(raw.length>0&&raw.length<=160*1024,"M20_DIAG_INPUT_BOUNDS");
        process.stdout.write(JSON.stringify({verified:verify(JSON.parse(raw.toString("utf8")))}));
    }catch(error){
        process.stdout.write(JSON.stringify({verified:false,reason:error.message}));
        process.exitCode=2;
    }
}
module.exports={verify};
