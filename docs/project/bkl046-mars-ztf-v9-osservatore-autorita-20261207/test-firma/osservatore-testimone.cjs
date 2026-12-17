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
    const raw=Buffer.from(line,"base64");
    const row=JSON.parse(raw);
    if (!encode(row).equals(raw) || row.schema!=="BKL046_ZTF_V9_PERMIT_OBSERVATION_V1")
        throw Error("FIXTURE_OBSERVATION_BODY");
    console.log(c.sign(null,raw,observer.privateKey).toString("base64"));
});
