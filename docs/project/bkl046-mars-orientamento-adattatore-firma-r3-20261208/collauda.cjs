"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {verifyAttestation,issuePlan,canonical}=require("./prepara-ricevute.cjs");

const [subjectFile,trustFile,draftFile,bridgeFile]=process.argv.slice(2);
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const encode=value=>Buffer.from(canonical(value));
const subjectRaw=fs.readFileSync(subjectFile);
const subject=JSON.parse(subjectRaw);
const subjectSha256=sha(subjectRaw);
const publicTrust=fs.readFileSync(trustFile);
const draft=fs.readFileSync(draftFile,"utf8");
const {openProbeAuthority}=require(path.resolve(bridgeFile));
const commentId=1;
const metadata={
    id:commentId, user:{id:304545711,login:"maininimassimo-bit"}, author_association:"OWNER",
    issue_url:"https://api.github.com/repos/maininimassimo-bit/digital-stargate-manual/issues/659"
};
const attest=(trustRaw,body,overrides={})=>verifyAttestation({
    trustRaw,subjectRaw,commentId,comment:{...metadata,body,...overrides}
});
const cases=[];
function check(name,test){
    test();
    cases.push(name);
}
check("current public files match proposed comment",()=>{
    assert.equal(attest(publicTrust,draft).trustSha256,sha(publicTrust));
});
check("other author refused",()=>{
    assert.throws(()=>attest(publicTrust,draft,{user:{...metadata.user,id:2}}),/ZTF_EMIT_ATTESTER/);
});
check("historical text refused",()=>{
    assert.throws(()=>attest(publicTrust,"MARS v12"),/ZTF_EMIT_ATTESTATION/);
});
check("altered public pin refused",()=>{
    const bad=draft.replace(sha(publicTrust),"0".repeat(64));
    assert.throws(()=>attest(publicTrust,bad),/ZTF_EMIT_ATTESTATION/);
});

const roles=["arb","rq","deployment","operator"];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
const publicDer=role=>keys[role].publicKey.export({format:"der",type:"spki"});
const trustRaw=encode({
    schema:"ZTF_ORIENTATION_ROLE_TRUST_V1",
    ...Object.fromEntries(roles.map(role=>[role,publicDer(role).toString("base64")]))
});
const trustSha256=sha(trustRaw);
const commentBody=draft.trim().split(/\r?\n/).slice(0,4)
    .concat("trustSha256="+trustSha256,roles.map(role=>role+"SpkiSha256="+sha(publicDer(role)))).join("\n");
const attestation=attest(trustRaw,commentBody);
const reviewDecisionRaw=Object.fromEntries(["ARB","RQ"].map(role=>[role,encode({
    schema:"ZTF_ORIENTATION_PROTECTED_DECISION_V1",role,decision:"APPROVED",
    subjectSha256,launcherSha256:subject.launcherSha256
})]));
const approvedDecisionSha256=Object.fromEntries(
    Object.entries(reviewDecisionRaw).map(([role,raw])=>[role,sha(raw)])
);
const inputs={
    trustRaw,subjectRaw,attestation,expectedAttestation:attestation,reviewDecisionRaw,approvedDecisionSha256
};
const signer=(role,raw)=>encode({
    body:JSON.parse(raw),signature:crypto.sign(null,raw,keys[role].privateKey).toString("base64")
});
const plan=issuePlan(inputs);
const arbBody=plan.arb();
const arbRaw=signer("arb",arbBody);
const rqBody=plan.rq(arbRaw);
const rqRaw=signer("rq",rqBody);
const now=Date.now();
const window={sessionNonce:"3".repeat(32),notBeforeMs:now-1000,expiresAtMs:now+60000};
const grant={notBeforeMs:now,expiresAtMs:now+30000};
const enrollmentBody=plan.enrollment(arbRaw,rqRaw,window,now);
const enrollmentRaw=signer("deployment",enrollmentBody);
const ownerRaw=signer("operator",plan.operator(arbRaw,rqRaw,enrollmentRaw,grant,now));
check("real bridge accepts exact fixture chain without side effects",()=>{
    const untouched=()=>assert.fail("Unexpected state access");
    const installed=Object.fromEntries(Object.entries(subject).filter(([field])=>field.endsWith("Sha256")));
    assert.ok(openProbeAuthority({
        trustRaw,trustSha256,subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,installed,
        claimStore:{claim:untouched,bind:untouched,join:untouched},readLive:untouched,
        readPrepared:untouched,readCloseEvidence:untouched,readExitEvidence:untouched,signInsideVault:untouched
    }));
});
check("different pinned attestation refused",()=>{
    assert.throws(()=>issuePlan({
        ...inputs,expectedAttestation:{...attestation,commentId:2}
    }),/ZTF_EMIT_ATTESTATION_PIN/);
});
check("other review role refused despite matching pin",()=>{
    const wrong={...reviewDecisionRaw,ARB:reviewDecisionRaw.RQ};
    assert.throws(()=>issuePlan({
        ...inputs,reviewDecisionRaw:wrong,approvedDecisionSha256:{...approvedDecisionSha256,ARB:sha(wrong.ARB)}
    }).arb(),/ZTF_EMIT_DECISION_SCOPE/);
});
check("wrong ARB signer refused before RQ",()=>{
    assert.throws(()=>plan.rq(signer("rq",arbBody)),/ZTF_EMIT_RECEIPT_SIGNATURE/);
});
check("signed RQ bound to other ARB refused",()=>{
    const wrong=signer("rq",encode({...JSON.parse(rqBody),arbSha256:"0".repeat(64)}));
    assert.throws(()=>plan.enrollment(arbRaw,wrong,window,now),/ZTF_EMIT_RECEIPT_SCOPE/);
});
check("deployment signed by wrong role refused",()=>{
    assert.throws(()=>plan.operator(arbRaw,rqRaw,signer("rq",enrollmentBody),grant,now),
        /ZTF_EMIT_RECEIPT_SIGNATURE/);
});
check("grant cannot outlast deployment",()=>{
    assert.throws(()=>plan.operator(arbRaw,rqRaw,enrollmentRaw,{...grant,expiresAtMs:window.expiresAtMs+1},now),
        /ZTF_EMIT_GRANT_WINDOW/);
});
check("expired window refused",()=>{
    assert.throws(()=>plan.enrollment(arbRaw,rqRaw,window,window.expiresAtMs+1));
});
const {signBoundReceipt}=require("./firma-vincolata.cjs");
const policyFor=(role,override={})=>encode({
    schema:"ZTF_ORIENTATION_SIGNER_POLICY_V1",role,attestation,reviewPins:approvedDecisionSha256,
    enrollmentWindow:window,operatorWindow:grant,...override
});
const signingInputs=(role,policyRaw=policyFor(role))=>({
    role,policyRaw,installedPolicySha256:sha(policyRaw),trustRaw,subjectRaw,attestation,
    reviewDecisionRaw,arbRaw,rqRaw,enrollmentRaw,now,openRoleKey:()=>keys[role].privateKey
});

check("four bound signatures match the qualified byte chain",()=>{
    for (const [role,expected] of Object.entries({arb:arbRaw,rq:rqRaw,deployment:enrollmentRaw,operator:ownerRaw})){
        assert.deepEqual(signBoundReceipt(signingInputs(role)),expected);
    }
});
const noKey=()=>assert.fail("Role key opened before validating request");
check("changed policy rejected before opening key",()=>{
    const args=signingInputs("arb");
    assert.throws(()=>signBoundReceipt({
        ...args,policyRaw:policyFor("arb",{operatorWindow:{...grant,expiresAtMs:now+20000}}),openRoleKey:noKey
    }),/ZTF_SIGN_POLICY_PIN/);
});
check("other role policy rejected before opening key",()=>{
    assert.throws(()=>signBoundReceipt({
        ...signingInputs("arb",policyFor("rq")),openRoleKey:noKey
    }),/ZTF_SIGN_POLICY_ROLE/);
});
check("foreign deployment window rejected before opening key",()=>{
    const alteredWindow={...window,expiresAtMs:window.expiresAtMs-1};
    const altered=signer("deployment",plan.enrollment(arbRaw,rqRaw,alteredWindow,now));
    assert.throws(()=>signBoundReceipt({
        ...signingInputs("operator"),enrollmentRaw:altered,openRoleKey:noKey
    }),/ZTF_SIGN_ENROLLMENT_WINDOW/);
});
check("modified ARB signature rejected before RQ opens key",()=>{
    assert.throws(()=>signBoundReceipt({
        ...signingInputs("rq"),arbRaw:signer("rq",arbBody),openRoleKey:noKey
    }),/ZTF_EMIT_RECEIPT_SIGNATURE/);
});
check("other private role key cannot issue a signature",()=>{
    assert.throws(()=>signBoundReceipt({
        ...signingInputs("arb"),openRoleKey:()=>keys.rq.privateKey
    }),/ZTF_SIGN_KEY_MISMATCH/);
});

const {issueInstalledRole}=require("./adattatore-firma.cjs");
const outputRoot=fs.mkdtempSync(path.join(process.argv[6],"BKL046-R3-adapter-"));
try {
    for(const role of roles) fs.mkdirSync(path.join(outputRoot,role));
    const args=role=>({
        ...signingInputs(role),authenticatedComment:{...metadata,body:commentBody},
        commentId,protectedOutputRoot:outputRoot
    });
    check("RQ requires published ARB before opening the role key",()=>{
        assert.throws(()=>issueInstalledRole({...args("rq"),openRoleKey:noKey}),{code:"ENOENT"});
    });
    check("different authenticated comment refused before opening the role key",()=>{
        const candidate=args("arb");
        assert.throws(()=>issueInstalledRole({
            ...candidate,commentId:2,authenticatedComment:{...candidate.authenticatedComment,id:2},openRoleKey:noKey
        }),/ZTF_SCM_ATTESTATION_PIN/);
    });
    const receipts={};
    const expectedByRole={arb:arbRaw,rq:rqRaw,deployment:enrollmentRaw,operator:ownerRaw};
    let batch;
    check("installation adapter publishes all four roles into one exact batch",()=>{
        for(const role of roles){
            const result=issueInstalledRole(args(role));
            assert.equal(result.status,"PUBLISHED");
            batch??=result.batchSha256;
            assert.equal(result.batchSha256,batch);
            const leaf=path.join(outputRoot,role,batch+".json");
            receipts[role]=fs.readFileSync(leaf);
            assert.deepEqual(receipts[role],expectedByRole[role]);
        }
    });
    check("attested output reopens using the real probe authority without claiming",()=>{
        const untouched=()=>assert.fail("Unexpected state access");
        const installed=Object.fromEntries(Object.entries(subject).filter(([field])=>field.endsWith("Sha256")));
        assert.ok(openProbeAuthority({
            trustRaw,trustSha256,subjectRaw,subjectSha256,installed,arbRaw:receipts.arb,rqRaw:receipts.rq,
            enrollmentRaw:receipts.deployment,ownerRaw:receipts.operator,
            claimStore:{claim:untouched,bind:untouched,join:untouched},readLive:untouched,
            readPrepared:untouched,readCloseEvidence:untouched,readExitEvidence:untouched,signInsideVault:untouched
        }));
    });
    check("retry publishes no second receipt",()=>{
        const result=issueInstalledRole(args("operator"));
        assert.equal(result.status,"EXISTING");
        assert.deepEqual(fs.readdirSync(path.join(outputRoot,"operator")),[batch+".json"]);
    });
    check("existing receipts cannot supply a different authorized window",()=>{
        const policyRaw=policyFor("operator",{operatorWindow:{...grant,expiresAtMs:now+20000}});
        assert.throws(()=>issueInstalledRole({
            ...args("operator"),policyRaw,installedPolicySha256:sha(policyRaw),openRoleKey:noKey
        }),{code:"ENOENT"});
    });
    check("tampered predecessor refused before opening the role key",()=>{
        const leaf=path.join(outputRoot,"rq",batch+".json");
        fs.writeFileSync(leaf,signer("arb",rqBody));
        assert.throws(()=>issueInstalledRole({...args("deployment"),openRoleKey:noKey}),/ZTF_EMIT_RECEIPT_SIGNATURE/);
        assert.deepEqual(fs.readFileSync(path.join(outputRoot,"deployment",batch+".json")),receipts.deployment);
    });
} finally {
    for(const role of roles){
        const directory=path.join(outputRoot,role);
        for(const leaf of fs.readdirSync(directory)) fs.unlinkSync(path.join(directory,leaf));
        fs.rmdirSync(directory);
    }
    fs.rmdirSync(outputRoot);
}

console.log(JSON.stringify({cases, subjectSha256, publicTrustSha256:sha(publicTrust),
    productionSignatures:false,admissionRequested:false,pixInsightStarted:false},null,2));


