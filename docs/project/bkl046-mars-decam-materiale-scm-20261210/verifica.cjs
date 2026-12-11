'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');

const raw=fs.readFileSync(process.argv[2]);
const binding=JSON.parse(fs.readFileSync(process.argv[3]));
const report=JSON.parse(raw);
assert.equal(report.schema,'BKL046_DECAM_SCM_LIVE_MATERIAL_SIGNED_V1');
assert.equal(report.verified,true);
assert.equal(report.temporaryServiceRemoved,true);
assert.equal(report.productionTouched,false);
assert.equal(report.pixInsightStarted,false);
assert.equal(report.evidence.session,0);
assert(report.evidence.observerSession>0);
for(const flag of ['restricted','serviceSidVerified','kernelPeerPidVerified','responseVerified']){
    assert.equal(report.evidence[flag],true);
}
const signing=report.evidence.signing;
for(const flag of ['actualDpapiCurrentUser','actualSignerV4','blobChangeRejected','ephemeralKey',
                   'foreignEnrollmentRejected','repeatRejected','preparedMaterialPinMismatchRejected','simulatedWindowReadback']){
    assert.equal(signing[flag],true);
}
assert.equal(signing.protectedKeyWritten,false);
const der=Buffer.from(signing.operatorPublic,'base64');
const key=crypto.createPublicKey({type:'spki',format:'der',key:der});
assert.equal(key.asymmetricKeyType,'ed25519');
assert.deepEqual(signing.output.map(row=>row.body.action),['START_NATIVE','CLOSE_NATURAL']);
const [start,close]=signing.output.map(item=>item.body);
assert(signing.actualReplicaReadbacks>=8);
assert.equal(signing.materialReadbacks,4);
assert.equal(start.reservation,binding.scope.reservation);
assert.equal(start.session,binding.scope.session);
assert.equal(report.evidence.staleParentRejected,true);
for(const field of ['operation','reservation','session','sessionNonce','slot','bindingSha256','operatorGrantSha256']){
    assert.equal(start[field],close[field]);
}
const signBytes=body=>Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(body).sort())));
for(const {body,signature} of signing.output){
    const bytes=Buffer.from(signature,'base64');
    assert(crypto.verify(null,signBytes(body),key,bytes));
    assert(!crypto.verify(null,signBytes({...body,slot:222}),key,bytes));
    assert.equal(body.expiresAtMs-body.notBeforeMs,body.action==='START_NATIVE'?20000:15000);
}
console.log(JSON.stringify({verifiedSignatures:signing.output.length,alteredScopeRefused:true,
    operatorPublicSha256:crypto.createHash('sha256').update(der).digest('hex'),
    receiptSha256:crypto.createHash('sha256').update(raw).digest('hex')},null,2));
