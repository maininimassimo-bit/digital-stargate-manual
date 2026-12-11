'use strict';
const assert = require('node:assert/strict');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const { EventEmitter } = require('node:events');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const runtime = 'O:/dsg-shared-runtime-v3';
const moduleFile = runtime+'/calibration-api-probe-integration-20261117-r1/'+
  'vm-dsg-shared-candidata-v16-d0de045ea93d293e8e3f517f8fb3b73b/probe_common_owner_r3.cjs';
const pins = {
  module:'582b2ee102342daff70b32f2dcc082be2fbe8f71324d8fe3f3cd5cff0c1f66f1',
  descriptors:{
    a70f42a6b3039e1912efc59646b9dc41:'d9e1ebaf520a473a0e1773aac63609f09746857ac33072a2f43e50f1bc91345a',
    '70b7974e4a8f06ae1b82ed004e7db25c':'048c2a30302b31c8dfa4688e1a771fb0ad0be9b0511f873d664b247bbe316e27'
  }
};
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const bytes = fs.readFileSync(moduleFile);
assert.equal(sha(bytes),pins.module);
for(const [operation,hash] of Object.entries(pins.descriptors)){
  const descriptor = fs.readFileSync(runtime+'/BKL051-scientific-descriptor-'+operation+'.json');
  assert.equal(sha(descriptor),hash);
  assert.equal(JSON.parse(descriptor).modules.common,moduleFile);
}
const box = {exports:{}};
vm.runInThisContext('(function(module,require){'+bytes.toString('utf8')+'\n})',
  {filename:moduleFile})(box,name=>{assert.equal(name,'node:vm'); return vm;});
const {OwnedCommonAdmission} = box.exports;
let blockedHostCalls = 0;
const unavailable = () => {blockedHostCalls++; throw Error('Fixture host access denied');};
const host = {fs:{readFileSync:unavailable},crypto,cp:{spawn:unavailable},require:unavailable};
const owner = () => new OwnedCommonAdmission(host,'0'.repeat(32));

function shortWait(promise){
  let timer;
  return Promise.race([promise,new Promise((_,reject)=>{
    timer=setTimeout(()=>reject(Error('Fixture wait timed out')),5000);
  })]).finally(()=>clearTimeout(timer));
}

async function invalid(role){
  const lease = owner();
  const leaf = path.join(__dirname,'missing-controlled-child-do-not-create.exe');
  assert.equal(fs.existsSync(leaf),false);
  const witness = cp.spawn(leaf,[],{windowsHide:true,stdio:'pipe'});
  let first;
  try {
    lease.capture(role,witness);
  } catch(error) {
    first = error;
  }
  assert(first);
  assert.equal(first.message,'API_PROBE_COMMON_ORIGINAL_CHILD');
  assert.equal(lease[role].child,witness);
  assert.equal(lease.firstError,first);
  await shortWait(lease[role].closePromise);
  assert.equal(lease[role].error.code,'ENOENT');
  assert.equal(lease.firstError,first);
  assert(lease.secondaryErrors.includes(lease[role].error));
  assert.throws(()=>lease.custody(),/ORIGINAL_ACTOR_OR_FAILED/);
  return {role,firstErrorPreserved:true,actualNodeErrorCode:lease[role].error.code,
          closeObserved:true,sameChildRetained:true,leaseRefused:true};
}

async function valid(role){
  const lease = owner();
  const witness = cp.spawn(process.execPath,['-e','process.stdin.resume()'],
    {windowsHide:true,stdio:'pipe'});
  try {
    assert.equal(lease.capture(role,witness),witness);
    lease.original(lease[role]);
    if(role==='guardian') lease.requireLiveGuardian();
    const substitute = new EventEmitter();
    assert.throws(()=>lease.capture(role,substitute),new RegExp(role.toUpperCase()+'_REPLAY'));
    assert.equal(lease[role].child,witness);
    witness.stdin.end();
    assert.deepEqual(await shortWait(lease[role].closePromise),{code:0,signal:null});
    lease.original(lease[role],{closed:true});
    if(role==='guardian'){
      assert.equal(lease.firstError.message,'UNEXPECTED_GUARDIAN_EXIT');
      assert.throws(()=>lease.requireLiveGuardian(),/UNEXPECTED_GUARDIAN_EXIT/);
    } else {
      assert.equal(lease.failed,false);
    }
    return {role,actualChildHandleVerified:true,duplicateCaptureRejected:true,cleanClose:true,
            unexpectedExitRefused:role==='guardian'};
  } finally {
    if(witness.exitCode===null&&witness.signalCode===null) witness.kill();
  }
}

async function main(){
  const failures=[],controlled=[];
  for(const role of ['guardian','parent']){
    failures.push(await invalid(role));
    controlled.push(await valid(role));
  }
  assert.equal(blockedHostCalls,0);
  console.log(JSON.stringify({schema:'BKL046_API_PROBE_R4_ACTUAL_CHILD_LIFECYCLE_V1',
    finding:'ARB-APIOP-R4-001',sourceSha256:pins.module,exactDescriptorsVerified:2,
    failedStarts:failures,controlledProcesses:controlled,admissionRequested:false,
    canonicalHostIoCalls:blockedHostCalls,pixInsightStarted:false},null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
