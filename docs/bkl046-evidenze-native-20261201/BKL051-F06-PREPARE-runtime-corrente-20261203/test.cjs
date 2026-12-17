'use strict';
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const {spawn,execFileSync}=require('node:child_process');
const {once}=require('node:events');
const {finished}=require('node:stream/promises');
const {sendAuthorityToOriginal}=require('./handoff.cjs');

const [python,base,launcher,root,nodePin,pythonPin,verifierPath]=process.argv.slice(2);
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':
   v&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
const raw=v=>Buffer.from(canonical(v),'ascii');
const pairs=[0,1,2,3].map(()=>crypto.generateKeyPairSync('ed25519'));
const pub=i=>pairs[i].publicKey.export({format:'der',type:'spki'}).toString('base64');
const sign=(v,i)=>raw({body:v,signature:crypto.sign(null,raw(v),pairs[i].privateKey).toString('base64')});
const trust=raw({protocol:'DSG_BKL051_F06_TRUST_V2',arbPublic:pub(0),rqPublic:pub(1),ownerPublic:pub(2),supervisorPublic:pub(3)});

function py(script,args,environ={}){
   return execFileSync(python,['-I','-S','-B',path.join(__dirname,script),...args],
      {env:{...process.env,...environ},windowsHide:true,timeout:30000}).toString();
}
py('componi-fixture.py',[base,launcher,root,process.execPath,nodePin,pythonPin],{F06_TEST_TRUST_PIN:sha(trust)});
py('prepara-fixture.py',[root,root]);
const spec=JSON.parse(fs.readFileSync(path.join(root,'test-invocation.json')));
const plan=JSON.parse(fs.readFileSync(path.join(root,'TEST-ONLY-plan.json')));
const prepare=JSON.parse(fs.readFileSync(path.join(root,'TEST-ONLY-prepare.json')));
const launcherMembersSha256=JSON.parse(fs.readFileSync(path.join(launcher,'launcher-manifest.json')));
const subject=sha(raw({protocol:'DSG_BKL051_F06_REVIEW_SUBJECT_V2',bootstrapBinding:plan.bootstrapBinding,
   launcherMembersSha256}));
const scope='DSG_BKL051_F06_COMPLETE_VM_LAUNCHER';
const operation='3711a439a3db4040b7eb7cfcf1cd19e0';
const shared={protocol:'DSG_BKL051_F06_REVIEW_V1',scope,operation,subjectSha256:subject,decision:'APPROVED'};
const arb=sign({...shared,role:'ARB'},0);
const rq=sign({...shared,role:'RQ',arbSha256:sha(arb)},1);
function owner(planSha256){
   return sign({protocol:'DSG_BKL051_F06_OWNER_GRANT_V1',scope,operation,subjectSha256:subject,
      arbSha256:sha(arb),rqSha256:sha(rq),planSha256,approvalSha256:prepare.approvalSha256,maxStarts:1,
      actions:['ACQUIRE','PREPARE','START','CLOSE_NATURAL','RELEASE'],
      notBeforeMs:Date.now()-1_000,expiresAtMs:Date.now()+180_000},2);
}
const registry=path.join(root,'synthetic-state');
fs.mkdirSync(registry);
const guardian=spawn(python,['-I','-S','-B','-c','import sys; sys.stdin.buffer.read()'],
      {windowsHide:true,stdio:['pipe','ignore','pipe']});
guardian.stderr.resume();
const guardianExit=once(guardian,'close');
async function trial(valid){
   const child=spawn(spec.python,spec.argv,{windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe']});
   const closed=once(child,'close');
   let frame='',out='',err='';
   child.stdio[3].on('data',v=>{frame+=v.toString();});
   child.stdout.on('data',v=>{out+=v.toString();});
   child.stderr.on('data',v=>{err+=v.toString();});
   try{
      await finished(child.stdio[3]);
      const match=/^([0-9]+) ([0-9]+)\r?\n$/.exec(frame);
      assert(match && Number(match[1])===child.pid,err+frame);
      const reservation=crypto.randomUUID();
      const active=raw({protocol:'DSG_PI_SERIAL_V1',milestone:'BKL-051',operation,reservation,
          startedUTC:'2026-11-30T00:00:00Z',coordinatorPid:guardian.pid});
      const original=Buffer.from('{"pid":'+child.pid+',"creationFiletime":'+match[2]+',"callerPid":'+process.pid+'}');
      fs.writeFileSync(path.join(registry,'active.json'),active);
      fs.writeFileSync(path.join(registry,reservation+'-acquired.json'),active,{flag:'wx'});
      fs.writeFileSync(path.join(registry,reservation+'-original.json'),original,{flag:'wx'});
      const owned={child,identity:{status:'ORIGINAL_BOUND',pid:child.pid,callerPid:process.pid}};
      await sendAuthorityToOriginal(owned,{operation,reservation,guardianPid:guardian.pid,
         activeSha256:sha(active),originalSha256:sha(original)},
         {trust,arb,rq,owner:owner(valid?prepare.planSha256:'0'.repeat(64)),verifier:fs.readFileSync(verifierPath)});
      const status={protocol:prepare.protocol,command:'STATUS'};
      const exit={protocol:prepare.protocol,command:'EXIT'};
      child.stdin.end([status,prepare,exit].map(JSON.stringify).join('\n')+'\n');
      const [code,signal]=await closed;
      const records=out.trim().split('\n').filter(Boolean).map(JSON.parse);
      assert.equal(signal,null,err);
      if(!valid){
         assert.equal(records[0]?.status?.prepareAttemptConsumed,false,err+'\n'+out);
         assert(records.slice(1).some(value=>!value.ok),err+'\n'+out);
         assert(!fs.existsSync(spec.absentOutputNativeWork));
         return {rejected:true,reportedFault:records.at(1)?.status?.lastFailure?.message??records.at(1)?.error??null};
      }
      assert.equal(code,0,err+'\n'+out);
      assert.equal(records.length,3,err+'\n'+out);
      assert.equal(records[0].status.prepareAttemptConsumed,false);
      if (records[1].error === 'DARK_STAGING_FREE_SPACE') {
         assert.equal(records[1].status.preparation.state, 'FAILED_HELD');
         assert.equal(records[1].status.preparation.nativeStartAuthorized, false);
         assert.equal(records[2].status.preparation.state, 'RELEASED_NO_START');
         assert.equal(records[2].status.driverExitCommitted, true);
         assert.deepEqual(fs.readdirSync(path.dirname(spec.absentOutputNativeWork)), []);
         return {staged:false, capacityRefused:true, reason:records[1].error, releasedWithoutStart:true};
      }
      assert.equal(records[1].ok,true,out);
      assert.equal(records[1].status.preparation.state,'STAGED_NO_START_GRANT');
      assert.equal(records[1].status.preparation.sourceLocks.heldHandles,5);
      assert.equal(records[1].status.preparation.nativeStartAuthorized,false);
      assert.equal(records[2].status.preparation.state,'RELEASED_NO_START');
      assert.equal(records[2].status.preparation.sourceLocks.heldHandles,0);
      assert.equal(records[2].status.driverExitCommitted,true);
      return {staged:true,inputsHeld:5,released:true};
   } finally {
      if(!child.stdio[4].writableEnded)child.stdio[4].end();
      if(!child.stdin.writableEnded)child.stdin.end();
   }
}
(async()=>{
   try {
      const bad=await trial(false);
      const good=await trial(true);
      const report={bootstrapModules:spec.moduleCount,reviewSubjectSha256:subject,
         wrongSignedPlan:bad,exactSignedPlan:good,commands:['STATUS','PREPARE','EXIT'],
         ephemeralKeys:true,syntheticCoordinatorRecords:true,nativeAdmissionRequested:false,pixInsightStarted:false};
      fs.writeFileSync(path.join(root,'riscontro.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
      console.log(JSON.stringify(report));
   } finally {
      guardian.stdin.end();
      await guardianExit;
   }
})().catch(err=>{console.error(err);process.exitCode=1;});
