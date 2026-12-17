"use strict";
const crypto=require("node:crypto");
const readline=require("node:readline");
const key=crypto.generateKeyPairSync("ed25519");
const raw=key.publicKey.export({format:"der",type:"spki"});
const encode=x=>Buffer.from(JSON.stringify(canon(x)));
const canon=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(canon):
    Object.fromEntries(Object.keys(x).sort().map(k=>[k,canon(x[k])]));
const hash=x=>crypto.createHash("sha256").update(x).digest("hex");
console.log(JSON.stringify({publicKey:raw.toString("base64"),sha256:hash(raw)}));
readline.createInterface({input:process.stdin}).on("line",line=>{
    const row=JSON.parse(line);
    if(row.body){
        const body=Buffer.from(row.body,"base64");
        if(!encode(JSON.parse(body)).equals(body))throw Error("FIXTURE_OBSERVATION_BODY");
        console.log(crypto.sign(null,body,key.privateKey).toString("base64"));
        return;
    }
    const raw=Buffer.from(row.pending,"base64"),now=Date.now();
    const body={schema:"BKL046_ZTF_ORIENTATION_OBSERVER_PERMIT_V1",admission:row.admission,claim:row.claim,
        requestSha256:row.wrongDigest?"0".repeat(64):hash(raw),observedAtMs:now-1000,expiresAtMs:now+(row.expired?-10:3500)};
    const signature=crypto.sign(null,encode(body),key.privateKey).toString("base64");
    console.log(encode({body,signature}).toString("base64"));
});
