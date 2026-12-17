'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawn,execFileSync}=require('node:child_process');
const {once}=require('node:events');
const {compileFunction}=require('node:vm');
const {claims}=require('./enrollment_claim.cjs');
const {bridge}=require('./admission_bridge.cjs');

async function main() {
  const [python,adapter,coordinator,helpers,witness,out]=process.argv.slice(2);
  const raw=fs.readFileSync(adapter);
  assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),
    '2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2');
  const needle="const ENTRY='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py';";
  const code=raw.toString('utf8');
  assert(code.includes(needle));
  const module={exports:{}};
  const shim=path.join(__dirname,'guard_replica.py');
  compileFunction(code.replace(needle,'const ENTRY='+JSON.stringify(shim)+';'),
    ['require','module'])(require,module);
  const {startOriginal}=module.exports;
  const state=path.join(out,'state-replica');
  process.env.DSG_IGAPS_TEST_COORD=coordinator;
  process.env.DSG_IGAPS_TEST_STATE=state;
  const directory=path.join(out,'claims');
  fs.mkdirSync(directory);
  const consume=claims(directory);
  const request={operation:'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001',
    requestId:'10000000-1000-4000-9000-000000000001',subjectSha256:'a'.repeat(64),
    deploymentSha256:'b'.repeat(64),enrollmentSha256:'c'.repeat(64),
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    inputManifestSha256:'cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9'};
  assert.equal(consume(request),true);
  assert.equal(consume({...request,enrollmentSha256:'f'.repeat(64)}),false);
  const retry=execFileSync(process.execPath,['-e',
    'const f=require(process.argv[1]);process.stdout.write(String(f.claims(process.argv[2])(JSON.parse(process.argv[3]))));',
    path.join(__dirname,'enrollment_claim.cjs'),directory,JSON.stringify(request)],
    {encoding:'utf8',windowsHide:true});
  assert.equal(retry,'false');
  let held, created, starts=0;
  const launched=bridge({python,startOriginal,
    start() {
      starts++;
      created=spawn(process.execPath,[path.join(__dirname,'original_witness.cjs'),
          python,path.join(__dirname,'process_birth.py')],
        {windowsHide:true,stdio:['pipe','pipe','pipe','pipe']});
      created.stderr.resume();
      return created;
    },
    readRegistry(ack) {
      const args=['-I','-B','-S',path.join(__dirname,'registry_probe.py'),coordinator,helpers,witness,
        state,JSON.stringify(ack),JSON.stringify(request)];
      return JSON.parse(execFileSync(python,args,{windowsHide:true,encoding:'utf8'}));
    },
    onOwned(owned) {held=owned;}
  });
  let admission;
  try {
    admission=await launched(request);
  } catch (error) {
    if (created?.stdin.writable) created.stdin.end();
    throw error;
  }
  assert.equal(admission.status,'ADMITTED');
  assert.equal(starts,1);
  assert.match(admission.bindingSha256,/^[a-f0-9]{64}$/);
  await assert.rejects(launched(request),/IGAPS_R4_REQUEST_USED/);
  await assert.rejects(held.release(),/ORIGINAL_NOT_INTACT_AND_SUCCESSFULLY_EXITED/);
  let deniedStarts=0;
  const contended=bridge({python,startOriginal,start(){deniedStarts++;throw Error('UNEXPECTED_CHILD');},
    readRegistry(){throw Error('UNEXPECTED_READBACK');},onOwned(){throw Error('UNEXPECTED_OWNED');}});
  await assert.rejects(contended({...request,requestId:'10000000-1000-4000-9000-000000000002'}),
    /HOST_BUSY_OR_LOCK_UNAVAILABLE|GUARDIAN_EXIT/);
  assert.equal(deniedStarts,0);
  const done=once(held.child,'exit');
  held.child.stdin.end();
  assert.deepEqual(await done,[0,null]);
  assert.equal((await held.release()).status,'LEASE_RELEASED');
  assert.equal(fs.existsSync(path.join(state,'active.json')),false);
  assert.equal(fs.existsSync(path.join(state,admission.reservation+'-released.json')),true);
  fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify({
    oneNativeWitnessParent:starts,realReplicaR4Admission:true,replicaR4ReleaseAfterOriginalExit:true,
    contentionPreventedStart:deniedStarts===0,persistentRepeatRefused:true,
    earlyReleaseRefused:true,scopedBindingVerified:true,canonicalRegistryUsed:false,pixInsightStarted:false
  },null,2)+'\n',{flag:'wx'});
}
main().catch(error=>{console.error(error);process.exitCode=1;});
