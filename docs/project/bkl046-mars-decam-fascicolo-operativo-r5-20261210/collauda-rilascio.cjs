'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {createHash,generateKeyPairSync,sign}=require('node:crypto');
const {encode,measurement,scopeSubject,verify,REQUIRED}=require('../BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/verifica.cjs');
const {COMPONENTS,verifyPair,verifyRelease}=require('./verifica-rilascio.cjs');
const ROOT=path.dirname(__dirname);
const sha=raw=>createHash('sha256').update(raw).digest('hex');
const innerRaw=fs.readFileSync(path.join(ROOT,COMPONENTS.innerComposition));
const releaseRaw=fs.readFileSync(path.join(__dirname,'manifest-rilascio.json'));
const innerMeasured=measurement({root:ROOT,manifestRaw:innerRaw,requiredIds:REQUIRED});
const measured=measurement({root:ROOT,manifestRaw:releaseRaw,requiredIds:Object.keys(COMPONENTS)});
const roles=Object.fromEntries(['arb','rq','deployment'].map(role=>[role,generateKeyPairSync('ed25519')]));
const keys=Object.fromEntries(Object.entries(roles).map(([role,material])=>[role,material.publicKey]));
const trustPin='c'.repeat(64),now=1796880000000;
const reviewed={keys,program:{launcherSha256:innerMeasured.files.nativeParentManifest.sha256},subjectSha256:'d'.repeat(64),
    enrollment:{sessionNonce:'e'.repeat(32),notBeforeMs:now-6000,expiresAtMs:now+120000},
    owner:{notBeforeMs:now-4000,expiresAtMs:now+100000},enrollmentSha256:'1'.repeat(64),
    operatorGrantSha256:'2'.repeat(64)};
const clock=()=>now;
const signed=(body,role)=>encode({body,signature:sign(null,encode(body),roles[role].privateKey).toString('base64')});
function authorize(candidate,expiresAtMs=now+80000){
    const subjectRaw=scopeSubject(reviewed,candidate,trustPin);
    const common={schema:'BKL046_DECAM_SCM_COMPLETE_REVIEW_V1',operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',
        host:'DSG-SHARED',decision:'APPROVED',subjectSha256:sha(subjectRaw)};
    const arbRaw=signed({...common,role:'ARB'},'arb');
    const rqRaw=signed({...common,role:'RQ',arbSha256:sha(arbRaw)},'rq');
    const binding={schema:'BKL046_DECAM_SCM_COMPLETE_ENROLLMENT_V1',operation:common.operation,host:common.host,
        subjectSha256:common.subjectSha256,arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),
        enrollmentSha256:reviewed.enrollmentSha256,operatorGrantSha256:reviewed.operatorGrantSha256,
        sessionNonce:reviewed.enrollment.sessionNonce,notBeforeMs:now-2000,expiresAtMs};
    return {subjectRaw,arbRaw,rqRaw,enrollmentBindingRaw:signed(binding,'deployment')};
}
const innerProof=authorize(innerMeasured);
const inner=verify({reviewed,measured:innerMeasured,trustPin,...innerProof,clock});
const release=authorize(measured);
const options={reviewed,inner,measured,trustPin,release,clock};
const result=verifyPair(options);
assert.equal(result.manifestSha256,sha(releaseRaw));
assert.notEqual(result.compositionSubjectSha256,inner.compositionSubjectSha256);
assert.throws(()=>verifyPair({...options,release:innerProof}),/DECAM_COMPOSITION_SUBJECT/);
assert.throws(()=>verifyPair({...options,release:{...release,arbRaw:innerProof.arbRaw}}),/DECAM_COMPOSITION_ARB/);
assert.throws(()=>verifyPair({...options,release:authorize(measured,now+90000)}),/DECAM_RELEASE_ENROLLMENT_LINK/);
assert.throws(()=>verifyPair({...options,inner:{...inner,manifestSha256:'9'.repeat(64)}}),/DECAM_RELEASE_SCOPE/);
let manifest=JSON.parse(releaseRaw);
manifest.files.find(row=>row.id==='launchEntry').sha256='9'.repeat(64);
assert.throws(()=>measurement({root:ROOT,manifestRaw:encode(manifest),requiredIds:Object.keys(COMPONENTS)}),
    /DECAM_COMPOSITION_MEMBER_PIN/);
assert.throws(()=>verifyRelease({chain:{trustSha256:trustPin}}),/DECAM_RELEASE_TRUST/);
console.log(JSON.stringify({outerManifestSha256:result.manifestSha256,innerFiles:REQUIRED.length,
    outerFiles:Object.keys(COMPONENTS).length,independentReviewReceiptsBoundToExactEntries:true,
    innerReviewRejectedForOuterSubject:true,expiryMustMatch:true,launcherTamperRefused:true,
    actualSignaturesFromEphemeralKeys:true,productionApprovalsIssued:false,admissionRequested:false,
    pixInsightStarted:false},null,2));
