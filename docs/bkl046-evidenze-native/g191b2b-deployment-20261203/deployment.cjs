
'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');

const operation='BKL046_G191B2B_9661_DSG_SHARED_001';
const hex=/^[a-f0-9]{64}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const runtimePins=['subjectSha256','launcherSha256','pixInsightSha256','coordinatorSha256','nodeSha256','pythonSha256'];
const frozenSubject='deac26f8f2921b62504630b7f3a3a76e5b0ab2b8fa8c50d5b0667ba35a3c219e', frozenBundle='b13b327929d0800384c7dd6269368ad107840c032c865befe96b0e7042f12104', frozenFixture='5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19';
const reviewerRoles=['ARB','RQ'];

function record(raw) {
  assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=8192,'CAL9560_DEPLOY_BYTES');
  const value=JSON.parse(raw);
  assert(value&&Object.getPrototypeOf(value)===Object.prototype&&Buffer.from(JSON.stringify(value)).equals(raw),
    'CAL9560_DEPLOY_CANONICAL_JSON');
  return value;
}

function publicKey(value) {
  assert(typeof value==='string','CAL9560_DEPLOY_KEY_ENCODING');
  const raw=Buffer.from(value,'base64');
  assert(raw.toString('base64')===value,'CAL9560_DEPLOY_KEY_ENCODING');
  const key=crypto.createPublicKey({type:'spki',format:'der',key:raw});
  assert(key.asymmetricKeyType==='ed25519','CAL9560_DEPLOY_KEY_TYPE');
  return key;
}

function verifyDeployment({descriptorBytes,anchor,trustBytes,arbBytes,rqBytes,actual,now=Date.now()}) {
  assert(typeof anchor==='string'&&hex.test(anchor)&&Buffer.isBuffer(descriptorBytes)&&sha(descriptorBytes)===anchor,
    'CAL9560_DEPLOY_ANCHOR');
  const descriptor=record(descriptorBytes);
  assert(descriptor.schema==='BKL046_G191B2B_DEPLOYMENT_V1'&&descriptor.operation===operation&&
    descriptor.host==='DSG-SHARED'&&descriptor.host===actual.host&&
    Number.isSafeInteger(descriptor.session)&&descriptor.session>0&&descriptor.session===actual.session&&
    Number.isSafeInteger(descriptor.bootId)&&descriptor.bootId>0&&descriptor.bootId===actual.bootId&&
    runtimePins.every(k=>typeof descriptor[k]==='string'&&hex.test(descriptor[k])&&descriptor[k]===actual[k]),
    'CAL9560_DEPLOY_RUNTIME');
  assert(descriptor.subjectSha256===frozenSubject&&descriptor.reviewArchiveSha256===frozenBundle&&
    descriptor.inputManifestSha256===frozenFixture&&actual.reviewArchiveSha256===frozenBundle&&
    actual.inputManifestSha256===frozenFixture,'G191_DEPLOY_EXACT_REVIEW_INPUTS');
  const {startsMs,expiresMs}=descriptor;
  assert([startsMs,expiresMs,now].every(Number.isSafeInteger)&&startsMs<=now&&now<expiresMs&&
    expiresMs-startsMs<=86400000,'CAL9560_DEPLOY_TIME');
  const trust=record(trustBytes);
  assert(sha(trustBytes)===descriptor.trustSha256&&trust.schema==='BKL046_G191B2B_DEPLOYMENT_TRUST_V1'&&
    trust.operation===operation&&trust.subjectSha256===descriptor.subjectSha256,'CAL9560_DEPLOY_TRUST');
  const keys=[trust.arbPublic,trust.rqPublic,trust.supervisorPublic];
  assert(new Set(keys).size===keys.length,'CAL9560_DEPLOY_ROLE_SEPARATION');
  const parsedKeys=keys.map(publicKey);
  const receipts=[arbBytes,rqBytes];
  for(const [index,role] of reviewerRoles.entries()){
    const raw=receipts[index];
    const packet=record(raw);
    assert(sha(raw)===descriptor[role.toLowerCase()+'Sha256'],'CAL9560_DEPLOY_REVIEW_PIN');
    const {body,signature}=packet;
    const signatureBytes=Buffer.from(signature,'base64');
    assert(signatureBytes.toString('base64')===signature&&signatureBytes.length===64&&
      crypto.verify(null,Buffer.from(JSON.stringify(body)),parsedKeys[index],signatureBytes),'CAL9560_DEPLOY_REVIEW_SIGNATURE');
    assert(body.schema==='BKL046_G191B2B_REVIEW_V1'&&body.role===role&&body.decision==='APPROVED'&&
      body.operation===operation&&body.subjectSha256===descriptor.subjectSha256&&
      body.reviewArchiveSha256===frozenBundle&&body.inputManifestSha256===frozenFixture&&
      body.launcherSha256===descriptor.launcherSha256&&body.trustSha256===descriptor.trustSha256&&
      (index===0 ? body.arbSha256===null : body.arbSha256===descriptor.arbSha256),'CAL9560_DEPLOY_REVIEW_SCOPE');
  }
  return Object.freeze({descriptorSha256:anchor,subjectSha256:descriptor.subjectSha256,
    launcherSha256:descriptor.launcherSha256,reviewArchiveSha256:frozenBundle,
    inputManifestSha256:frozenFixture,supervisorPublic:trust.supervisorPublic,expiresMs});
}

module.exports={verifyDeployment};

