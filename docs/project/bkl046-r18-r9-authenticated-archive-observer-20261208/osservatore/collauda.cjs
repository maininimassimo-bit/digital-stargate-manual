'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const crypto=require('node:crypto');
const {EventEmitter}=require('node:events');
const {PassThrough}=require('node:stream');
const {createCoordinatorAuthority}=require('./coordinator_authority.cjs');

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
 const guardian=add(common+'coordinator.py',fs.readFileSync(require.resolve('./coordinator.py')));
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
 let spawns=0;
 const host={crypto,fs:{readFileSync(leaf){assert(files.has(leaf));return files.get(leaf);}},cp:{spawn(exe,args,opts){
  spawns++;
  assert.equal(exe,python);
  assert.deepEqual(args.slice(0,4),['-I','-S','-B','-c']);
  assert.deepEqual(args.slice(5),[guardian.path,guardian.sha256,'--observe-archive-v1',current.sha256,operation,reservation]);
  assert.deepEqual(opts,{windowsHide:true,stdio:['ignore','pipe','pipe']});
  const child=new EventEmitter();
  child.stdout=new PassThrough();child.stderr=new PassThrough();
  setImmediate(()=>{
   const value={protocol:'DSG_R4_ARCHIVE_OBSERVATION_V1',operation,reservation,status:'VERIFIED_RELEASE'};
   if(scenario==='wrong_response')value.reservation='f'.repeat(36);
   child.stdout.write(Buffer.from(JSON.stringify(value)));
   child.emit('close',0,null);
  });
  return child;
 }}};
 const authority=createCoordinatorAuthority(host,{common:pinned,handoff,lock:reviewedLock,python:runtime});
 if(scenario==='changed_current')files.set(current.path,Buffer.concat([files.get(current.path),Buffer.from(' ')]));
 return {invoke:()=>authority.observeArchivedRelease(descriptor,reservation),count:()=>spawns};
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
 fs.writeFileSync(process.argv[2],JSON.stringify({schema:'BKL046_R18_AUTHENTICATED_OBSERVER_DISPATCH_V1',
   isolatedLaunchCounts:results,mockedChildProcess:true,canonicalRegistryAccesses:0},null,2)+'\n',{flag:'wx'});
}
main().catch(error=>{console.error(error);process.exitCode=1;});

