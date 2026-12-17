'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');

const {prepare} = require(process.argv[2]);
const exactSubject = 'f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766';
const roles = ['arb','rq','deployment','enrollment','supervisor'];
const operation = 'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001';
const scope = 'BKL046_IGAPS_COMPLETE_VM_LAUNCHER';
const r4 = '61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150';
const kit = 'cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9';
const now = 100000000;
const bytes = data => Buffer.from(JSON.stringify(data));
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const keys = Object.fromEntries(roles.map(role => [role,crypto.generateKeyPairSync('ed25519')]));
const pub = role => keys[role].publicKey.export({type:'spki',format:'der'}).toString('base64');
const opt = {host:'DSG-SHARED',subjectSha256:exactSubject,root:'O:/review-fixture/root',kit:'O:/review-fixture/kit'};
const req = '649cace1-3343-4c89-8867-56af16c5a219';

function scenario(changes={}) {
  const assemble = (role,schema,more) => {
    const body = bytes({operation,scope,schema,subjectSha256:exactSubject,decision:'APPROVED',...more,...changes[role]});
    const signature = crypto.sign(null,body,keys[role].privateKey).toString('base64');
    return bytes({bodyBase64:body.toString('base64'),signature});
  };
  const trust = bytes({schema:'BKL046_IGAPS_COMPLETE_ROLE_TRUST_V1',scope,subjectSha256:exactSubject,
    keys:Object.fromEntries(roles.map(role=>[role,pub(changes.reusedRole&&role==='rq'?'arb':role)]))});
  const arb = assemble('arb','BKL046_IGAPS_ARB_APPROVAL_V1',{});
  const rq = assemble('rq','BKL046_IGAPS_RQ_APPROVAL_V1',{arbSha256:hash(arb)});
  const deployment = assemble('deployment','BKL046_IGAPS_DEPLOYMENT_APPROVAL_V1',
    {...opt,arbSha256:hash(arb),rqSha256:hash(rq),r4ManifestSha256:r4,inputManifestSha256:kit});
  const enrollment = assemble('enrollment','BKL046_IGAPS_ENROLLMENT_V1',
    {host:opt.host,requestId:req,supervisorPublic:pub('supervisor'),issuedMs:now-1000,
      expiresMs:now+1000,deploymentSha256:hash(deployment)});
  const records = {trust,arb,rq,deployment,enrollment};
  const pins = Object.fromEntries(Object.entries(records).map(([k,v])=>[k,hash(v)]));
  if(changes.altered)
    records.arb=Buffer.concat([arb,Buffer.from(' ')]);
  const signer=keys[changes.wrongSigner?'rq':'supervisor'].privateKey;
  return {records,pins,expected:opt,signer,now};
}

let consumed=0;
const boundary = new Error('FIXTURE_BEFORE_ADMISSION');
function run(changes) {
  return prepare({authorization:scenario(changes),clock:()=>now,
    consumeEnrollment(binding) {
      assert.equal(binding.requestId,req);
      consumed++;
      throw boundary;
    },
    requestAdmission() { throw new Error('UNEXPECTED_ADMISSION'); },
    observeOriginal() { throw new Error('UNEXPECTED_ORIGINAL'); },
    storeTicket() { throw new Error('UNEXPECTED_TICKET'); },
  });
}
const cases=[
  ['obsoleteARB',{arb:{subjectSha256:'ff8a63aeb1363403da081148e3ce621e354df7f075cbf2b83f011483cb357678'}},/IGAPS_AUTHORITY_REVIEW_SCOPE:arb/],
  ['mismatchedReviewLink',{rq:{arbSha256:'b'.repeat(64)}},/IGAPS_AUTHORITY_RQ_ARB_PIN/],
  ['wrongDeploymentHost',{deployment:{host:'FIXTURE-OTHER-HOST'}},/IGAPS_AUTHORITY_DEPLOYMENT_BINDING/],
  ['wrongProductionKit',{deployment:{inputManifestSha256:'c'.repeat(64)}},/IGAPS_AUTHORITY_DEPLOYMENT_BINDING/],
  ['expiredEnrollment',{enrollment:{expiresMs:now}},/IGAPS_AUTHORITY_ENROLLMENT_BINDING/],
  ['reusedRole',{reusedRole:true},/IGAPS_AUTHORITY_ROLE_REUSE/],
  ['changedBytes',{altered:true},/IGAPS_AUTHORITY_PIN:arb/],
  ['wrongSupervisor',{wrongSigner:true},/IGAPS_AUTHORITY_SUPERVISOR_KEY/]
];
async function main() {
  await assert.rejects(run(), err=>err===boundary);
  assert.equal(consumed,1);
  for (const [,change,error] of cases) {
    await assert.rejects(run(change),error);
    assert.equal(consumed,1);
  }
  process.stdout.write(JSON.stringify({subjectSha256:exactSubject,fixtureReplay:true,verifiedValidTestChain:true,
    rejected:cases.map(([label])=>label),signedOperationalEvidenceIssued:false,admissionCalls:0}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
