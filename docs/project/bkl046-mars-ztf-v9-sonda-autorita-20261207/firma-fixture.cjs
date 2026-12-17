"use strict";

const readline=require("node:readline");
const crypto=require("node:crypto");
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const canon=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(canon):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,canon(x[key])]));
const encode=x=>Buffer.from(JSON.stringify(canon(x)));
const operation="BKL046_MARS_ZTF_ORIENTATION_ONLY";
const roles=["arb","rq","deployment","operator"];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
const pubs=Object.fromEntries(roles.map(role=>[role,keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64")]));
const sign=(body,role)=>encode({body,signature:crypto.sign(null,encode(body),keys[role].privateKey).toString("base64")});
const installed={launcherSha256:"a".repeat(64),pixInsightSha256:"b".repeat(64),
    r4ManifestSha256:"c".repeat(64),frozenInputsSha256:"d".repeat(64)};
const trustRaw=encode({schema:"ZTF_ORIENTATION_ROLE_TRUST_V1",...pubs});
const subjectRaw=encode({schema:"ZTF_ORIENTATION_SUBJECT_V1",operation,host:"DSG-SHARED",
    qualification:"READ_ONLY_ORIENTATION",...installed});
const subjectSha256=hash(subjectRaw);
const review={schema:"ZTF_ORIENTATION_REVIEW_V1",operation,subjectSha256,decision:"APPROVED"};
const arbRaw=sign({...review,role:"ARB"},"arb");
const rqRaw=sign({...review,role:"RQ",arbSha256:hash(arbRaw)},"rq");
const foreignRq=sign({...review,role:"RQ",arbSha256:"0".repeat(64)},"rq");
const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
const sessionNonce=crypto.randomBytes(16).toString("hex");
const enrollmentRaw=sign({schema:"ZTF_ORIENTATION_ENROLLMENT_V1",operation,sessionNonce,subjectSha256,
    arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),operatorPublic:pubs.operator,...time},"deployment");
const ownerRaw=sign({schema:"ZTF_ORIENTATION_OPERATOR_GRANT_V1",operation,sessionNonce,enrollmentSha256:hash(enrollmentRaw),
    maxStarts:1,actions:["ACQUIRE","START_ORIENTATION_PROBE","CLOSE_ORIENTATION_PROBE","RELEASE_ORIENTATION_PROBE"],...time},"operator");
const base=Object.fromEntries(Object.entries({trustRaw,subjectRaw,arbRaw,rqRaw,enrollmentRaw,ownerRaw})
    .map(([key,value])=>[key,value.toString("base64")]));
console.log(JSON.stringify({config:{...base,subjectSha256,trustSha256:hash(trustRaw),installed},foreignRq:foreignRq.toString("base64")}));
readline.createInterface({input:process.stdin}).on("line",line=>{
    const row=JSON.parse(line);
    const now=Date.now();
    const permit={schema:"ZTF_ORIENTATION_ACTION_PERMIT_V1",request:row.request,claimSha256:row.claim,
        sessionNonce,grantSha256:hash(ownerRaw),notBeforeMs:now-1000,expiresAtMs:now+(row.expired?-10:5000)};
    console.log(sign(permit,row.foreignRole?"deployment":"operator").toString("base64"));
});
