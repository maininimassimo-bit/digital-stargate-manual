'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {prepare}=require('./authority.cjs');

const dir=path.resolve(process.argv[2]);
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const raw=value=>Buffer.from(JSON.stringify(value));
const roles=['arb','rq','deployment','enrollment','supervisor'];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const pub=role=>keys[role].publicKey.export({type:'spki',format:'der'}).toString('base64');
const subjectSha256='a'.repeat(64);
const operation='BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001';
const scope='BKL046_IGAPS_COMPLETE_VM_LAUNCHER';
const r4ManifestSha256='61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150';
const inputManifestSha256='cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9';
const requestId='10000000-1000-4000-9000-000000000001';
const reservation='20000000-2000-4000-9000-000000000001';
const now=1795962000000;
const expected={subjectSha256,host:'DSG-SHARED',root:path.join(dir,'root'),kit:path.join(dir,'kit')};
function signed(role,body,key=keys[role].privateKey) {
  const bytes=raw({scope,subjectSha256,operation,decision:'APPROVED',...body});
  return raw({bodyBase64:bytes.toString('base64'),signature:crypto.sign(null,bytes,key).toString('base64')});
}
const trust={schema:'BKL046_IGAPS_COMPLETE_ROLE_TRUST_V1',scope,subjectSha256,
  keys:Object.fromEntries(roles.map(role=>[role,pub(role)]))};
const arb={schema:'BKL046_IGAPS_ARB_APPROVAL_V1'};
const records={trust:raw(trust),arb:signed('arb',arb)};
const rq={schema:'BKL046_IGAPS_RQ_APPROVAL_V1',arbSha256:hash(records.arb)};
records.rq=signed('rq',rq);
const deployment={schema:'BKL046_IGAPS_DEPLOYMENT_APPROVAL_V1',arbSha256:hash(records.arb),rqSha256:hash(records.rq),
 host:expected.host,r4ManifestSha256,inputManifestSha256,root:expected.root,kit:expected.kit};
records.deployment=signed('deployment',deployment);
const enrollment={schema:'BKL046_IGAPS_ENROLLMENT_V1',deploymentSha256:hash(records.deployment),
 host:expected.host,requestId,supervisorPublic:pub('supervisor'),issuedMs:now-1000,expiresMs:now+150000};
records.enrollment=signed('enrollment',enrollment);
const pins=Object.fromEntries(Object.entries(records).map(([k,v])=>[k,hash(v)]));
const good={records,pins,expected,signer:keys.supervisor.privateKey};
const grant={status:'ADMITTED',operation,requestId,reservation,subjectSha256,r4ManifestSha256,
 bindingSha256:'b'.repeat(64)};
const context={root:expected.root,kit:expected.kit,config:{binding:{operation,requestId,reservation,subjectSha256,
 admissionBindingSha256:grant.bindingSha256,commonR4ManifestSha256:r4ManifestSha256,inputManifestSha256,
 nativePeer:{pid:4321,creationFiletime:'134400000010000001'}}}};

function mutate(key,bytes) {return {...good,pins:{...pins,[key]:hash(bytes)},records:{...records,[key]:bytes}};}
async function main() {
  const negative={};
  let calls;
  function session({auth=good,approval=grant,observed=context,store,used=false,clock=()=>now}={}) {
    calls={admit:0,observe:0,write:0};
    return prepare({authorization:auth,clock,
      async consumeEnrollment(item) {
        assert.equal(item.requestId,requestId);
        return !used;
      },
      async requestAdmission(request) {calls.admit++;assert.equal(request.requestId,requestId);return approval;},
      async observeOriginal() {calls.observe++;return observed;},
      async storeTicket(packet,pin) {
        calls.write++;
        const {body,signature}=JSON.parse(packet);
        assert(crypto.verify(null,raw(body),keys.supervisor.publicKey,Buffer.from(signature,'base64')));
        assert.equal(body.launchContext.config.binding.reservation,reservation);
        assert.equal(hash(packet),pin);
        return {sha256:store||pin};
      }});
  }
  async function reject(name,code,opts,expectedCounts={admit:0,observe:0,write:0}) {
    await assert.rejects(session(opts),new RegExp(code));
    assert.deepEqual(calls,expectedCounts);
    negative[name]=code;
  }
  assert.equal((await session()).scope,'TICKET_STAGED_WITH_ADMISSION');
  assert.deepEqual(calls,{admit:1,observe:1,write:1});
  await reject('trustPin','IGAPS_AUTHORITY_PIN:trust',{auth:{...good,pins:{...pins,trust:'0'.repeat(64)}}});
  await reject('sameRoleKey','IGAPS_AUTHORITY_ROLE_REUSE',{auth:mutate('trust',raw({...trust,keys:{...trust.keys,rq:pub('arb')}}))});
  await reject('rejectedArb','IGAPS_AUTHORITY_REVIEW_SCOPE:arb',{auth:mutate('arb',signed('arb',{...arb,decision:'REJECTED'}))});
  await reject('forgedRq','IGAPS_AUTHORITY_SIGNATURE:rq',{auth:mutate('rq',signed('rq',rq,keys.arb.privateKey))});
  await reject('foreignArbAnchor','IGAPS_AUTHORITY_RQ_ARB_PIN',{auth:mutate('rq',signed('rq',{...rq,arbSha256:'c'.repeat(64)}))});
  await reject('foreignHost','IGAPS_AUTHORITY_DEPLOYMENT_BINDING',{auth:mutate('deployment',signed('deployment',{...deployment,host:'OTHER'}))});
  await reject('expired','IGAPS_AUTHORITY_ENROLLMENT_BINDING',{auth:mutate('enrollment',signed('enrollment',{...enrollment,expiresMs:now}))});
  await reject('foreignSigner','IGAPS_AUTHORITY_SUPERVISOR_KEY',{auth:{...good,signer:keys.enrollment.privateKey}});
  await reject('enrollmentReused','IGAPS_AUTHORITY_ENROLLMENT_ALREADY_USED',{used:true});
  let early=0;
  await reject('expiresBeforeOriginal','IGAPS_AUTHORITY_ENROLLMENT_EXPIRED_BEFORE_ORIGINAL',
    {clock:()=>early++ ? enrollment.expiresMs : now},{admit:1,observe:0,write:0});
  await reject('admissionDenied','IGAPS_AUTHORITY_ADMISSION',{approval:{...grant,status:'DENIED'}},{admit:1,observe:0,write:0});
  await reject('originalReservation','IGAPS_AUTHORITY_ORIGINAL_BINDING',{observed:{...context,config:{binding:{...context.config.binding,
      reservation:'20000000-2000-4000-9000-000000000002'}}}},{admit:1,observe:1,write:0});
  let n=0;
  await reject('expiresAfterAdmission','IGAPS_AUTHORITY_ENROLLMENT_EXPIRED_AFTER_ADMISSION',
    {clock:()=>n++ >= 2 ? enrollment.expiresMs : now},{admit:1,observe:1,write:0});
  await reject('invalidReadback','IGAPS_AUTHORITY_TICKET_READBACK',{store:'0'.repeat(64)},{admit:1,observe:1,write:1});
  fs.writeFileSync(path.join(dir,'riepilogo.json'),JSON.stringify({
    positive:true,negative,cryptographyActual:true,registryAdmissionSimulated:true,
    realReviewReceiptsProduced:false,pixInsightStarted:false},null,2)+'\n',{flag:'wx'});
}
main().catch(error=>{console.error(error);process.exitCode=1;});
