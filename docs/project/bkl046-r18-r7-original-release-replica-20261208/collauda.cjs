'use strict';
const assert=require('node:assert/strict');
const cp=require('node:child_process');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const readline=require('node:readline');
const {once}=require('node:events');
const {OriginalParentChannel}=require('./candidato/probe_parent_channel_r2.cjs');
const {OwnedCommonAdmission}=require('./candidato/probe_common_owner_r3.cjs');
const {makeParser}=require('./candidato/probe_passive_parser.cjs');

const scratch='O:\\dsg-shared-runtime-v3';
const canonical='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/';
const scope={operationRef:'c'.repeat(32),sessionNonce:'d'.repeat(32),
             planSha256:'e'.repeat(64),implementationSha256:'f'.repeat(64)};
const python=process.argv[2];
const replica=path.join(__dirname,'replica.py');

function childFor(root,role,extra=[]){
 const child=cp.spawn(python,['-I','-B','-S',replica,role,root,...extra],{stdio:['pipe','pipe','pipe']});
 child.stderr.on('data',data=>process.stderr.write(data));
 return child;
}
function bounded(wait){
 let timer;
 return Promise.race([wait,new Promise((_,reject)=>{
  timer=setTimeout(()=>reject(new Error('REPLICA_RESPONSE_TIMEOUT')),12000);
 })]).finally(()=>clearTimeout(timer));
}
async function run(scenario){
 const root=fs.mkdtempSync(path.join(scratch,'DSG-r7-exit-'));
 const children=[];
 let lease;
 let releaseCalls=0;
 let rebindingChecks=0;
 const host={cp,crypto,require,fs:{readFileSync(leaf){
  assert(lease);
  const allow=['active.json',lease.reservation+'-released.json'];
  const name=allow.find(name=>canonical+name===leaf);
  assert(name,'the facade only serves fixture records');
  return fs.readFileSync(path.join(root,'state',name));
 }}};
 const admission=new OwnedCommonAdmission(host,scope.operationRef,()=>{
  rebindingChecks++;
  return ()=>{throw Error('SECOND_ADMISSION_NOT_ALLOWED');};
 });
 try{
  const guardian=childFor(root,'guardian');
  children.push(guardian);
  admission.capture('guardian',guardian);
  const messages=readline.createInterface({input:guardian.stdout});
  lease=JSON.parse((await bounded(once(messages,'line')))[0]);
  assert.equal(lease.coordinatorPid,guardian.pid);
  assert.equal(lease.operation,scope.operationRef);
  admission.coordinationRecord=lease;
  admission.activeRaw=host.fs.readFileSync(canonical+'active.json');

  const parent=childFor(root,'parent',[lease.reservation]);
  children.push(parent);
  admission.capture('parent',parent);
  const owner=new OriginalParentChannel(parent,scope,makeParser(fs.readFileSync,crypto));
  admission.attachTransport(owner);
  const release=async proof=>{
   releaseCalls++;
   const response=once(messages,'line');
   guardian.stdin.end(JSON.stringify({command:'RELEASE',archiveProof:proof})+'\n');
   return JSON.parse((await bounded(response))[0]);
  };
  admission.reservation={child:parent,release};
  admission._releaseReservation=release;

  for(const command of ['status','prepare','release']){
   const response=await owner.request(command,null,{timeoutMilliseconds:10000});
   assert.equal(response.command,command);
   assert.equal(Object.hasOwn(response.result,'archiveProof'),false);
  }
  const exit=await owner.request('exit');
  const proof=exit.result.archiveProof;
  assert.deepEqual(Object.keys(proof.records).sort(),[
    'archive-commit.json','operation-prefinal.zip','postexit-accounting.json',
  ]);
  assert.deepEqual(await bounded(owner.closePromise),{code:0,signal:null});
  const archive=path.join(root,'archive','api-probe-'+scope.operationRef);
  if(scenario==='removed'){
   fs.unlinkSync(path.join(archive,'archive-commit.json'));
   await assert.rejects(admission.release(),/NORMAL_RELEASE_UNCONFIRMED|UNEXPECTED_GUARDIAN_EXIT/);
   assert.equal(await bounded(admission.guardian.closePromise).then(x=>x.code),1);
  }else if(scenario==='shadowed'){
   owner.originalExitResponse=()=>structuredClone(exit);
   await assert.rejects(admission.release(),/ORIGINAL_EXIT_READER_CHANGED/);
  }else{
   assert.equal((await admission.release()).status,'LEASE_RELEASED');
   assert.deepEqual(JSON.parse(admission.releaseRaw).archiveProof,JSON.parse(JSON.stringify(proof)));
  }
  const active=fs.existsSync(path.join(root,'state','active.json'));
  const receipt=fs.existsSync(path.join(root,'state',lease.reservation+'-released.json'));
  assert.equal(active,scenario!=='normal');
  assert.equal(receipt,scenario==='normal');
  assert.equal(releaseCalls,scenario==='shadowed'?0:1);
  assert.equal(rebindingChecks,scenario==='shadowed'?0:1);
  return {cleanOriginalParentExit:true,activeRetained:active,receiptPresent:receipt,
          releaseCalls,commonReviewedPrefixInvocations:rebindingChecks};
 }finally{
  for(const child of children){
   if(child.exitCode===null&&child.signalCode===null){
    const closed=once(child,'close');child.kill();await bounded(closed);
   }
  }
  const resolved=fs.realpathSync(root);
  assert.equal(path.dirname(resolved),fs.realpathSync(scratch));
  assert(path.basename(resolved).startsWith('DSG-r7-exit-'));
  fs.rmSync(resolved,{recursive:true});
 }
}

async function main(){
 const results={};
 for(const scenario of ['normal','removed','shadowed'])results[scenario]=await run(scenario);
 fs.writeFileSync(process.argv[3],JSON.stringify({schema:'BKL046_R18_R7_ISOLATED_ORIGINAL_RELEASE_V1',
     outcomes:results,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2)+'\n',{flag:'wx'});
}
main().catch(error=>{console.error(error);process.exitCode=1;});

