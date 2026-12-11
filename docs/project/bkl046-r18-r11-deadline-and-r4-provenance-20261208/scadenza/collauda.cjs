'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const cp=require('node:child_process');
const {once}=require('node:events');
const crypto=require('node:crypto');
const {EventEmitter}=require('node:events');
const {PassThrough}=require('node:stream');
const vm=require('node:vm');
const source=fs.readFileSync(require.resolve('./coordinator_authority.cjs'),'utf8');

function fakeClock(){
 let now=0;
 const schedule=new Map();
 return {
  set(callback,interval){
   const id={};
   schedule.set(id,{callback,due:now+interval});
   return id;
  },
  clear(id){schedule.delete(id);},
  now(){return now;},
  advanceWithoutCallbacks(interval){now+=interval;},
  advance(interval){
   const target=now+interval;
   while(true){
    const next=[...schedule.entries()].sort((a,b)=>a[1].due-b[1].due)[0];
    if(!next||next[1].due>target)break;
    now=next[1].due;
    schedule.delete(next[0]);
    next[1].callback();
   }
   now=target;
  },
 };
}

const common='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/';
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const operation='c'.repeat(32);
const reservation='fe07f35f-ab77-430a-87b7-a529f2187768';
const reviewedLock=['11','01000000000000000000000000000000'];
const archiveId=['12','02000000000000000000000000000000'];
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function harness(scenario){
 const files=new Map();
 function add(name,value){
  const raw=Buffer.isBuffer(value)?value:Buffer.from(JSON.stringify(value));
  files.set(name,raw);
  return {path:name,byteLength:raw.length,sha256:hash(raw)};
 }
 const guardian=add(common+'coordinator.py',Buffer.from('isolated guardian fixture'));
 const adapter=add(common+'original-parent-adapter.cjs',Buffer.from('isolated adapter pin'));
 const arb=add(common+'ARB-R4.md',Buffer.from('isolated ARB fixture'));
 const rq=add(common+'RQ-R4.md',Buffer.from('isolated RQ fixture'));
 const manifest=add(common+'MANIFEST-R4.json',[guardian,adapter].map(pin=>({Path:pin.path,Hash:pin.sha256})));
 const current=add(common+'CURRENT.json',{
  protocol:'DSG_PI_COMMON_COORDINATION_R4',identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',
  state:'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS',participants:['BKL-046','BKL-049','BKL-051'],
  root:common.slice(0,-1),sharedState:common+'state',manifest:manifest.path,manifestSha256:manifest.sha256,
  reviewedGuardianSha256:guardian.sha256,newScientificPlanBindingRequired:true,
  processAdoptionAllowed:false,recoveryOrAutomaticRetryProvided:false,
  reviews:Object.fromEntries([arb,rq].map(row=>[row.path.slice(common.length),{path:row.path,sha256:row.sha256,result:'APPROVED'}])),
  archiveObserver:scenario==='missing'?undefined:{
   protocol:'DSG_R4_ARCHIVE_OBSERVER_V1',
   stateIds:Array.from({length:4},()=>reviewedLock),
   lockId:scenario==='different_lock'?archiveId:reviewedLock,
   archiveId:scenario==='different_archive'?reviewedLock:archiveId,
  },
 });
 const handoff=add('O:/dsg-shared-runtime-v3/fixture/handoff.cjs',Buffer.from('reviewed handoff fixture'));
 const runtime=add(python,Buffer.from('reviewed Python image fixture'));
 const archive='O:/dsg-shared-r4-permanent-v3';
 const storage=add('O:/dsg-shared-runtime-v3/fixture/STORAGE-CONTRACT.json',{
  protocol:'DSG_CAL_API_STORAGE_V1',status:'QUALIFIED',
  pins:{permanent:{path:archive,device:'12',ancestry:[[archive,['12','2','7']]]}},
 });
 const pinned=[guardian,adapter,arb,rq,manifest,current];
 const descriptor={scope:{operationRef:operation},rows:[...pinned,handoff,storage],storageContract:storage};
 let spawns=0,kills=0,child=null,deliver=null,closed=null;
 const clock=fakeClock();
 const compiled={exports:{}};
 vm.compileFunction(source,['module','require','setTimeout','clearTimeout','performance'])(
  compiled,require,clock.set,clock.clear,{now:clock.now});
 const {createCoordinatorAuthority}=compiled.exports;
 const host={crypto,fs:{readFileSync(leaf){assert(files.has(leaf));return files.get(leaf);}},cp:{spawn(exe,args,opts){
  spawns++;
  assert.equal(exe,python);
  assert.deepEqual(args.slice(0,4),['-I','-S','-B','-c']);
  assert.deepEqual(args.slice(5),[guardian.path,guardian.sha256,'--observe-archive-v1',current.sha256,operation,reservation]);
  assert.deepEqual(opts,{windowsHide:true,stdio:['ignore','pipe','pipe']});
  if(scenario==='real_original'){
   child=cp.spawn(process.execPath,['-e','setTimeout(()=>{},60000)'],
       {windowsHide:true,stdio:['ignore','pipe','pipe']});
   closed=once(child,'close');
   return child;
  }
  child=new EventEmitter();
  child.pid=1234;child._handle={};child.exitCode=null;child.signalCode=null;
  child.stdout=new PassThrough();child.stderr=new PassThrough();
  child.kill=()=>{
   kills++;
   child.signalCode='SIGTERM';
   child.emit('close',null,'SIGTERM');
   return true;
  };
  deliver=()=>{
   const value={protocol:'DSG_R4_ARCHIVE_OBSERVATION_V1',operation,reservation,status:'VERIFIED_RELEASE'};
   if(scenario==='wrong_response')value.reservation='f'.repeat(36);
   child.stdout.write(Buffer.from(JSON.stringify(value)));
   child.exitCode=0;
   child.emit('close',0,null);
  };
  if(['normal','wrong_response'].includes(scenario))setImmediate(deliver);
  return child;
 }}};
 const authority=createCoordinatorAuthority(host,{common:pinned,handoff,lock:reviewedLock,python:runtime});
 if(scenario==='changed_current')files.set(current.path,Buffer.concat([files.get(current.path),Buffer.from(' ')]));
 return {invoke:(id=reservation)=>authority.observeArchivedRelease(descriptor,id),
     count:()=>spawns,kills:()=>kills,advance:clock.advance,advanceWithoutCallbacks:clock.advanceWithoutCallbacks,deliver:()=>deliver(),
     replaceHandle:()=>{child._handle={};},exitedWithoutClose:()=>{child.exitCode=0;},closed:()=>closed};

}

async function main(){
 const results={};
 for(const scenario of ['normal','missing','different_lock','different_archive','changed_current','wrong_response']){
  const test=harness(scenario);
  if(scenario==='normal'){
   assert.equal((await test.invoke()).status,'VERIFIED_RELEASE');
   assert.equal(test.count(),1);
  }else if(scenario==='wrong_response'){
   await assert.rejects(test.invoke(),/OBSERVER_RESPONSE/);
   assert.equal(test.count(),1);
  }else{
   assert.throws(test.invoke,/OBSERVER_AUTHORITY|OBSERVER_ARCHIVE_BINDING|PIN_CHANGED/);
   assert.equal(test.count(),0);
  }
  results[scenario]=test.count();
 }
 const delayed=harness('delayed');
 const first=delayed.invoke();
 delayed.advance(5000);
 assert.equal((await first).status,'WAIT_SAME_ARCHIVE_OBSERVATION');
 assert.throws(()=>delayed.invoke('ee07f35f-ab77-430a-87b7-a529f2187768'),/ORIGINAL_OBSERVER_REQUEST/);
 const second=delayed.invoke();
 delayed.deliver();
 const finished=await second;
 assert.equal(finished.status,'VERIFIED_RELEASE');
 assert.equal(typeof finished.observedAtUtc,'string');
 assert.equal((await delayed.invoke()),finished);
 delayed.advance(60000);
 assert.equal(delayed.count(),1);
 assert.equal(delayed.kills(),0);
 const deadlines={};
 for(const scenario of ['live_original','different_handle','exited_no_close']){
  const test=harness(scenario);
  const original=test.invoke();
  test.advance(5000);
  assert.equal((await original).status,'WAIT_SAME_ARCHIVE_OBSERVATION');
  if(scenario==='different_handle')test.replaceHandle();
  if(scenario==='exited_no_close')test.exitedWithoutClose();
  test.advance(54999);
  const stuck=assert.rejects(test.invoke(),/R4_OBSERVER_EXECUTION_DEADLINE/);
  test.advance(1);
  await stuck;
  await assert.rejects(test.invoke(),/R4_OBSERVER_EXECUTION_DEADLINE/);
  test.deliver();
  await assert.rejects(test.invoke(),/R4_OBSERVER_EXECUTION_DEADLINE/);
  assert.equal(test.count(),1);
  assert.equal(test.kills(),scenario==='live_original'?1:0);
  deadlines[scenario]=test.kills();
 }
 const delayedTimer=harness('late_close_before_timer');
 const pending=delayedTimer.invoke();
 delayedTimer.advance(5000);
 assert.equal((await pending).status,'WAIT_SAME_ARCHIVE_OBSERVATION');
 const late=assert.rejects(delayedTimer.invoke(),/R4_OBSERVER_EXECUTION_DEADLINE/);
 delayedTimer.advanceWithoutCallbacks(55001);
 delayedTimer.deliver();
 await late;
 assert.equal(delayedTimer.kills(),0);
 await assert.rejects(delayedTimer.invoke(),/R4_OBSERVER_EXECUTION_DEADLINE/);
 assert.equal(delayedTimer.count(),1);
 const actual=harness('real_original');
 const started=actual.invoke();
 actual.advance(5000);
 assert.equal((await started).status,'WAIT_SAME_ARCHIVE_OBSERVATION');
 actual.advance(54999);
 const live=assert.rejects(actual.invoke(),/R4_OBSERVER_EXECUTION_DEADLINE/);
 actual.advance(1);
 await live;
 const termination=await actual.closed();
 assert.equal(termination[1],'SIGTERM');
 assert.equal(actual.count(),1);
 fs.writeFileSync(process.argv[2],JSON.stringify({schema:'BKL046_R18_BOUNDED_OBSERVER_MONOTONIC_V2',
   isolatedLaunchCounts:results,delayedSameChild:delayed.count()===1,deadlineTerminationAttempts:deadlines,
   staleCompletionRejected:true,lateCloseBeforeTimerRejected:true,originalWin32ChildTerminated:true,mockedFailureCases:true,canonicalRegistryAccesses:0},null,2)+'\n',{flag:'wx'});
}
main().catch(error=>{console.error(error);process.exitCode=1;});

