'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {createCommonReviewAssembler}=require('./common_review_r18_r2.cjs');
const file=leaf=>fs.readFileSync(path.join(__dirname,leaf));
const pin=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const subjectRaw=file('soggetto.json');
const subject=JSON.parse(subjectRaw);
const draft=JSON.parse(file('CURRENT.proposto.json'));
const manifest=file('MANIFEST-R4.proposto.json');
assert.equal(draft.state,'DRAFT_REQUIRES_COMMON_ARB_RQ');
assert.deepEqual(draft.reviews,{});
assert.equal(draft.reviewedGuardianSha256,null);
assert.equal(draft.manifestSha256,pin(manifest));
assert.equal(subject.proposedManifestSha256,pin(manifest));
assert.equal(subject.proposedCurrentSha256,pin(file('CURRENT.proposto.json')));
for(const [leaf,want] of Object.entries(subject.candidateSha256)){
    assert.equal(pin(file('comune/'+leaf)),want);
}
for(const [leaf,want] of Object.entries(subject.launcherSourceSha256)){
    assert.equal(pin(file(leaf)),want);
}
assert.equal(subject.deploymentAuthorized,false);
assert.equal(subject.signedReviewsProduced,false);
const publicKey=()=>crypto.generateKeyPairSync('ed25519').publicKey.export({type:'spki',format:'der'}).toString('base64');
const policy={arbPublic:publicKey(),protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',rqPublic:publicKey(),
              scope:'DSG_PI_COMMON_COORDINATOR_R18_R2'};
const raw=Buffer.from(JSON.stringify(policy));
const assemble=createCommonReviewAssembler(raw,pin(raw));
assert.throws(()=>assemble({subjectRaw,manifestRaw:manifest,currentDraftRaw:file('CURRENT.proposto.json'),
    binaries:{},technicalArbRaw:null,technicalRqRaw:null,signedArbRaw:null,signedRqRaw:null}),/SUBJECT_PIN/);
console.log(JSON.stringify({schema:'BKL046_R17_COMMON_ARCHIVE_SUBJECT_PIN_CHECK_V1',
    subjectSha256:pin(subjectRaw),commonFiles:Object.keys(subject.candidateSha256).length,
    launcherFiles:Object.keys(subject.launcherSourceSha256).length,legacyReviewAssemblerRefused:true,
    pendingReview:true,deploymentAuthorized:false}));
