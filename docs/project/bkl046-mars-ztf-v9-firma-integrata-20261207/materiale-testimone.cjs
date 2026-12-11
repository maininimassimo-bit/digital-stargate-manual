"use strict";
const fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto");
const {directoryIdentity}=require("./consumo.cjs");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const canon=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(canon):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,canon(x[key])]));
const encode=x=>Buffer.from(JSON.stringify(canon(x)),"ascii");
const hash=x=>crypto.createHash("sha256").update(x).digest("hex");
const keys=Object.fromEntries(["arb","rq","deployment","operator"].map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
const pubs=Object.fromEntries(Object.entries(keys).map(([name,value])=>[name,
    value.publicKey.export({format:"der",type:"spki"}).toString("base64")]));
const sign=(body,role)=>encode({body,signature:crypto.sign(null,encode(body),keys[role].privateKey).toString("base64")});
const installedDescriptorRaw=fs.readFileSync(path.join(__dirname,"descrittore.json"));
const descriptor=JSON.parse(installedDescriptorRaw);
const {operation,host}=descriptor;
const program={launcherSha256:hash(fs.readFileSync(path.join(__dirname,"ponte-stdio.cjs"))),
    pixInsightSha256:descriptor.pixInsightSha256,r4ManifestSha256:descriptor.r4ManifestSha256,
    descriptorSha256:hash(installedDescriptorRaw),slot:descriptor.slot,evidenceSha256:descriptor.evidenceSha256};
const trustRaw=encode({schema:"ZTF_SCIENCE_ROLE_TRUST_V1",...pubs});
const subjectRaw=encode({schema:"ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1",operation,host,launcherComplete:true,...program});
const subjectSha256=hash(subjectRaw);
const review={schema:"ZTF_SCIENCE_REVIEW_V1",operation,decision:"APPROVED",subjectSha256};
const arbRaw=sign({...review,role:"ARB"},"arb"),rqRaw=sign({...review,role:"RQ",arbSha256:hash(arbRaw)},"rq");
const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
const sessionNonce=crypto.randomBytes(16).toString("hex");
const enrollmentRaw=sign({schema:"ZTF_SCIENCE_NATIVE_ENROLLMENT_V1",operation,host,subjectSha256,
    arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),...program,...time,sessionNonce,operatorPublic:pubs.operator},"deployment");
const ownerRaw=sign({schema:"ZTF_SCIENCE_OPERATOR_GRANT_V1",enrollmentSha256:hash(enrollmentRaw),operation,sessionNonce,
    actions:["ACQUIRE","START_NATIVE","CLOSE_NATURAL","RELEASE"],maxStarts:1,...time},"operator");
const permit=request=>sign({schema:"ZTF_SCIENCE_ACTION_PERMIT_V1",...request,sessionNonce,operatorGrantSha256:hash(ownerRaw),...time},"operator").toString("base64");
const encoded=Object.fromEntries(Object.entries({trustRaw,subjectRaw,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
    installedDescriptorRaw}).map(([name,value])=>[name,value.toString("base64")]));
const configuration={...encoded,trustSha256:hash(trustRaw),subjectSha256,
    installedLauncherSha256:program.launcherSha256,installedPixInsightSha256:program.pixInsightSha256,
    installedR4ManifestSha256:program.r4ManifestSha256,installedEvidenceSha256:program.evidenceSha256,
    validatedLaunchBindingSha256:input.start.bindingSha256,
    claimDirectory:input.directory,claimIdentity:directoryIdentity(input.directory)};
const secret=keys.operator.privateKey.export({format:"der",type:"pkcs8"});
try{console.log(JSON.stringify({configuration,vaultKey:secret.toString("base64")}));}
finally{secret.fill(0);}
