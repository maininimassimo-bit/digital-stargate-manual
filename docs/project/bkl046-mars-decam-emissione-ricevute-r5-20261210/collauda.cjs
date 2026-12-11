'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {
    prepareCandidate,prepareReplica,issueReviews,issueEnrollment,issueOperatorGrant,issueBindings,
}=require('./ricevute.cjs');
const {encode,verify}=require('../BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/verifica.cjs');
const {verifyPair}=require('../BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/verifica-rilascio.cjs');
const {verifyChain}=require('../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs');
const {installedPins}=require('../BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/avvia.cjs');
const root=path.dirname(__dirname);
const read=name=>fs.readFileSync(path.join(root,name));
const roles=Object.fromEntries(['arb','rq','deployment','operator','observer'].map(role=>[
    role,crypto.generateKeyPairSync('ed25519'),
]));
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const trustRaw=encode({schema:'DECAM_ORION_ROLE_TRUST_V2',...Object.fromEntries(Object.entries(roles)
    .map(([role,pair])=>[role,pair.publicKey.export({format:'der',type:'spki'}).toString('base64')]))});
const data={trustRaw,pins:installedPins(),
    compositionRaw:read('BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/manifest-candidato.json'),
    releaseRaw:read('BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/manifest-rilascio.json')};
assert.throws(()=>prepareCandidate(data),/DECAM_ISSUANCE_TRUST/);
assert.throws(()=>prepareCandidate({...data,trustedPin:hash(trustRaw)}),/DECAM_ISSUANCE_TRUST/);
const prepared=prepareReplica({...data,trustedPin:hash(trustRaw)});
const seen=new Set(), calls={arb:0,rq:0,deployment:0,operator:0};
const signer=(role,approve=true)=>({
    guard(review){return approve&&review.role===role&&
        Object.entries(review.subjects).every(([kind,pin])=>pin===hash(prepared.subjects[kind]));},
    consume(review){
        const key=role+':'+review.identifier+':'+review.bodySha256;
        if(seen.has(key))return false;
        seen.add(key);
        return true;
    },
    sign(raw){
        calls[role]++;
        return crypto.sign(null,raw,roles[role].privateKey);
    },
});
assert.throws(()=>issueReviews(prepared,{role:'arb',authority:signer('arb',false)}),/DECAM_ISSUANCE_NOT_AUTHORIZED/);
assert.throws(()=>issueReviews(prepared,{role:'rq',authority:signer('rq')}),/DECAM_ISSUANCE_ARB_REQUIRED/);
assert.deepEqual(calls,{arb:0,rq:0,deployment:0,operator:0});
const arb=issueReviews(prepared,{role:'arb',authority:signer('arb')});
assert.throws(()=>issueReviews(prepared,{role:'arb',authority:signer('arb')}),/DECAM_ISSUANCE_REPLAY/);
assert.throws(()=>issueReviews(prepared,{role:'rq',arb:{...arb,release:arb.composition},authority:signer('rq')}),
    /DECAM_ISSUANCE_RECEIPT/);
assert.equal(calls.rq,0);
const rq=issueReviews(prepared,{role:'rq',arb,authority:signer('rq')});
const now=Date.now(),clock=()=>now;
const window={sessionNonce:'3'.repeat(32),notBeforeMs:now-5000,expiresAtMs:now+120000};
const enrollmentRaw=issueEnrollment(prepared,{arb,rq,window,authority:signer('deployment'),clock});
const ownerRaw=issueOperatorGrant(prepared,{arb,rq,enrollmentRaw,window,authority:signer('operator'),clock});
assert.throws(()=>issueBindings(prepared,{arb,rq,enrollmentRaw,ownerRaw,authority:signer('deployment'),
    clock:()=>now+130000}),/DECAM_ISSUANCE_WINDOW/);
const pair=issueBindings(prepared,{arb,rq,enrollmentRaw,ownerRaw,authority:signer('deployment'),clock});
const reviewed=verifyChain(pair.chain);
const inner=verify({reviewed,measured:prepared.composition,trustPin:prepared.trustedPin,...pair.composition,clock});
const outer=verifyPair({reviewed,inner,measured:prepared.release,trustPin:prepared.trustedPin,
    release:pair.release,clock});
assert.equal(inner.sessionNonce,window.sessionNonce);
assert.equal(outer.expiresAtMs,inner.expiresAtMs);
assert.equal(outer.enrollmentSha256,reviewed.enrollmentSha256);
assert.deepEqual(calls,{arb:3,rq:3,deployment:3,operator:1});
console.log(JSON.stringify({ephemeralEd25519Keys:true,actualReceiptVerifiersAcceptedBothManifests:true,
    allReceiptsShareOneEnrollment:true,reviewApprovalRequiredBeforeSigning:true,
    rqRefusedWithoutExactArb:true,expiredWindowAndReplayRefused:true,signingCalls:calls,
    commissionedKeysAccessed:false,scmServicesStarted:false,pixInsightStarted:false,admissionRequested:false},null,2));
