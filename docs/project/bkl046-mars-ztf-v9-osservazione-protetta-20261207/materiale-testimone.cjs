"use strict";
const fs=require("node:fs"), c=require("node:crypto");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const canon=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(canon):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,canon(x[key])]));
const encode=x=>Buffer.from(JSON.stringify(canon(x)),"utf8");
const h=x=>c.createHash("sha256").update(x).digest("hex");
const observer=c.generateKeyPairSync("ed25519"),operator=c.generateKeyPairSync("ed25519");
const observerKey=observer.publicKey.export({format:"der",type:"spki"});
const operatorKey=operator.publicKey.export({format:"der",type:"spki"});
const fixtureSecret=operator.privateKey.export({format:"der",type:"pkcs8"});
const now=Date.now();
const permit=Buffer.from(input.pendingPermit,"base64");
function signed(changes,key=observer.privateKey){
    const body={schema:"BKL046_ZTF_V9_PERMIT_OBSERVATION_V1",scope:input.scope,
        pendingPermit:input.pendingPermit,pendingPermitSha256:h(permit),
        observedAtMs:now,validUntilMs:now+5000,...changes};
    return encode({body,signature:c.sign(null,encode(body),key).toString("base64")}).toString("base64");
}
try{
    process.stdout.write(JSON.stringify({
        observerPublic:observerKey.toString("base64"),observerSha256:h(observerKey),
        operatorPublic:operatorKey.toString("base64"),fixtureSecret:fixtureSecret.toString("base64"),
        correct:signed({}),expired:signed({observedAtMs:now-6000,validUntilMs:now-1000}),
        foreign:signed({scope:{...input.scope,reservation:c.randomUUID()}}),
        wrongSignature:signed({},operator.privateKey),wrongBody:signed({pendingPermitSha256:"0".repeat(64)})
    }));
}finally{fixtureSecret.fill(0);}
