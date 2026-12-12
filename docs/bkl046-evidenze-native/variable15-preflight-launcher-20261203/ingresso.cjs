'use strict';
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {verifyDeployment}=require("./deployment.cjs");
const {verifyLaunch}=require("./startup-check.cjs");

const operation="BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001";
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function prepareLaunch({authorization,readReady,checkGuardian,binding,argv,runDir,rendered,clock=Date.now}) {
    const granted=verifyDeployment({...authorization,now:clock()});
    assert(binding.operation===operation&&binding.subjectSha256===granted.subjectSha256&&
        binding.inputManifestSha256===granted.inputManifestSha256&&
        binding.candidateManifestSha256===granted.candidateManifestSha256,
        "V15_LAUNCH_DEPLOYMENT_BINDING");

    function inspect() {
        const held=readReady();
        assert(held&&held.ack?.status==="LEASE_READY"&&held.ack.reservation===binding.reservation&&
            Number.isSafeInteger(held.guardianPid)&&held.guardianPid>0&&checkGuardian(held.guardianPid)===true,
            "V15_LAUNCH_GUARDIAN");
        assert(Buffer.isBuffer(held.active)&&held.active.length>0&&held.active.length<=4096&&
            Buffer.isBuffer(held.acquired)&&held.active.equals(held.acquired)&&
            held.original===null&&held.released===null,"V15_LAUNCH_HELD_RECORDS");
        const row=JSON.parse(held.active);
        assert(row.protocol==="DSG_PI_SERIAL_V1"&&row.milestone==="BKL-046"&&row.operation===operation&&
            row.reservation===binding.reservation&&row.coordinatorPid===held.guardianPid&&
            Number.isFinite(Date.parse(row.startedUTC)),"V15_LAUNCH_WRONG_LEASE");
        return {guardianPid:held.guardianPid,activeSha256:hash(held.active)};
    }

    const before=inspect();
    const admissionBinding={operation,requestId:binding.requestId,reservation:binding.reservation,
        subjectSha256:binding.subjectSha256,inputManifestSha256:binding.inputManifestSha256,
        candidateManifestSha256:binding.candidateManifestSha256,...before};
    assert(hash(Buffer.from(JSON.stringify(admissionBinding)))===binding.admissionBindingSha256,
        "V15_LAUNCH_ADMISSION_BINDING_PIN");
    const verified=verifyLaunch({argv,runDir,rendered,binding,supervisorPublic:granted.supervisorPublic,
        nodeSha256:authorization.actual.nodeSha256});
    assert.equal(verified.executableSha256,authorization.actual.pixInsightSha256,"V15_LAUNCH_EXECUTABLE_BINDING");
    const after=inspect();
    assert.deepEqual(after,before,"V15_LAUNCH_LEASE_CHANGED");
    assert(clock()<granted.expiresMs,"V15_LAUNCH_DEPLOYMENT_EXPIRED");
    return Object.freeze({...verified,argv:Object.freeze(verified.argv),...after,supervisorPublic:granted.supervisorPublic});
}

module.exports={prepareLaunch};
