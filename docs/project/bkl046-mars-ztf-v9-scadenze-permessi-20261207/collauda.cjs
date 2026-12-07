"use strict";
const assert=require("node:assert/strict"), crypto=require("node:crypto"), fs=require("node:fs"), path=require("node:path");
const {openAuthority}=require("./autorita.cjs");
const {openPermitIssuer}=require("./emittente.cjs");
const {bindClaimStore,directoryIdentity}=require("./consumo.cjs");
const canon=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(canon):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,canon(x[key])]));
const encode=x=>Buffer.from(JSON.stringify(canon(x)),"utf8");
const h=x=>crypto.createHash("sha256").update(x).digest("hex");
const keys=Object.fromEntries(["arb","rq","deployment","operator"].map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
const pubs=Object.fromEntries(Object.entries(keys).map(([name,value])=>[name,
    value.publicKey.export({format:"der",type:"spki"}).toString("base64")]));
const signed=(body,role)=>encode({body,signature:crypto.sign(null,encode(body),keys[role].privateKey).toString("base64")});
const installedDescriptorRaw=fs.readFileSync(path.join(__dirname,"descrittore.json"));
const descriptor=JSON.parse(installedDescriptorRaw);
const {operation,host}=descriptor;
const program={launcherSha256:h(fs.readFileSync(path.join(__dirname,"autorita.cjs"))),
    pixInsightSha256:descriptor.pixInsightSha256,r4ManifestSha256:descriptor.r4ManifestSha256,
    descriptorSha256:h(installedDescriptorRaw),slot:descriptor.slot,evidenceSha256:descriptor.evidenceSha256};
const trustRaw=encode({schema:"ZTF_SCIENCE_ROLE_TRUST_V1",...pubs});
const subjectRaw=encode({schema:"ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1",operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:"ZTF_SCIENCE_REVIEW_V1",operation,decision:"APPROVED",subjectSha256};
const arbRaw=signed({...review,role:"ARB"},"arb"),rqRaw=signed({...review,role:"RQ",arbSha256:h(arbRaw)},"rq");
const realNow=Date.now;
const beginning=realNow();
let tick=beginning;
Date.now=()=>tick;
const time={notBeforeMs:beginning-4000,expiresAtMs:beginning+60000};
const scratch=fs.mkdtempSync(path.join(__dirname,"lab-emissione-"));
let sequence=0;
function fixture(variant){
    const reservation=crypto.randomUUID(),session=2;
    const directory=path.join(scratch,String(++sequence));fs.mkdirSync(directory);
    const sessionNonce=crypto.randomBytes(16).toString("hex");
    const enrollmentRaw=signed({schema:"ZTF_SCIENCE_NATIVE_ENROLLMENT_V1",operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:pubs.operator},"deployment");
    const ownerRaw=signed({schema:"ZTF_SCIENCE_OPERATOR_GRANT_V1",enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:["ACQUIRE","START_NATIVE","CLOSE_NATURAL","RELEASE"],maxStarts:1,...time},"operator");
    const start={operation,reservation,session,action:"START_NATIVE",slot:1,profileSlot:221,bindingSha256:"a".repeat(64),
        entrySha256:descriptor.pjsrSha256,argvSha256:"b".repeat(64),startupScriptSha256:"c".repeat(64)};
    const scope={operation,reservation,session,slot:1,descriptorSha256:program.descriptorSha256,
        bindingSha256:start.bindingSha256,request:"issuer-fixture",nonce:crypto.randomBytes(16).toString("hex")};
    const original={pid:123,hwnd:456,session,creationFiletime:"134400000000000000",originalHandleVerified:true};
    const terminal={...scope,receiptSha256:"d".repeat(64),receiptReadSha256:"e".repeat(64),continuationStartSha256:"f".repeat(64),
        readbackVerified:true,outcome:"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"};
    const {pid,hwnd,creationFiletime}=original;
    const close={...scope,pid,hwnd,creationFiletime,action:"CLOSE_NATURAL",terminalSha256:terminal.receiptSha256,frameSha256:"1".repeat(64)};
    const admission={operation,reservation,session,originalParentPid:100,activeSha256:"a".repeat(64),originalSha256:"b".repeat(64)};
    let signs=0,prepared={...start};
    const options={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        installedDescriptorRaw,validatedLaunchBindingSha256:start.bindingSha256,
        installedLauncherSha256:program.launcherSha256,installedPixInsightSha256:program.pixInsightSha256,
        installedR4ManifestSha256:program.r4ManifestSha256,installedEvidenceSha256:program.evidenceSha256,
        readReservation:()=>({...admission}),readOriginal:()=>({...original}),readTerminal:()=>({...terminal}),
        readPreparedStart:()=>({...prepared}),verifyExit:()=>true};
    function claim(name){
        const directoryPath=path.join(directory,name);
        if(!fs.existsSync(directoryPath))fs.mkdirSync(directoryPath);
        return bindClaimStore(directoryPath,directoryIdentity(directoryPath));
    }
    const signInsideVault=body=>{
        signs++;
        if(variant==="changedStart") prepared={...prepared,argvSha256:"0".repeat(64)};
        if(variant==="changedTerminal" && signs===2)terminal.receiptReadSha256="0".repeat(64);
        return crypto.sign(null,body,keys[variant==="wrongKey"?"arb":"operator"].privateKey);
    };
    const issuerOptions={...options,signInsideVault,claimStore:claim("issuer")};
    const issuer=openPermitIssuer(issuerOptions);
    const verifier=openAuthority({...options,claimStore:claim("verifier")});
    issuer.acquire();verifier.acquire();
    return {start,close,issuer,verifier,issuerOptions,signs:()=>signs,
        changeAdmission:()=>admission.activeSha256="0".repeat(64)};
}
const results=[];
try{
    for(const mode of ["ordinary","foreignStart","foreignClose","changedStart","changedTerminal","wrongKey","reusedEnrollment",
        "longerThanStartPermit","expiredStartBeforeConsume","expiredCloseBeforeConsume","expiredGrant","r4ChangedWhileRunning"]){
        tick=beginning;
        const test=fixture(mode);
        let reason=null;
        try{
            if(mode==="reusedEnrollment")openPermitIssuer(test.issuerOptions).acquire();
            const start={...test.start};
            if(mode==="foreignStart")start.profileSlot=222;
            const staged=test.issuer.issue(start);
            const startProof=test.verifier.start(start,staged);
            if(mode==="expiredStartBeforeConsume")tick=startProof.expiresMs;
            assert.equal(test.verifier.consumeStart(startProof,start),true);
            if(mode==="longerThanStartPermit"){
                tick=startProof.expiresMs+25000;
                assert.equal(test.verifier.assertRunning(start.reservation),true);
            }
            if(mode==="expiredGrant")tick=time.expiresAtMs;
            if(mode==="r4ChangedWhileRunning")test.changeAdmission();
            const close={...test.close};
            if(mode==="foreignClose")close.terminalSha256="0".repeat(64);
            const closing=test.issuer.issue(close);
            const closeProof=test.verifier.close(close,closing);
            if(mode==="expiredCloseBeforeConsume")tick=closeProof.expiresMs;
            assert.equal(test.verifier.consumeClose(closeProof,close),true);
        }catch(error){reason=error.message;}
        const expected={ordinary:[null,2],foreignStart:["MARS_AUTH_START_SCOPE",0],
            foreignClose:["MARS_AUTH_CLOSE_TERMINAL",1],changedStart:["MARS_AUTH_START_SCOPE",1],
            changedTerminal:["MARS_AUTH_ISSUER_TERMINAL_DRIFT",2],wrongKey:["MARS_AUTH_SIGNATURE",1],
            reusedEnrollment:["MARS_CLAIM_ALREADY_CONSUMED",0],
            longerThanStartPermit:[null,2],expiredStartBeforeConsume:["MARS_AUTH_PERMIT_EXPIRED",1],
            expiredCloseBeforeConsume:["MARS_AUTH_PERMIT_EXPIRED",2],expiredGrant:["MARS_AUTH_ENROLLMENT_TIME",1],
            r4ChangedWhileRunning:["MARS_AUTH_RESERVATION_DRIFT",1]};
        assert.deepEqual([reason,test.signs()],expected[mode]);
        results.push({case:mode,reason,vaultCalls:test.signs(),bothPermitsVerified:reason===null});
    }
}finally{
    Date.now=realNow;
    for(const leaf of fs.readdirSync(scratch)){
        const folder=path.join(scratch,leaf);
        for(const claim of fs.readdirSync(folder)){
            const directory=path.join(folder,claim);
            for(const record of fs.readdirSync(directory))fs.unlinkSync(path.join(directory,record));
            fs.rmdirSync(directory);
        }
        fs.rmdirSync(folder);
    }
    fs.rmdirSync(scratch);
}
console.log(JSON.stringify({cases:results,fixtureEd25519:true,isolatedClaims:true,
    productionSignerStarted:false,canonicalRegistryWritten:false,pixInsightStarted:false}));
