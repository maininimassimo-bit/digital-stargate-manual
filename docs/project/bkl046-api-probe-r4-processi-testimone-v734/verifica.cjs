'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const cp = require('node:child_process');
const moduleApi = require('node:module');

const witnessed = path.join(__dirname, 'testimone.cjs');
const seedPath = path.join(path.dirname(__dirname), 'BKL046-API-probe-R4-ordine-v540', 'verifica.cjs');
const seed = fs.readFileSync(seedPath);
const seedPin = 'bd0715ce2bcef834b5e8dcdde8beafe2078c3c77e69f9fffad9d0b8d4bb5764b';
assert.equal(crypto.createHash('sha256').update(seed).digest('hex'), seedPin);
const text = seed.toString('utf8');
const anchor = "\nconst OP = '1'.repeat(32);";
const cutoff = text.indexOf(anchor);
assert(cutoff > 0 && text.indexOf(anchor, cutoff + 1) === -1);
const base = vm.runInThisContext('(function(require){' + text.slice(0,cutoff) +
  '\nreturn {OwnedCommonAdmission,staticBytes,registry,localRequire};\n})',
  {filename:seedPath+':verified-static-prefix'})(moduleApi.createRequire(seedPath));

const OP = '1'.repeat(32);
const TOKEN = '11111111-2222-4333-8444-555555555555';
const protocol = 'DSG_PARENT_IDENTITY_FD3_V2';
function fixture(scenario) {
  const children = [];
  let activeReads = 0, releaseReads = 0, parentStarts = 0, guardStarts = 0;
  let parent, guardian;
  function launch(role) {
    const stdio = ['pipe','pipe','pipe',...(role === 'parent' ? ['pipe'] : [])];
    const child = cp.spawn(process.execPath, [witnessed,role,scenario,String(process.pid)],
      {stdio,windowsHide:true});
    const closed = new Promise(resolve => child.once('close',(code,signal)=>resolve({code,signal})));
    children.push({child,closed});
    if (role === 'parent') {
      parentStarts++;
      parent = child;
    } else {
      guardStarts++;
      guardian = child;
    }
    return child;
  }
  const host = {
    crypto, fs:{readFileSync(file){
      if (file === base.registry + '/state/active.json') {
        activeReads++;
        return Buffer.from(JSON.stringify({protocol:'DSG_PI_SERIAL_V1',milestone:'BKL-051',
          operation:OP,reservation:TOKEN}));
      }
      if (file === base.registry + '/state/'+TOKEN+'-released.json') {
        releaseReads++;
        return Buffer.from(JSON.stringify({milestone:'BKL-051',operation:OP,reservation:TOKEN,
          parentExitCode:0}));
      }
      assert(base.staticBytes.has(file), 'unexpected path outside pinned fixture');
      return base.staticBytes.get(file);
    }},
    cp:{spawn(_exe,args){
      assert(args.includes('--guardian') && args.includes('--identity-v2'));
      assert.equal(guardStarts,0);
      return launch('guardian');
    }},
    require(name){
      assert(['node:path','node:vm'].includes(name));
      return base.localRequire(name);
    }
  };
  const entry = new base.OwnedCommonAdmission(host,OP);
  return {
    entry, parent:()=>parent, guardian:()=>guardian,
    counts:()=>({guardStarts,parentStarts,activeReads,releaseReads}),
    close:child=>children.find(row=>row.child===child).closed,
    start(){
      return entry.start(protocol,()=>launch('parent'),child=>assert.strictEqual(parent,child));
    },
    async dispose(){
      for(const {child} of children) if(!child.stdin.destroyed) child.stdin.end();
      let timer;
      try {
        await Promise.race([Promise.all(children.map(row=>row.closed)),new Promise((_,reject)=>{
          timer=setTimeout(()=>reject(new Error('Fixture shutdown timed out')),8000);
        })]);
      } finally {clearTimeout(timer);}
    }
  };
}
async function rejected(scenario, error, expectedParent) {
  const f = fixture(scenario);
  try {
    await assert.rejects(f.start(),error);
    const c=f.counts();
    assert.deepEqual(c,{guardStarts:1,parentStarts:expectedParent,activeReads:0,releaseReads:0});
    assert.strictEqual(f.entry.guardian.child,f.guardian());
    assert.strictEqual(f.entry.parent?.child ?? null,f.parent() ?? null);
    assert.equal(f.entry.failed,true);
    assert.equal(f.entry.reservation,null);
    if (scenario==='beforeReady') assert.deepEqual(await f.close(f.guardian()),{code:37,signal:null});
    return {scenario,...c,originalReferencesRetained:true};
  } finally {await f.dispose();}
}
async function boundScenario(scenario) {
  const f=fixture(scenario);
  try {
    const result=await f.start();
    assert.strictEqual(result.child,f.parent());
    assert.equal(result.identity.pid,f.parent().pid);
    assert.equal(result.identity.callerPid,process.pid);
    assert.equal(result.identity.creationFiletime,'123456789');
    assert.strictEqual(f.entry.guardian.child,f.guardian());
    if (scenario === 'guardianLost') {
      f.guardian().stdin.write(JSON.stringify({command:'FIXTURE_DROP'})+'\n');
      assert.deepEqual(await f.close(f.guardian()),{code:37,signal:null});
      assert.throws(()=>f.entry.requireLiveGuardian(),/UNEXPECTED_GUARDIAN_EXIT/);
      assert.equal(f.entry.releaseAttempted,false);
      assert.deepEqual(f.counts(),{guardStarts:1,parentStarts:1,activeReads:1,releaseReads:0});
      return {scenario,...f.counts(),exitObserved:true,failedClosed:true};
    }
    const parent=f.parent();
    const transport={child:parent,streams:[parent.stdin,parent.stdout,parent.stderr],
      pending:null,failed:false,closed:null,custody(){assert.strictEqual(this.child,parent);},
      lastResponse:{protocol:'DSG_CAL_API_PARENT_RESPONSE_V1',scope:{operationRef:OP},
        command:'exit',parentExit0Eligible:true,scientificAcceptance:false,
        result:{state:'COMPLETED_FILES_RELEASED',normalParentZeroEligible:true}}};
    f.entry.attachTransport(transport);
    parent.stdin.end();
    transport.closed=await f.close(parent);
    assert.deepEqual(transport.closed,{code:0,signal:null});
    const released=await f.entry.release();
    assert.equal(released.status,'LEASE_RELEASED');
    assert.deepEqual(f.counts(),{guardStarts:1,parentStarts:1,activeReads:2,releaseReads:1});
    assert.deepEqual(await f.close(f.guardian()),{code:0,signal:null});
    return {scenario,...f.counts(),sameChildAndPid:true,parentExit:0,guardianExit:0,
      simulatedReceiptVerified:true};
  } finally {await f.dispose();}
}
async function main(){
  const cases=[
    await rejected('beforeReady',/GUARDIAN_EXIT/,0),
    await rejected('wrongPid',/ORIGINAL_IDENTITY_FRAME_INVALID/,1),
    await rejected('wrongAck',/ORIGINAL_BIND_MISMATCH/,1),
    await boundScenario('guardianLost'),
    await boundScenario('success')
  ];
  console.log(JSON.stringify({schema:'BKL046_R4_OWNER_REAL_NODE_CHILDREN_V734',
    runtime:process.version,baseHarnessSha256:seedPin,cases,
    actualWitnessProcesses:cases.reduce((n,r)=>n+r.guardStarts+r.parentStarts,0),
    creationTimeFixture:true,authoritativeRegistryAccesses:0,admissionRequested:false,
    pixInsightStarted:false,scientificClosures:0},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});