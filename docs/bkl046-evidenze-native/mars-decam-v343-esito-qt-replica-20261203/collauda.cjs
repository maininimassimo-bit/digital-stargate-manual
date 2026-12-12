'use strict';
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const [candidate,work]=process.argv.slice(2);
const digest=value=>crypto.createHash("sha256").update(value).digest("hex");
const session=path.join(candidate,"launcher","sessione.cjs");
assert.equal(digest(fs.readFileSync(session)),"d1214446d70a7eee5f803a6a5f7ce8b96a992ac8a55a18bcfc2135f009a73f88");
const {proveOutcome}=require(session);
const get=name=>fs.readFileSync(path.join(work,name));
const expectedDescriptor="87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32";
const result=JSON.parse(get("gaia-result.json"));
const permit=JSON.parse(get("test-permit.json"));
const closeOutcome=JSON.parse(get("close-observed.json"));
const release=JSON.parse(get("r4-released.json"));
assert.equal(result.descriptorSha256,expectedDescriptor);
assert.equal(release.reservation,result.reservation);
assert.equal(release.parentExitCode,0);
const proof=JSON.parse(get("witness-summary.json"));
assert.equal(proof.isolatedReleaseSha256,digest(get("r4-released.json")));
const body={profileReceipt:{observed:result,receiptSha256:digest(get("gaia-result.json"))},
    closeOutcome,readyForCoordinatorExitCheck:true,scientificClosures:0};
const input={body,permit,scope:{operation:release.operation,reservation:release.reservation},
    directory:work,imageSha256:closeOutcome.originalExit.imageSha256};
// The session verifier requires the directory basename to equal the reservation.
const target=path.join(work,release.reservation);
fs.mkdirSync(target);
for(const name of ["gaia-result.json","gaia-frame.png"])
    fs.copyFileSync(path.join(work,name),path.join(target,name),fs.constants.COPYFILE_EXCL);
input.directory=target;
const accepted=proveOutcome(input);
assert.equal(accepted.originalHandleVerified,true);
for(const [field,value] of [
    ["pid",1],["creationFiletime","1"],["originalHandleExitCode",37],
    ["sameOriginalPopenAndHandle",false],["originalHandleExitFiletime",accepted.creationFiletime]
]){
    const altered=structuredClone(body);
    altered.closeOutcome.originalExit[field]=value;
    assert.throws(()=>proveOutcome({...input,body:altered}),/GAIA_SESSION_OUTCOME_SCOPE/);
}
const wrong=structuredClone(body);
wrong.profileReceipt.observed.descriptorSha256="0".repeat(64);
assert.throws(()=>proveOutcome({...input,body:wrong}),/GAIA_SESSION_OUTCOME_SCOPE/);
const frame=path.join(target,"gaia-frame.png");
fs.appendFileSync(frame,"\0");
assert.throws(()=>proveOutcome(input),/GAIA_SESSION_OUTCOME_ARTIFACT/);
fs.writeFileSync(frame,get("gaia-frame.png"));
assert.equal(proveOutcome(input).frameSha256,accepted.frameSha256);
console.log(JSON.stringify({schema:"BKL046_MARS_DECAM_V343_WITNESS_OUTCOME_V1",accepted,
    realQtWindowAndOriginalExit:true,replicaReleaseSha256:proof.isolatedReleaseSha256,refusals:7,
    gaiaReceiptAndPermitSimulated:true,nativeStarted:false,canonicalAdmission:false},null,2));
