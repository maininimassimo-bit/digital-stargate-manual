"use strict";
const assert=require("node:assert/strict"), fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto");
const {openAuthority}=require("./autorita.cjs");
const {bindClaimStore,directoryIdentity}=require("./consumo.cjs");
const order=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(order):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,order(x[key])]));
const encode=x=>Buffer.from(JSON.stringify(order(x)),"ascii");
const hash=x=>crypto.createHash("sha256").update(x).digest("hex");
const keys=Object.fromEntries(["arb","rq","deployment","operator"].map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
const pubs=Object.fromEntries(Object.entries(keys).map(([role,entry])=>[role,
    entry.publicKey.export({format:"der",type:"spki"}).toString("base64")]));
const sign=(body,role)=>encode({body,signature:crypto.sign(null,encode(body),keys[role].privateKey).toString("base64")});
const descriptorRaw=fs.readFileSync(path.join(__dirname,"descrittore.json"));
const descriptor=JSON.parse(descriptorRaw);
const program={launcherSha256:hash(fs.readFileSync(path.join(__dirname,"autorita.cjs"))),
    pixInsightSha256:descriptor.pixInsightSha256,r4ManifestSha256:descriptor.r4ManifestSha256,
    descriptorSha256:hash(descriptorRaw),slot:descriptor.slot,evidenceSha256:descriptor.evidenceSha256};
const {operation,host}=descriptor;
const subjectRaw=encode({schema:"ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1",operation,host,launcherComplete:true,...program});
const subjectSha256=hash(subjectRaw);
const review={schema:"ZTF_SCIENCE_REVIEW_V1",operation,decision:"APPROVED",subjectSha256};
const arbRaw=sign({...review,role:"ARB"},"arb"),rqRaw=sign({...review,role:"RQ",arbSha256:hash(arbRaw)},"rq");
const trustRaw=encode({schema:"ZTF_SCIENCE_ROLE_TRUST_V1",...pubs});
const entry=JSON.parse(fs.readFileSync(0,"utf8"));
assert.equal(entry.slot,1);
assert.equal(entry.profileSlot,221);
assert.equal(entry.operation,operation);
const {reservation,session}=entry;
const admission={operation,reservation,session,originalParentPid:123,activeSha256:"a".repeat(64),originalSha256:"b".repeat(64)};
const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
const scratch=fs.mkdtempSync(path.join(__dirname,"start-authority-"));
let sequence=0;
function open(){
    let prepared={...entry};
    const directory=path.join(scratch,String(++sequence));fs.mkdirSync(directory);
    const sessionNonce=crypto.randomBytes(16).toString("hex");
    const enrollmentRaw=sign({schema:"ZTF_SCIENCE_NATIVE_ENROLLMENT_V1",operation,host,subjectSha256,
        arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),...program,...time,sessionNonce,operatorPublic:pubs.operator},"deployment");
    const ownerRaw=sign({schema:"ZTF_SCIENCE_OPERATOR_GRANT_V1",enrollmentSha256:hash(enrollmentRaw),operation,sessionNonce,
        actions:["ACQUIRE","START_NATIVE","CLOSE_NATURAL","RELEASE"],maxStarts:1,...time},"operator");
    const permit=value=>sign({schema:"ZTF_SCIENCE_ACTION_PERMIT_V1",...value,sessionNonce,operatorGrantSha256:hash(ownerRaw),...time},"operator");
    const authority=openAuthority({trustRaw,trustSha256:hash(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation:()=>admission,claimStore:bindClaimStore(directory,directoryIdentity(directory)),
        installedDescriptorRaw:descriptorRaw,validatedLaunchBindingSha256:entry.bindingSha256,
        installedLauncherSha256:program.launcherSha256,installedPixInsightSha256:program.pixInsightSha256,
        installedR4ManifestSha256:program.r4ManifestSha256,installedEvidenceSha256:program.evidenceSha256,
        readOriginal:()=>null,readTerminal:()=>null,verifyExit:()=>false,readPreparedStart:()=>({...prepared})});
    authority.acquire();
    return {authority,permit,replace:value=>prepared=value};
}
try{
    const good=open(), proof=good.authority.start(entry,good.permit(entry));
    assert.equal(good.authority.consumeStart(proof,entry),true);
    assert.throws(()=>good.authority.consumeStart(proof,entry),/MARS_AUTH_ORDER/);
    for(const changes of [{profileSlot:222},{argvSha256:"0".repeat(64)},{startupScriptSha256:"0".repeat(64)}]){
        const test=open(), candidate={...entry,...changes};
        assert.throws(()=>test.authority.start(candidate,test.permit(candidate)),/MARS_AUTH_START_SCOPE/);
    }
    const test=open(), permit=test.authority.start(entry,test.permit(entry));
    test.replace({...entry,argvSha256:"0".repeat(64)});
    assert.throws(()=>test.authority.consumeStart(permit,entry),/MARS_AUTH_START_CUSTODY_DRIFT/);
    console.log(JSON.stringify({exactPermitConsumed:true,invalidRequestsRefused:3,replayRefused:true,
        driftAfterSignatureRefused:true,ephemeralFixtureKeys:true,pixInsightStarted:false}));
}finally{
    for(const leaf of fs.readdirSync(scratch)){
        const directory=path.join(scratch,leaf);
        for(const record of fs.readdirSync(directory))fs.unlinkSync(path.join(directory,record));
        fs.rmdirSync(directory);
    }
    fs.rmdirSync(scratch);
}
