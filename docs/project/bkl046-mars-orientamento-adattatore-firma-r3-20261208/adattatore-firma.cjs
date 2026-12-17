"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const path=require("node:path");
const {canonical,verifyAttestation}=require("./prepara-ricevute.cjs");
const {signBoundReceipt}=require("./firma-vincolata.cjs");
const {ordinary,publishReceipt,readReceipt}=require("./pubblica-ricevuta.cjs");

const STEPS=["arb","rq","deployment","operator"];
const PIN=/^[a-f0-9]{64}$/;
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function issueInstalledRole({role,policyRaw,installedPolicySha256,reviewDecisionRaw,
    trustRaw,subjectRaw,authenticatedComment,commentId,protectedOutputRoot,openRoleKey,now=Date.now()}){
    const index=STEPS.indexOf(role);
    assert(index>=0&&typeof installedPolicySha256==="string"&&PIN.test(installedPolicySha256)&&
        Buffer.isBuffer(policyRaw)&&sha(policyRaw)===installedPolicySha256,"ZTF_SCM_POLICY_PIN");
    const policy=JSON.parse(policyRaw.toString("utf8"));
    assert.equal(policy.role,role,"ZTF_SCM_POLICY_ROLE");
    assert.equal(canonical(policy),policyRaw.toString("utf8"),"ZTF_SCM_POLICY_CANONICAL");

    const attestation=verifyAttestation({comment:authenticatedComment,commentId,trustRaw,subjectRaw});
    assert.equal(canonical(attestation),canonical(policy.attestation),"ZTF_SCM_ATTESTATION_PIN");

    const batchSha256=sha(Buffer.from(canonical({
        schema:"ZTF_ORIENTATION_RECEIPT_BATCH_V1",attestation,
        trustSha256:sha(trustRaw),subjectSha256:sha(subjectRaw),reviewPins:policy.reviewPins,
        enrollmentWindow:policy.enrollmentWindow,operatorWindow:policy.operatorWindow
    })));
    const root=path.resolve(protectedOutputRoot);
    ordinary(root,"directory");
    const folders=Object.fromEntries(STEPS.slice(0,index+1).map(step=>[step,path.join(root,step)]));
    for (const directory of Object.values(folders)) ordinary(directory,"directory");
    const previous=STEPS.slice(0,index).map(step=>readReceipt(path.join(folders[step],batchSha256+".json")));
    const [arbRaw,rqRaw,enrollmentRaw]=previous;

    const receipt=signBoundReceipt({role,policyRaw,installedPolicySha256,trustRaw,subjectRaw,attestation,
        reviewDecisionRaw,arbRaw,rqRaw,enrollmentRaw,now,openRoleKey});
    const result=publishReceipt({protectedDirectory:folders[role],role,batchSha256,receipt});
    return {...result,role,batchSha256};
}

module.exports={issueInstalledRole};
