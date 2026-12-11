'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const work = 'O:/dsg-shared-runtime-v3';
const { spawn } = require('node:child_process');

const candidate = 'O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/vm-dsg-shared-candidata-python-r17-20261207';
const python = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const common = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const controller = 'O:/dsg-shared-runtime-v3/calibration-pair-operation-design-20261115-r3/controller';
const code = common + '/coordinator.py';
const codePin = 'd09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335';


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

function loadCandidate(file, data) {
  const box = {exports:{}};
  const source = pinned(file, data);
  vm.runInThisContext('(function(module,require){' + source.toString('utf8') + '\n})')
    (box, name => {assert.equal(name, 'node:vm'); return vm;});
  return box.exports;
}

function pinned(file, data) {
  const row = data.rows.find(item => item.path === file);
  assert(row, file);
  return exact(file, row.sha256);
}

async function prepareChild(custody, child, data, folder, state) {
  const {OriginalParentChannel} = loadCandidate(data.modules.channel, data);
  const parser = loadCandidate(data.modules.parser, data).makeParser(file => pinned(file, data), crypto);
  const channel = new OriginalParentChannel(child, data.scope, parser);
  custody.attachTransport(channel);
  const status = await bounded(channel.request('status'));
  assert.equal(status.result.state, 'AWAIT_ORIGINAL_PREPARATION');
  const firstObservation = await channel.request('prepare', null, {timeoutMilliseconds: 1});
  assert.equal(firstObservation.status, 'WAIT_SAME_ORIGINAL_RESPONSE');
  let prepared = firstObservation;
  const deadline = Date.now() + 600000;
  while (prepared.status === 'WAIT_SAME_ORIGINAL_RESPONSE' && Date.now() < deadline) {
    prepared = await channel.waitResponse({timeoutMilliseconds: 10000});
  }
  assert.notEqual(prepared.status, 'WAIT_SAME_ORIGINAL_RESPONSE', 'Original prepare exceeded the fixture deadline');
  assert.equal(prepared.command, 'prepare');
  assert.equal(prepared.sequence, 2);
  assert.equal(prepared.result.state, 'PREPARED');
  assert.equal(prepared.result.prepareAttempted, true);
  assert.equal(prepared.result.startAttempted, false);
  assert.equal(prepared.parentExit0Eligible, false);
  assert.equal(prepared.scientificAcceptance, false);
  assert.equal(channel.commands.length, 2);
  assert.equal(channel.frames.length, 2);

  const root = path.join(folder, 'native-api-probe-operations', data.scope.operationRef);
  const files = fs.readdirSync(root);
  const index = JSON.parse(fs.readFileSync(path.join(root, 'external-source-index.json')));
  const allowed = ['coordinator.py','original-parent-adapter.cjs','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md'];
  assert.equal(index.length, 8);
  const reservation = custody.coordinationRecord.reservation;
  const leaseNames = new Set(['active.json', reservation + '-acquired.json', reservation + '-original.json']);
  for (const [i, row] of index.entries()) {
    const leaf = path.basename(row.path);
    if (i < 5) {
      assert(allowed.includes(leaf));
      assert.equal(path.resolve(row.path), path.resolve(common, leaf));
      const name = 'external-source-' + String(i).padStart(4,'0') + '.bin';
      assert.equal(hash(fs.readFileSync(path.join(root, name))), row.sha256);
      assert.equal(hash(staticFiles.get(common + '/' + leaf)), row.sha256);
    } else {
      assert(leaseNames.delete(leaf));
      assert.equal(path.resolve(row.path), path.resolve(state, leaf));
      const original = fs.readFileSync(path.join(state, leaf));
      assert.equal(original.length, row.byteLength);
      assert.equal(hash(original), row.sha256);
      assert.deepEqual(fs.readFileSync(path.join(root, 'own-binding-' + leaf)), original);
      assert.throws(() => {
        const handle = fs.openSync(path.join(state, leaf), 'r+');
        fs.closeSync(handle);
      }, error => ['EBUSY','EACCES','EPERM'].includes(error.code));
    }
  }
  assert.equal(leaseNames.size, 0);
  assert.throws(() => {
    const handle = fs.openSync(path.join(root, 'entry.js'), 'r+');
    fs.closeSync(handle);
  }, error => ['EBUSY','EACCES','EPERM'].includes(error.code));
  assert(files.includes('event-000001.json'));
  assert.equal(JSON.parse(fs.readFileSync(path.join(root,'event-000001.json'))).event, 'prepared');
  assert(!fs.existsSync(path.join(state, reservation+'-released.json')));
  assert.equal(channel.child,child);
  return {descriptorScope: data.scope.operationRef, sameOriginalParent:true, samePrepareObservedAfterTimeout:true,
    filesPrepared:files.length, staticCoordinatorSourcesVerified:5, scratchLeaseFilesVerified:3,
    scratchWriteConflictsChecked:4, scratchReservationRetained:true, nativeStartSent:false,
    parentExit0Eligible:false, scientificAcceptance:false, canonicalRegistryAccesses:0};
}
async function test(operation, expected) {
  const descriptor = candidate+'/candidate-descriptor-'+operation+'.json';
  const descriptorData=JSON.parse(exact(descriptor,expected));
  assert.equal(descriptorData.invocation.argv.length, 9);
  const argv = descriptorData.invocation.argv;
  assert.deepEqual(argv.slice(0,4), ['-I','-S','-B','-c']);
  assert.equal(hash(argv[4]), JSON.parse(pinned(argv[7],descriptorData)).entrySha256);
  const folder=fs.mkdtempSync(path.join(work,'DSG-custody-'));
  assert.equal(path.dirname(fs.realpathSync(folder)),fs.realpathSync(work));
  fs.mkdirSync(path.join(folder,'native-api-probe-operations'));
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
    child.stderr.on('data',buf=>{
      item.errors+=buf.toString();
      if (process.env.DSG_FIXTURE_DIAGNOSTICS === '1') process.stderr.write(buf);
    });
    children.push(item);
    return child;
  }
  const custody=new OwnedCommonAdmission(host,operation);
  try {
    const reservation=await bounded(custody.start('DSG_PARENT_IDENTITY_FD3_V2',()=>launch(
      [path.join(__dirname,'padre-prova.py'),folder,...argv.slice(4)],
      {windowsHide:true,stdio:['pipe','pipe','pipe','pipe'],env:{...process.env,DSG_FIXTURE_ENTRY_SHA256:hash(argv[4])}})));
    const result = await prepareChild(custody, reservation.child, descriptorData, folder, state);
    assert.equal(canonicalReads,0);
    assert.equal(activeReads,1);
    return result;
  } catch(error) {
    for(const child of children) if(child.errors) console.error(child.errors);
    throw error;
  } finally {
    for(const [index,{child}] of children.entries()) {
      if(child.exitCode!==null || child.signalCode!==null) continue;
      if(index===0) child.stdin.end();
      else child.kill();
    }
    await bounded(Promise.all(children.map(x=>x.closed)));
    const safe=path.resolve(folder);
    assert.equal(path.dirname(safe),path.resolve(work));
    assert(path.basename(safe).startsWith('DSG-custody-'));
    fs.rmSync(safe,{recursive:true});
  }
}

async function main(){
  const results=[];
  const requested = process.argv[2];
  const selected = requested === undefined ? plans : plans.filter(([operation]) => operation === requested);
  assert(selected.length, 'Unknown operation');
  for (const [operation,pin] of selected) results.push(await test(operation,pin));
  console.log(JSON.stringify({schema:'BKL046_API_PROBE_R4_ORIGINAL_PARENT_PREPARE_NTFS_V1',
    coordinatorSha256:codePin,fixtureRoutesForStateAndOutput:true,
    bridgePrepareSent:true,nativeAdmissionRequested:false,pixInsightStarted:false,results},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
