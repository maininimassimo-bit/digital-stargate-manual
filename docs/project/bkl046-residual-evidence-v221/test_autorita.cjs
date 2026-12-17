"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const {verifyAuthority}=require("./autorita.cjs");
const out=process.argv[2];
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const anchor={subjectSha256:"a".repeat(64),providerSha256:"b".repeat(64),r4ManifestSha256:"c".repeat(64),providerEnrollmentSha256:"e".repeat(64)};
const now=10000;
function exercise(name) {
    const root=path.join(out,name);
    fs.mkdirSync(root);
    const roles=Object.fromEntries(["ARB","RQ","DEPLOY"].map(id=>[id,crypto.generateKeyPairSync("ed25519")]));
    const trust={schema:"BKL046_DRIZZLE_AUTHORITY_TRUST_V1"};
    for(const [role,identity] of Object.entries(roles))
        trust[role]=identity.publicKey.export({type:"spki",format:"der"}).toString("base64");
    if(name==="role-reuse") trust.RQ=trust.ARB;
    function put(leaf,object){
        const raw=Buffer.from(JSON.stringify(object));
        fs.writeFileSync(path.join(root,leaf),raw,{flag:"wx"});
        return hash(raw);
    }
    const trustSha256=put("trust.json",trust);
    const common={host:"DSG-SHARED",operation:"BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001",
                  subjectSha256:anchor.subjectSha256,issuedMs:100,expiresMs:11000};
    function sign(role,body,signer=role){
        const signature=crypto.sign(null,Buffer.from(JSON.stringify(body)),roles[signer].privateKey).toString("base64");
        return put(role+".json",{body,signature});
    }
    const arb=sign("ARB",{...common,schema:"BKL046_DRIZZLE_EXACT_REVIEW_V1",role:"ARB",
        subjectSha256:name==="different-subject"?"d".repeat(64):common.subjectSha256,
        decision:name==="rejected-review"?"REJECTED":"APPROVED"});
    const rq=sign("RQ",{...common,schema:"BKL046_DRIZZLE_EXACT_REVIEW_V1",role:"RQ",issuedMs:200,
        arbSha256:name==="different-arb"?"d".repeat(64):arb,decision:"APPROVED",
        expiresMs:name==="expired"?now:common.expiresMs},name==="wrong-signer"?"ARB":"RQ");
    if(name!=="missing-deploy"){
        sign("DEPLOY",{...common,schema:"BKL046_DRIZZLE_EXACT_DEPLOYMENT_V1",issuedMs:300,
            host:name==="wrong-host"?"OTHER":common.host,arbSha256:arb,rqSha256:rq,
            providerSha256:name==="different-provider"?"d".repeat(64):anchor.providerSha256,
            r4ManifestSha256:anchor.r4ManifestSha256,providerEnrollmentSha256:name==="different-enrollment"?"f".repeat(64):anchor.providerEnrollmentSha256});
    }
    if(name==="changed-receipt"){
        const file=path.join(root,"RQ.json");
        const envelope=JSON.parse(fs.readFileSync(file));
        envelope.body.expiresMs++;
        fs.writeFileSync(file,JSON.stringify(envelope));
    }
    const verify=()=>verifyAuthority(root,{...anchor,trustSha256:name==="different-trust"?"d".repeat(64):trustSha256},now);
    if(name==="success"){
        const result=verify();
        assert(result.arbApproved&&result.rqApproved&&result.deploymentAuthenticated);
        assert.equal(result.arbSha256,arb);
        assert.equal(result.rqSha256,rq);
        return "accepted";
    }
    const error={
        "role-reuse":/authority roles/, "different-subject":/scope differs/, "rejected-review":/approval required/,
        "different-arb":/exact ARB/, "expired":/expired/, "wrong-signer":/signature/,
        "missing-deploy":/ENOENT/, "wrong-host":/scope differs/, "different-provider":/bind both reviews/,
        "different-enrollment":/bind both reviews/,"changed-receipt":/signature/,"different-trust":/trust root differs/,
    };
    assert.throws(verify,error[name]);
    return "refused";
}
const names=["success","role-reuse","different-subject","rejected-review","different-arb","expired",
    "wrong-signer","missing-deploy","wrong-host","different-provider","different-enrollment","changed-receipt","different-trust"];
const scenarios=Object.fromEntries(names.map(name=>[name,exercise(name)]));
console.log(JSON.stringify({schema:"BKL046_DRIZZLE_EXACT_AUTHORITY_TEST_V1",scenarios,
    testKeysOnly:true,canonicalRegistryAccessed:false,admissionRequested:false,nativeExecutions:0,scientificClosures:0}));
