"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),c=require("node:crypto");
const {execFileSync}=require("node:child_process");
const {enrolled,confirmProvider,replyProvider}=require("./provider_enrollment.cjs");
const sha=raw=>c.createHash("sha256").update(raw).digest("hex");
const der=key=>key.export({type:"spki",format:"der"}).toString("base64");
const dir=process.argv[2];
const now=()=>10000;
const deploy=c.generateKeyPairSync("ed25519"), owner=c.generateKeyPairSync("ed25519"), peer=c.generateKeyPairSync("ed25519");
const expected={subjectSha256:"a".repeat(64),providerSha256:"b".repeat(64),directory:dir};
const body={...expected,schema:"BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V1",host:"DSG-SHARED",
    operation:"BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001",sessionNonce:"c".repeat(64),expiresMs:15000,
    ownerPublic:der(owner.publicKey),peerPublic:der(peer.publicKey)};
function seal(body){
    const signature=c.sign(null,Buffer.from(JSON.stringify(body)),deploy.privateKey).toString("base64");
    return Buffer.from(JSON.stringify({body,signature}));
}
(async()=>{
    const raw=seal(body);
    const authority={providerEnrollmentSha256:sha(raw),deploymentPublicKey:deploy.publicKey};
    const live=enrolled(raw,authority,expected,now());
    const bridge=(request)=>replyProvider(live,peer.privateKey,request,async()=>true,now);
    assert.equal(await confirmProvider(live,owner.privateKey,bridge,now),true);
    await assert.rejects(confirmProvider(live,owner.privateKey,request=>
        replyProvider(live,peer.privateKey,request,async()=>false,now),now),/observation unavailable/);
    const saved=await bridge({body:{schema:"wrong"},signature:"wrong"}).catch(()=>null);
    assert.equal(saved,null);
    await assert.rejects(confirmProvider(live,owner.privateKey,async request=>{
        const replied=await bridge(request);
        replied.body.requestSha256="0".repeat(64);
        replied.signature=c.sign(null,Buffer.from(JSON.stringify(replied.body)),peer.privateKey).toString("base64");
        return replied;
    },now),/not current/);
    assert.throws(()=>enrolled(seal({...body,sessionNonce:"d".repeat(64)}),authority,expected,now()),
        /digest differs from signed deployment/);
    assert.throws(()=>enrolled(raw,authority,expected,15000),/expired/);
    fs.mkdirSync(dir);
    const deployment=path.join(dir,"deployment");
    fs.mkdirSync(deployment);
    const previous=JSON.parse(execFileSync(process.execPath,[path.join(__dirname,"test_autorita.cjs"),deployment]));
    assert.equal(previous.scenarios["different-enrollment"],"refused");
    const report={schema:"BKL046_DRIZZLE_PROVIDER_ENROLLMENT_TEST_V1",deploymentScenarios:Object.keys(previous.scenarios).length,
        readinessScenarios:["valid","unavailable","foreign-request","changed-enrollment","expired-enrollment"],
        testKeysOnly:true,providerProbeSimulated:true,admissionRequested:false,nativeExecutions:0,scientificClosures:0};
    fs.writeFileSync(path.join(dir,"riepilogo.json"),JSON.stringify(report),{flag:"wx"});
    console.log(JSON.stringify(report));
})().catch(error=>{console.error(error);process.exitCode=1;});
