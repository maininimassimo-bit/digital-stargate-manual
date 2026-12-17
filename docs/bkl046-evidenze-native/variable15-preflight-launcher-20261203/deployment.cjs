
'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');

const operation='BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001';
const hex=/^[a-f0-9]{64}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const runtimePins=['subjectSha256','launcherSha256','pixInsightSha256','coordinatorSha256','nodeSha256','pythonSha256'];
const frozenSubject='6bf96a2697b49cf4dc31cd0cc37f88193c061a3a68dfd99d7928a9a674decdc7', frozenCandidate='f1bc461590fb82acb7412450d5e923e341dbd6a503d9810860fb82bc5f69badd', frozenFixture='1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec';
const reviewerRoles=['ARB','RQ'];

function record(raw) {
  assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=8192,'V15_DEPLOY_BYTES');
  const value=JSON.parse(raw);
  assert(value&&Object.getPrototypeOf(value)===Object.prototype&&Buffer.from(JSON.stringify(value)).equals(raw),
    'V15_DEPLOY_CANONICAL_JSON');
  return value;
}

function publicKey(value) {
  assert(typeof value==='string','V15_DEPLOY_KEY_ENCODING');
  const raw=Buffer.from(value,'base64');
  assert(raw.toString('base64')===value,'V15_DEPLOY_KEY_ENCODING');
  const key=crypto.createPublicKey({type:'spki',format:'der',key:raw});
  assert(key.asymmetricKeyType==='ed25519','V15_DEPLOY_KEY_TYPE');
  return key;
}

function verifyDeployment({descriptorBytes,anchor,trustBytes,arbBytes,rqBytes,actual,now=Date.now()}) {
  assert(typeof anchor==='string'&&hex.test(anchor)&&Buffer.isBuffer(descriptorBytes)&&sha(descriptorBytes)===anchor,
    'V15_DEPLOY_ANCHOR');
  const descriptor=record(descriptorBytes);
  assert(descriptor.schema==='BKL046_VARIABLE15_DEPLOYMENT_V1'&&descriptor.operation===operation&&
    descriptor.host==='DSG-SHARED'&&descriptor.host===actual.host&&
    Number.isSafeInteger(descriptor.session)&&descriptor.session>0&&descriptor.session===actual.session&&
    Number.isSafeInteger(descriptor.bootId)&&descriptor.bootId>0&&descriptor.bootId===actual.bootId&&
    runtimePins.every(k=>typeof descriptor[k]==='string'&&hex.test(descriptor[k])&&descriptor[k]===actual[k]),
    'V15_DEPLOY_RUNTIME');
  assert(descriptor.subjectSha256===frozenSubject&&descriptor.candidateManifestSha256===frozenCandidate&&
    descriptor.inputManifestSha256===frozenFixture&&actual.candidateManifestSha256===frozenCandidate&&
    actual.inputManifestSha256===frozenFixture,'V15_DEPLOY_EXACT_REVIEW_INPUTS');
  const {startsMs,expiresMs}=descriptor;
  assert([startsMs,expiresMs,now].every(Number.isSafeInteger)&&startsMs<=now&&now<expiresMs&&
    expiresMs-startsMs<=86400000,'V15_DEPLOY_TIME');
  const trust=record(trustBytes);
  assert(sha(trustBytes)===descriptor.trustSha256&&trust.schema==='BKL046_VARIABLE15_DEPLOYMENT_TRUST_V1'&&
    trust.operation===operation&&trust.subjectSha256===descriptor.subjectSha256,'V15_DEPLOY_TRUST');
  const keys=[trust.arbPublic,trust.rqPublic,trust.supervisorPublic];
  assert(new Set(keys).size===keys.length,'V15_DEPLOY_ROLE_SEPARATION');
  const parsedKeys=keys.map(publicKey);
  const receipts=[arbBytes,rqBytes];
  for(const [index,role] of reviewerRoles.entries()){
    const raw=receipts[index];
    const packet=record(raw);
    assert(sha(raw)===descriptor[role.toLowerCase()+'Sha256'],'V15_DEPLOY_REVIEW_PIN');
    const {body,signature}=packet;
    const signatureBytes=Buffer.from(signature,'base64');
    assert(signatureBytes.toString('base64')===signature&&signatureBytes.length===64&&
      crypto.verify(null,Buffer.from(JSON.stringify(body)),parsedKeys[index],signatureBytes),'V15_DEPLOY_REVIEW_SIGNATURE');
    assert(body.schema==='BKL046_VARIABLE15_REVIEW_V1'&&body.role===role&&body.decision==='APPROVED'&&
      body.operation===operation&&body.subjectSha256===descriptor.subjectSha256&&
      body.candidateManifestSha256===frozenCandidate&&body.inputManifestSha256===frozenFixture&&
      body.launcherSha256===descriptor.launcherSha256&&body.trustSha256===descriptor.trustSha256&&
      (index===0 ? body.arbSha256===null : body.arbSha256===descriptor.arbSha256),'V15_DEPLOY_REVIEW_SCOPE');
  }
  return Object.freeze({descriptorSha256:anchor,subjectSha256:descriptor.subjectSha256,
    launcherSha256:descriptor.launcherSha256,candidateManifestSha256:frozenCandidate,
    inputManifestSha256:frozenFixture,supervisorPublic:trust.supervisorPublic,expiresMs});
}

module.exports={verifyDeployment};

