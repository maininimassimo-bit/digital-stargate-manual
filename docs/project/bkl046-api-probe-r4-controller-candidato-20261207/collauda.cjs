'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const vm = require('node:vm');
const cp = require('node:child_process');
const root = 'O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/vm-dsg-shared-candidata-python-r17-20261207';
const common = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const packagePin = '8b9860d539c3c77a2e7402dcf3a829720e5410c533389107ee1c73cb2931764d';
const coordPin = 'd09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335';
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const descriptors = [
  ['8cafd774c62849b2f9c3193f1f82c98b','a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471'],
  ['82b3a29786968f86f95bbc2a6305ea30','6f384f21cca02d8c41455662f919c28c8eb7e6f79867ce084a8003cfc5a5e9fd'],
];

const packageSource = fs.readFileSync(root + '/probe_root_package_r4.cjs');
assert.equal(digest(packageSource), packagePin);
const packageBox = {exports:{}};
vm.runInThisContext('(function(module,require){' + packageSource.toString('utf8') + '\n})')
  (packageBox, name => { assert.equal(name,'node:vm'); return vm; });
const { FrozenProbePackage } = packageBox.exports;

const isolatedGuardian = [
  'from pathlib import Path',
  'import hashlib, sys',
  'source = Path(sys.argv[1])',
  'raw = source.read_bytes()',
  'assert hashlib.sha256(raw).hexdigest() == sys.argv[2]',
  'scope = {"__name__":"witness_only"}',
  'exec(compile(raw,str(source),"exec"),scope)',
  'state = Path(sys.argv[3]).resolve()',
  'assert state.name == "state" and state.parent.name.startswith("DSG-custody-")',
  'raise SystemExit(scope["serve"]("BKL-051",sys.argv[4],state))',
].join('\n');

async function bounded(promise, seconds = 12) {
  let timer;
  try {
    return await Promise.race([promise,new Promise((_,reject) => {
      timer=setTimeout(() => reject(Error('Fixture wait deadline')),seconds*1000);
    })]);
  } finally { clearTimeout(timer); }
}

async function test(operation, expected, scratch) {
  const descriptorPath = root + '/candidate-descriptor-' + operation + '.json';
  const descriptorBytes = fs.readFileSync(descriptorPath);
  assert.equal(digest(descriptorBytes),expected);
  const descriptor = JSON.parse(descriptorBytes);
  const descriptorPin = {path:descriptorPath, sha256:expected, byteLength:descriptorBytes.length};
  const python = descriptor.invocation.executable;
  const state = path.join(scratch,'state');
  const virtual = new Map();
  const allowed = new Set([descriptorPath,...descriptor.rows.map(row => row.path)]);
  const children = new Map();
  let activeReads = 0;
  let parentDiagnostic = '';
  let signalDiagnostic;
  const diagnostic = new Promise(resolve => { signalDiagnostic = resolve; });

  function memoryWitness(role) {
    const file = root + '/memory-only-test-witness-' + role + '.json';
    const raw = Buffer.from(JSON.stringify({role,decision:'APPROVED',scope:'FULL_API_PROBE_OPERATION',
      subjectSha256:expected,nativeStarted:false}));
    virtual.set(file,raw);
    return {path:file,sha256:digest(raw),byteLength:raw.length};
  }

  function startChild(role, args, settings) {
    assert(!children.has(role));
    const child = cp.spawn(python,args,settings);
    children.set(role,{child,close:new Promise(resolve => child.once('close', (code,signal) => resolve({code,signal})))});
    child.stderr?.on('data',data => {
      if(role !== 'parent') return;
      parentDiagnostic+=data.toString();
      if(parentDiagnostic.includes('API_PROBE_RUNTIME_PREPARE_REQUIRED')) signalDiagnostic();
    });
    return child;
  }

  const host = {
    fs:{readFileSync(filename) {
      if (virtual.has(filename)) return virtual.get(filename);
      if (filename === common + '/state/active.json') {
        activeReads++;
        return fs.readFileSync(path.join(state,'active.json'));
      }
      assert(allowed.has(filename), 'Read outside fixture static scope: ' + filename);
      return fs.readFileSync(filename);
    }},
    crypto,
    require(name) {
      if (name === 'node:child_process') return {spawn(executable,args,settings) {
        assert.equal(executable,python);
        assert.equal(args.length,5);
        assert.deepEqual(args.slice(0,4),['-I','-S','-B','-c']);
        assert.equal(digest(Buffer.from(args[4])),descriptor.storageCode.sha256);
        return startChild('storage',args,settings);
      }};
      assert(['node:vm','node:path','node:crypto','node:fs','node:readline'].includes(name));
      return require(name);
    },
    cp:{spawn(executable,args,settings) {
      assert.equal(executable,python);
      if (args.at(-2) === '--guardian') {
        assert.deepEqual(args.slice(5),[common+'/coordinator.py',coordPin,'--milestone','BKL-051',
          '--operation',operation,'--guardian','--identity-v2']);
        return startChild('guardian',['-I','-S','-B','-c',isolatedGuardian,common+'/coordinator.py',
          coordPin,state,operation],settings);
      }
      assert.deepEqual(args,descriptor.invocation.argv);
      return startChild('parent',args,settings);
    }},
  };

  function load() {
    return new FrozenProbePackage(host,descriptorPin,
      {ARB:memoryWitness('ARB'),RQ:memoryWitness('RQ')}).loadRoot();
  }

  try {
    const beforeAdmission = load();
    await assert.rejects(() => beforeAdmission.send('start'), /ORIGINAL_BOUND_PARENT_REQUIRED/);
    assert.equal(children.size,0);

    const rootOwner = load();
    const status = await bounded(rootOwner.admitOnce(), 45);
    assert.equal(status.command,'status');
    assert.equal(status.result.prepareAttempted,false);
    assert.equal(status.result.state,'AWAIT_ORIGINAL_PREPARATION');
    assert.equal(status.scientificAcceptance,false);
    assert.deepEqual([...children.keys()],['storage','guardian','parent']);
    assert.equal(rootOwner.channel.child,children.get('parent').child);
    assert.equal(activeReads,1);

    const refused = await rootOwner.send('start',null,{timeoutMilliseconds:4500});
    assert.equal(refused.status,'WAIT_SAME_ORIGINAL_RESPONSE');
    await bounded(diagnostic);
    const retention = parentDiagnostic.split('\n').filter(Boolean).map(line => JSON.parse(line))
      .find(row => row.event === 'COMPLETE_HEADER_PARENT_RETAINED_NO_RETRY_NO_CHILD_SIGNALS');
    assert(retention);
    assert.equal(retention.details.error,'API_PROBE_RUNTIME_PREPARE_REQUIRED');
    assert.equal(retention.details.ordinaryReleaseAuthorized,false);
    assert.equal(retention.scientificAcceptance,false);
    assert.equal(rootOwner.channel.lastPending.command,'start');
    assert.equal(rootOwner.channel.lastPending.response,null);
    assert.equal(rootOwner.channel.child.exitCode,null);
    assert(fs.existsSync(path.join(state,'active.json')));
    assert(!fs.readdirSync(state).some(name => name.endsWith('-released.json')));
    assert.equal(activeReads,1);
    return {descriptorSha256:expected, noChildBeforeAdmission:true, actualStorageCustody:true,
      boundOriginalStatus:true, missingPrepareRejectedByParent:true, parentHeldOnRejection:true,
      scratchReservationHeld:true, canonicalRegistryAccesses:0, pixInsightStarted:false};
  } catch (error) {
    if(parentDiagnostic) console.error(parentDiagnostic);
    throw error;
  } finally {
    for(const [role,{child}] of [...children].reverse()) {
      if(child.exitCode!==null || child.signalCode!==null) continue;
      if(role==='parent') child.kill();
      else child.stdin.end();
    }
    await bounded(Promise.all([...children.values()].map(item => item.close)));
  }
}

async function main() {
  const results=[];
  for(const [operation,pin] of descriptors) {
    const scratch=fs.mkdtempSync(path.join(__dirname,'DSG-custody-'));
    results.push(await test(operation,pin,scratch));
    fs.rmSync(scratch,{recursive:true});
  }
  console.log(JSON.stringify({schema:'BKL046_API_PROBE_R4_ORIGINAL_ROOT_START_REFUSAL_V1',
    results, reviewWitnessesInMemoryOnly:true, admissionInScratchOnly:true},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});