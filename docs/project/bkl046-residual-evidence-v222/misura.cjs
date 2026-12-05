"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),c=require("node:crypto");
const {fromProtectedPolicy,checkReady,serveReady}=require("./readiness_wire.cjs");
const root=process.argv[2], sha=raw=>c.createHash("sha256").update(raw).digest("hex");
const der=key=>key.export({type:"spki",format:"der"}).toString("base64");
async function scenario(name){
    const dir=path.join(root,name);
    fs.mkdirSync(dir);
    const deploy=c.generateKeyPairSync("ed25519"), owner=c.generateKeyPairSync("ed25519"), peer=c.generateKeyPairSync("ed25519");
    const trust=Buffer.from(JSON.stringify({DEPLOY:der(deploy.publicKey)}));
    fs.writeFileSync(path.join(dir,"trust.json"),trust);
    const body={schema:"BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V1",operation:"BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001",
        host:"DSG-SHARED",directory:dir,subjectSha256:"a".repeat(64),providerSha256:"b".repeat(64),
        sessionNonce:"c".repeat(64),ownerPublic:der(owner.publicKey),peerPublic:der(peer.publicKey),
        expiresMs:Date.now()+(name==="provider-unavailable"?400:16000)};
    const raw=Buffer.from(JSON.stringify({body,signature:c.sign(null,Buffer.from(JSON.stringify(body)),deploy.privateKey).toString("base64")}));
    const providerEnrollmentFile=path.join(dir,"enrollment.json");
    fs.writeFileSync(providerEnrollmentFile,raw);
    const policy={...body,reviewDirectory:dir,providerEnrollmentFile,providerEnrollmentSha256:sha(raw),trustSha256:sha(trust),
        console:{...body,sessionNonce:name==="foreign-session"?"d".repeat(64):body.sessionNonce}};
    const authorize=()=>fromProtectedPolicy(policy,{providerEnrollmentSha256:sha(raw)},fs.readFileSync);
    if(name==="foreign-session"){
        assert.throws(authorize,/differs from enrollment/);
        assert(!fs.existsSync(path.join(dir,"layout-ready-request.json")));
        return "refused";
    }
    const enrollment=authorize();
    const responder=serveReady(enrollment,peer.privateKey,async()=>name!=="provider-unavailable",body.expiresMs);
    if(name==="provider-unavailable"){
        const [ownerResult,peerResult]=await Promise.allSettled([checkReady(enrollment,owner.privateKey),responder]);
        assert(ownerResult.status==="rejected"&&peerResult.status==="rejected");
        assert(!fs.existsSync(path.join(dir,"layout-ready-response.json")));
        return "refused";
    }
    assert.equal(await checkReady(enrollment,owner.privateKey),true);
    await responder;
    await assert.rejects(checkReady(enrollment,owner.privateKey),/EEXIST/);
    return "accepted";
}
(async()=>{
    fs.mkdirSync(root);
    const scenarios={};
    for(const name of ["success","foreign-session","provider-unavailable"])scenarios[name]=await scenario(name);
    const result={schema:"BKL046_DRIZZLE_PROVIDER_READINESS_WIRE_TEST_V1",scenarios,
        duplicateRequestRejected:true,testKeysOnly:true,providerProbeSimulated:true,
        admissionRequested:false,nativeExecutions:0,scientificClosures:0};
    fs.writeFileSync(path.join(root,"riepilogo.json"),JSON.stringify(result),{flag:"wx"});
    console.log(JSON.stringify(result));
})().catch(error=>{console.error(error);process.exitCode=1;});
