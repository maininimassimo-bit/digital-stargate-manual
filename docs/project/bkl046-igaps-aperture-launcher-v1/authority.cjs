'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const path=require('node:path');

const operation='BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001';
const scope='BKL046_IGAPS_APERTURE_VM_LAUNCHER';
const manifest='61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150';
const kit='d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f';
const hex=/^[a-f0-9]{64}$/;
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const roles=['arb','rq','deployment','enrollment','supervisor'];
const prefixes={
  arb:'BKL046_IGAPS_ARB_APPROVAL_V1',
  rq:'BKL046_IGAPS_RQ_APPROVAL_V1',
  deployment:'BKL046_IGAPS_DEPLOYMENT_APPROVAL_V1',
  enrollment:'BKL046_IGAPS_ENROLLMENT_V1',
};
const hash=value=>crypto.createHash('sha256').update(value).digest('hex');

function decode(text) {
  assert.equal(typeof text,'string','IGAPS_AUTHORITY_BASE64');
  const raw=Buffer.from(text,'base64');
  assert.equal(raw.toString('base64'),text,'IGAPS_AUTHORITY_BASE64');
  return raw;
}

function exact(name,bytes,pin) {
  assert(Buffer.isBuffer(bytes)&&bytes.length>0&&bytes.length<=65536&&
    typeof pin==='string'&&hex.test(pin)&&hash(bytes)===pin,'IGAPS_AUTHORITY_PIN:'+name);
  return JSON.parse(bytes);
}

function readAuthority({pins,records,expected,signer,now=Date.now()}) {
  assert(expected?.host==='DSG-SHARED'&&hex.test(expected.subjectSha256)&&
    path.isAbsolute(expected.root)&&path.isAbsolute(expected.kit)&&Number.isSafeInteger(now),
    'IGAPS_AUTHORITY_EXPECTED_SCOPE');
  const trust=exact('trust',records.trust,pins.trust);
  assert(trust.schema==='BKL046_IGAPS_COMPLETE_ROLE_TRUST_V1'&&trust.scope===scope&&
    trust.subjectSha256===expected.subjectSha256,'IGAPS_AUTHORITY_TRUST_SCOPE');
  const keys={};
  for (const role of roles) {
    const raw=decode(trust.keys[role]);
    const key=crypto.createPublicKey({key:raw,format:'der',type:'spki'});
    assert(key.asymmetricKeyType==='ed25519'&&key.export({format:'der',type:'spki'}).equals(raw),
      'IGAPS_AUTHORITY_KEY_TYPE');
    keys[role]=key;
  }
  assert.equal(new Set(roles.map(role=>trust.keys[role])).size,roles.length,'IGAPS_AUTHORITY_ROLE_REUSE');
  function signed(role) {
    const packet=exact(role,records[role],pins[role]);
    const bytes=decode(packet.bodyBase64);
    assert(bytes.length<=8192&&crypto.verify(null,bytes,keys[role],decode(packet.signature)),
      'IGAPS_AUTHORITY_SIGNATURE:'+role);
    const body=JSON.parse(bytes);
    assert(body.schema===prefixes[role]&&body.scope===scope&&body.operation===operation&&
      body.subjectSha256===expected.subjectSha256&&body.decision==='APPROVED',
      'IGAPS_AUTHORITY_REVIEW_SCOPE:'+role);
    return body;
  }
  signed('arb');
  const rq=signed('rq');
  assert.equal(rq.arbSha256,pins.arb,'IGAPS_AUTHORITY_RQ_ARB_PIN');
  const deploy=signed('deployment');
  assert(deploy.arbSha256===pins.arb&&deploy.rqSha256===pins.rq&&deploy.host===expected.host&&
    deploy.r4ManifestSha256===manifest&&deploy.inputManifestSha256===kit&&
    deploy.root===expected.root&&deploy.kit===expected.kit,'IGAPS_AUTHORITY_DEPLOYMENT_BINDING');
  const enrollment=signed('enrollment');
  assert(enrollment.deploymentSha256===pins.deployment&&enrollment.host===expected.host&&
    enrollment.supervisorPublic===trust.keys.supervisor&&uuid.test(enrollment.requestId)&&
    Number.isSafeInteger(enrollment.issuedMs)&&Number.isSafeInteger(enrollment.expiresMs)&&
    enrollment.issuedMs<=now&&now<enrollment.expiresMs&&enrollment.expiresMs-enrollment.issuedMs<=3600000,
    'IGAPS_AUTHORITY_ENROLLMENT_BINDING');
  assert.equal(crypto.createPublicKey(signer).export({format:'der',type:'spki'}).toString('base64'),
    trust.keys.supervisor,'IGAPS_AUTHORITY_SUPERVISOR_KEY');
  return {requestId:enrollment.requestId, expiresMs:enrollment.expiresMs,
    subjectSha256:expected.subjectSha256,root:expected.root,kit:expected.kit,
    trustSha256:pins.trust,deploymentSha256:pins.deployment,enrollmentSha256:pins.enrollment};
}

async function prepare({authorization,consumeEnrollment,requestAdmission,observeOriginal,storeTicket,clock=Date.now}) {
  const authorized=readAuthority({...authorization,now:clock()});
  assert(await consumeEnrollment(Object.freeze({requestId:authorized.requestId,
    subjectSha256:authorized.subjectSha256,enrollmentSha256:authorized.enrollmentSha256}))===true,
    'IGAPS_AUTHORITY_ENROLLMENT_ALREADY_USED');
  const grant=await requestAdmission(Object.freeze({operation,requestId:authorized.requestId,
    subjectSha256:authorized.subjectSha256,deploymentSha256:authorized.deploymentSha256,
    enrollmentSha256:authorized.enrollmentSha256,r4ManifestSha256:manifest,inputManifestSha256:kit}));
  assert(grant?.status==='ADMITTED'&&grant.operation===operation&&
    grant.requestId===authorized.requestId&&grant.subjectSha256===authorized.subjectSha256&&
    grant.r4ManifestSha256===manifest&&uuid.test(grant.reservation)&&hex.test(grant.bindingSha256),
    'IGAPS_AUTHORITY_ADMISSION');
  assert(clock()<authorized.expiresMs,'IGAPS_AUTHORITY_ENROLLMENT_EXPIRED_BEFORE_ORIGINAL');
  const launchContext=await observeOriginal(grant);
  const b=launchContext?.config?.binding;
  assert(b&&b.operation===operation&&b.requestId===grant.requestId&&b.reservation===grant.reservation&&
    b.subjectSha256===grant.subjectSha256&&b.admissionBindingSha256===grant.bindingSha256&&
    b.commonR4ManifestSha256===manifest&&b.inputManifestSha256===kit&&
    Number.isSafeInteger(b.nativePeer?.pid)&&b.nativePeer.pid>0&&
    typeof b.nativePeer.creationFiletime==='string'&&/^[1-9][0-9]{14,19}$/.test(b.nativePeer.creationFiletime)&&
    launchContext.root===authorized.root&&launchContext.kit===authorized.kit,'IGAPS_AUTHORITY_ORIGINAL_BINDING');
  const now=clock();
  assert(Number.isSafeInteger(now)&&now<authorized.expiresMs,'IGAPS_AUTHORITY_ENROLLMENT_EXPIRED_AFTER_ADMISSION');
  const body={schema:'BKL046_IGAPS_BOOTSTRAP_TICKET_V1',operation,ticketId:crypto.randomUUID(),
    issuedMs:now,expiresMs:Math.min(now+120000,authorized.expiresMs),launchContext};
  const bytes=Buffer.from(JSON.stringify(body));
  const signature=crypto.sign(null,bytes,authorization.signer).toString('base64');
  const packet=Buffer.from(JSON.stringify({body,signature}));
  const claim=await storeTicket(packet,hash(packet));
  assert(claim?.sha256===hash(packet),'IGAPS_AUTHORITY_TICKET_READBACK');
  return {requestId:grant.requestId,reservation:grant.reservation,ticketSha256:claim.sha256,
    scope:'TICKET_STAGED_WITH_ADMISSION'};
}
module.exports={prepare};
