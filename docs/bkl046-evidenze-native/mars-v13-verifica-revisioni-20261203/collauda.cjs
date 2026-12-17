'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {verifyReview,subjects,operation,bytes,hash}=require('./verifica-revisioni.cjs');
const [inputs,v12files]=process.argv.slice(2);
const keys={arb:crypto.generateKeyPairSync('ed25519'),rq:crypto.generateKeyPairSync('ed25519')};
const publicOf=k=>k.publicKey.export({format:'der',type:'spki'}).toString('base64');
const sign=(body,key)=>bytes({body,signature:crypto.sign(null,bytes(body),key.privateKey).toString('base64')});
const common=seq=>({schema:'MARS_FORMAT_REVIEW_V1',operation,decision:'APPROVED',subjectSha256:subjects[seq]});
function bundle(sequence){
  const arbRaw=sign({...common(sequence),role:'ARB'},keys.arb);
  return {sequence,subjectRaw:fs.readFileSync(path.join(inputs,'subject-'+sequence+'-canonico.json')),
    arbRaw,rqRaw:sign({...common(sequence),role:'RQ',arbSha256:hash(arbRaw)},keys.rq),
    arbPublic:publicOf(keys.arb),rqPublic:publicOf(keys.rq)};
}
const good=bundle(1), other=bundle(2);
assert.equal(verifyReview(good).sequence,1);
assert.equal(verifyReview(other).sequence,2);
assert.throws(()=>verifyReview({...good,rqRaw:other.rqRaw}),/REVIEW_SCOPE/);
assert.throws(()=>verifyReview({...good,rqPublic:good.arbPublic}),/ROLE_KEYS/);
assert.throws(()=>verifyReview({...good,rqRaw:sign({...common(1),role:'RQ',arbSha256:'0'.repeat(64)},keys.rq)}),/REVIEW_SCOPE/);
assert.throws(()=>verifyReview({...good,arbRaw:sign({...common(1),role:'ARB'},keys.rq)}),/REVIEW_SIGNATURE/);
const oldArb=fs.readFileSync(path.join(v12files,'ARB-1.json'));
const oldRq=fs.readFileSync(path.join(v12files,'RQ-1.json'));
const oldPub=fs.readFileSync(path.join(v12files,'ARB.pub'),'utf8').trim();
const oldRqPub=fs.readFileSync(path.join(v12files,'RQ.pub'),'utf8').trim();
assert.equal(hash(oldArb),'843a961a67ac3bb3d47c21f79e30332b33338456b16e71e6bbe72bda6de5c49b');
assert.equal(hash(oldRq),'fdda89bb2cb6aaab58776136b968d86176c886bd3d796fc9e6095576b3ef2cc8');
for(const [raw,key] of [[oldArb,oldPub],[oldRq,oldRqPub]]){
  const item=JSON.parse(raw);
  assert(crypto.verify(null,bytes(item.body),crypto.createPublicKey({key:Buffer.from(key,'base64'),format:'der',type:'spki'}),Buffer.from(item.signature,'base64')));
}
assert.throws(()=>verifyReview({...good,arbRaw:oldArb,rqRaw:oldRq,arbPublic:oldPub,rqPublic:oldRqPub}),/REVIEW_SCOPE/);
console.log(JSON.stringify({fixtureApprovalsAccepted:2,negativeControls:5,authenticV12ReviewsRejectedForV13:true,productionReviewsIssued:false}));
