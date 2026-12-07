'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const readline = require('node:readline');
const { spawn } = require('node:child_process');

const candidate = 'O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/vm-dsg-shared-candidata-python-r17-20261207';
const python = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const common = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const controller = 'O:/dsg-shared-runtime-v3/calibration-pair-operation-design-20261115-r3/controller';
const code = common + '/coordinator.py';
const codePin = 'd09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335';
const ownFile = candidate + '/project/tools/scientific_transients/probe_own_admission.py';
const parent = candidate + '/project/tools/scientific_transients/probe_parent_run.py';
const plans = [
  ['8cafd774c62849b2f9c3193f1f82c98b', 'a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471'],
  ['82b3a29786968f86f95bbc2a6305ea30', '6f384f21cca02d8c41455662f919c28c8eb7e6f79867ce084a8003cfc5a5e9fd'],
];
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
function exact(filename, pin) {
  const raw = fs.readFileSync(filename);
  assert.equal(hash(raw), pin, filename);
  return raw;
}
exact(python,'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
const staticFiles = new Map([
  [controller+'/coordinator-binding.cjs', exact(controller+'/coordinator-binding.cjs','d98d655ee940f163a03e45b417eff6449da60da7cc58027d41f3add8832a5d56')],
  [controller+'/coordinator-trust.json', exact(controller+'/coordinator-trust.json','51feff3531e399660d1e4233a7f08a82419e007d0b1b3aad53654d0d602f4e5e')],
]);
for (const row of JSON.parse(staticFiles.get(controller+'/coordinator-trust.json')).rows) {
  assert(row.path.startsWith(common+'/') && !row.path.includes('/state/'));
  staticFiles.set(row.path,exact(row.path,row.sha256));
}
assert.equal(hash(staticFiles.get(code)),codePin);
const owner = {exports:{}};
const ownerCode = exact(candidate+'/probe_common_owner_r3.cjs','af1407da5a055114e1924130bacc39eb342d358d41e758d06163e781cc85af33');
vm.runInThisContext('(function(module,require){'+ownerCode.toString('utf8')+'\n})')
  (owner,name=>{assert.equal(name,'node:vm');return vm;});
const {OwnedCommonAdmission}=owner.exports;

const isolatedGuardian = [
  'from pathlib import Path',
  'import hashlib,sys',
  'p=Path(sys.argv[1])',
  'data=p.read_bytes()',
  'assert hashlib.sha256(data).hexdigest()==sys.argv[2]',
  'scope={"__name__":"witness_only"}',
  'exec(compile(data,str(p),"exec"),scope)',
  'state=Path(sys.argv[3]).resolve()',
  'assert state.name=="state" and state.parent.name.startswith("DSG-custody-")',
  'raise SystemExit(scope["serve"]("BKL-051",sys.argv[4],state))',
].join('\n');

async function bounded(promise, seconds=35) {
  let timer;
  try {
    return await Promise.race([promise,new Promise((_,reject)=>{
      timer=setTimeout(()=>reject(Error('Fixture deadline')),seconds*1000);
    })]);
  } finally { clearTimeout(timer); }
}

async function test(operation, expected, mode) {
  const descriptor = candidate+'/candidate-descriptor-'+operation+'.json';
  const descriptorData=JSON.parse(exact(descriptor,expected));
  const rowOf = filename => descriptorData.rows.find(row=>row.path===filename);
  const ownPin=rowOf(ownFile).sha256;
  const parentPin=rowOf(parent).sha256;
  exact(ownFile,ownPin);
  exact(parent,parentPin);
  const folder=fs.mkdtempSync(path.join(__dirname,'DSG-custody-'));
  const state=path.join(folder,'state');
  fs.mkdirSync(state);
  const children=[];
  let canonicalReads=0;
  let activeReads=0;
  const host={
    fs:{readFileSync(filename) {
      if(staticFiles.has(filename)) return staticFiles.get(filename);
      if(filename===common+'/state/active.json'){
        activeReads++;
        return fs.readFileSync(path.join(state,'active.json'));
      }
      const m=/^([a-f0-9-]+)-released\.json$/.exec(path.basename(filename));
      if(filename.startsWith(common+'/state/') && m) return fs.readFileSync(path.join(state,m[0]));
      canonicalReads++;
      assert.fail('Unexpected path outside fixture');
    }},
    crypto,
    require(name){assert(['node:path','node:vm'].includes(name));return require(name);},
    cp:{spawn(executable,args,options){
      assert.equal(executable,python);
      assert.deepEqual(args.slice(5),[code,codePin,'--milestone','BKL-051','--operation',operation,'--guardian','--identity-v2']);
      return launch(['-c',isolatedGuardian,code,codePin,state,operation],options);
    }},
  };
  function launch(args, options) {
    const child=spawn(python,['-I','-S','-B',...args],options);
    const item={child,errors:'',closed:new Promise(resolve=>child.once('close',(code,signal)=>resolve({code,signal})))};
    child.stderr.on('data',buf=>{item.errors+=buf.toString()});
    children.push(item);
    return child;
  }
  const custody=new OwnedCommonAdmission(host,operation);
  try {
    const reservation=await bounded(custody.start('DSG_PARENT_IDENTITY_FD3_V2',()=>launch(
      [path.join(__dirname,'testimone.py'),ownFile,ownPin,parent,parentPin,state,descriptor,expected],
      {windowsHide:true,stdio:['pipe','pipe','pipe','pipe']})));
    const child=reservation.child;
    const id=custody.coordinationRecord.reservation;
    const original=path.join(state,id+'-original.json');
    const before=fs.readFileSync(original).toString('utf8');
    const line=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
    async function send(action,extra={}) {
      assert(child.stdin.write(JSON.stringify({action,...extra})+'\n'));
      const response=await bounded(line.next());
      assert.equal(response.done,false);
      return JSON.parse(response.value);
    }
    assert.deepEqual(await send('arm',{reservation:id}),{armed:true});
    const ok={accepted:true,recordReads:3,signatureSizes:[9,9,9],actualProcessBirthExact:true};
    assert.deepEqual(await send('verify'),ok);
    assert.deepEqual(await send('verify'),ok);
    if(mode==='filetime'){
      const changed=before.replace(/("creationFiletime"\s*:\s*)([0-9]+)/,
        (_,prefix,number)=>prefix+(BigInt(number)+1n).toString());
      assert.notEqual(changed,before);
      fs.writeFileSync(original,changed);
      assert.deepEqual(await send('verify'),{accepted:false,
        error:'API_PROBE_OWN_ADMISSION_ACTUAL_PHYSICAL_ORIGINAL_PARENT',sticky:true,firstErrorPreserved:true,recordReads:3});
    } else {
      const current=fs.statSync(original);
      fs.utimesSync(original,current.atime,new Date(current.mtimeMs+3500));
      assert.equal(fs.readFileSync(original).toString('utf8'),before);
      assert.deepEqual(await send('verify'),{accepted:false,
        error:'API_PROBE_OWN_ADMISSION_ORIGINAL_BINDING_BYTES_OR_NINE_METADATA_CHANGED',sticky:true,firstErrorPreserved:true,recordReads:3});
    }
    fs.writeFileSync(original,before);
    assert.deepEqual(await send('verify'),{accepted:false,
      error:'API_PROBE_OWN_ADMISSION_ACTOR_SCOPE_OR_FAILED',sticky:true,firstErrorPreserved:true,recordReads:0});
    child.stdin.end(JSON.stringify({action:'exit',code:37})+'\n');
    const ended=await bounded(custody.parent.closePromise);
    assert.equal(ended.code,37);
    assert(fs.existsSync(path.join(state,'active.json')));
    assert(!fs.existsSync(path.join(state,id+'-released.json')));
    assert.equal(canonicalReads,0);
    assert.equal(activeReads,1);
    return {descriptorSha256:expected,case:mode,positiveVerifiedTwice:true,
      alteredBindingRejected:true,restoredBytesDidNotClearStickyFailure:true,
      noRecordReadOnStickyRefusal:true,scratchReservationRetained:true,
      realWin32ParentIdentity:true,recordMetadataFields:9,canonicalRegistryAccesses:0};
  } catch(error) {
    for(const child of children) if(child.errors) console.error(child.errors);
    throw error;
  } finally {
    for(const {child} of children) if(child.exitCode===null && child.signalCode===null) child.stdin.end();
    await bounded(Promise.all(children.map(x=>x.closed)));
    const safe=path.resolve(folder);
    assert.equal(path.dirname(safe),path.resolve(__dirname));
    assert(path.basename(safe).startsWith('DSG-custody-'));
    fs.rmSync(safe,{recursive:true});
  }
}

async function main(){
  const results=[];
  for(const [operation,pin] of plans) for(const mode of ['filetime','metadata']) results.push(await test(operation,pin,mode));
  console.log(JSON.stringify({schema:'BKL046_API_PROBE_R4_REAL_SCRATCH_ORIGINAL_BINDING_V1',
    coordinatorSha256:codePin,testRedirectedOnlyRecordRoot:true,
    bridgePrepareSent:false,nativeAdmissionRequested:false,pixInsightStarted:false,results},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
