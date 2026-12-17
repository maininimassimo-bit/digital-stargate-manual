"use strict";
const fs=require("node:fs"), c=require("node:crypto");
const canon=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(canon):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,canon(x[key])]));
const encode=x=>Buffer.from(JSON.stringify(canon(x)),"utf8");
const h=x=>c.createHash("sha256").update(x).digest("hex");
const observer=c.generateKeyPairSync("ed25519"),operator=c.generateKeyPairSync("ed25519");
const observerKey=observer.publicKey.export({format:"der",type:"spki"});
const operatorKey=operator.publicKey.export({format:"der",type:"spki"});
const ephemeral=operator.privateKey.export({format:"der",type:"pkcs8"});
try{
    console.log(JSON.stringify({observerPublic:observerKey.toString("base64"),observerSha256:h(observerKey),
        operatorPublic:operatorKey.toString("base64"),fixtureSecret:ephemeral.toString("base64")}));
}finally{ephemeral.fill(0);}
require("node:readline").createInterface({input:process.stdin}).on("line",line=>{
    const row=JSON.parse(line),raw=Buffer.from(row.pendingPermit,"base64"),now=Date.now();
    const body={schema:"BKL046_ZTF_V9_PERMIT_OBSERVATION_V1",scope:row.scope,
        pendingPermit:row.pendingPermit,pendingPermitSha256:h(raw),observedAtMs:now,validUntilMs:now+5000};
    console.log(encode({body,signature:c.sign(null,encode(body),observer.privateKey).toString("base64")}).toString("base64"));
});
