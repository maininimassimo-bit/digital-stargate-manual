'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');

const operation='BKL046_MARS_UI_QUALIFICATION_DSG_SHARED_1719_001';
const subjects=Object.freeze({
  1:'fdc51777afe07ae9827acdd8e09d79b396b6779b6f22772460ac5ed375b0e281',
  2:'8b57fe4e837fee4705fc2e97abb63d07521fd52aa5746466ccc07ebe47c2325f',
});
const manifests=Object.freeze({
  1:'e15a3f1887ab182d95ef48d9f373afe162d92846a9414b02c28dfdda091ac29b',
  2:'5bda1373a1e7563267fb9577d14241e8e6d34a87724b5a8a63c909ad2bd62416',
});
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function canonical(x){
  if(Array.isArray(x))return '['+x.map(canonical).join(',')+']';
  if(x!==null && typeof x==='object'){
    return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}';
  }
  return JSON.stringify(x);
}
const bytes=x=>Buffer.from(canonical(x));
function packet(raw,max){
  assert(Buffer.isBuffer(raw) && raw.length>0 && raw.length<=max,'MARS_V13_PACKET_SIZE');
  const obj=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
  assert(bytes(obj).equals(raw),'MARS_V13_PACKET_BYTES');
  return obj;
}
function publicKey(encoded){
  assert(typeof encoded==='string' && encoded.length<200,'MARS_V13_KEY');
  const key=crypto.createPublicKey({key:Buffer.from(encoded,'base64'),format:'der',type:'spki'});
  assert(key.asymmetricKeyType==='ed25519' && key.export({format:'der',type:'spki'}).toString('base64')===encoded,'MARS_V13_KEY');
  return key;
}
function review(raw,key,expected){
  const value=packet(raw,4096);
  assert.deepEqual(Object.keys(value).sort(),['body','signature'],'MARS_V13_REVIEW_SHAPE');
  assert(bytes(value.body).equals(bytes(expected)),'MARS_V13_REVIEW_SCOPE');
  assert(typeof value.signature==='string','MARS_V13_REVIEW_SIGNATURE');
  const sig=Buffer.from(value.signature,'base64');
  assert(sig.length===64 && sig.toString('base64')===value.signature &&
    crypto.verify(null,bytes(expected),key,sig),'MARS_V13_REVIEW_SIGNATURE');
}
function verifyReview({sequence,subjectRaw,arbRaw,rqRaw,arbPublic,rqPublic}){
  assert(Number.isInteger(sequence)&&[1,2].includes(sequence),'MARS_V13_REVIEW_SEQUENCE');
  const subject=packet(subjectRaw,8192);
  assert.equal(hash(subjectRaw),subjects[sequence],'MARS_V13_SUBJECT_PIN');
  assert(subject.operation===operation && subject.host==='DSG-SHARED' &&
    subject.launcherComplete===true && subject.launcherSha256===manifests[sequence],'MARS_V13_SUBJECT_SCOPE');
  assert.notEqual(arbPublic,rqPublic,'MARS_V13_REVIEW_ROLE_KEYS');
  const common={schema:'MARS_FORMAT_REVIEW_V1',operation,decision:'APPROVED',subjectSha256:subjects[sequence]};
  review(arbRaw,publicKey(arbPublic),{...common,role:'ARB'});
  review(rqRaw,publicKey(rqPublic),{...common,role:'RQ',arbSha256:hash(arbRaw)});
  return {sequence,subjectSha256:subjects[sequence],arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),issued:false};
}
module.exports={verifyReview,subjects,operation,bytes,hash};
