'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {spawn,execFileSync}=require('node:child_process');
const {once}=require('node:events');
const {compileFunction}=require('node:vm');
const {run}=require('./launcher.cjs');
const fixture=require('./mock-authority.cjs');

async function main() {
  const [mode,python,adapter,coord,helpers,witness,postReport,out]=process.argv.slice(2);
  const state=path.join(out,'state-replica');
  process.env.DSG_IGAPS_TEST_COORD=coord;
  process.env.DSG_IGAPS_TEST_STATE=state;
  const claimsRoot=path.join(out,'claims'),ticketRoot=path.join(out,'ticket');
  for (const directory of [claimsRoot,ticketRoot]) fs.mkdirSync(directory);
  const source=fs.readFileSync(adapter);
  assert.equal(fixture.hash(source),'2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2');
  const target="const ENTRY='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py';";
  const code=source.toString('utf8');
  assert(code.includes(target));
  const module={exports:{}};
  compileFunction(code.replace(target,'const ENTRY='+JSON.stringify(path.join(__dirname,'guard_replica.py'))+';'),
    ['require','module'])(require,module);
  const {startOriginal}=module.exports;
  let child, retained, recorded, evidence;
  const events=[];
  const numeric=JSON.parse(fs.readFileSync(postReport)).valid;
  const signed=fixture.good;
  const authorization=mode==='authority'?{...signed,pins:{...signed.pins,trust:'0'.repeat(64)}}:signed;
  const result=run({authorization,claimsRoot,ticketRoot,python,startOriginal,clock:()=>fixture.now,
    startScientificParent() {
      events.push('ORIGINAL_START');
      child=spawn(process.execPath,[path.join(__dirname,'original_witness.cjs'),python,
          path.join(__dirname,'process_birth.py')],
        {windowsHide:true,stdio:['pipe','pipe','pipe','pipe']});
      child.stderr.resume();
      return child;
    },
    readRegistry(ack) {
      events.push('REGISTRY_CHECK');
      const binding=fixture.context.config.binding;
      recorded=JSON.parse(execFileSync(python,['-I','-B','-S',path.join(__dirname,'registry_probe.py'),
          coord,helpers,witness,state,JSON.stringify(ack),JSON.stringify(binding)],
        {encoding:'utf8',windowsHide:true}));
      return recorded;
    },
    async observeNative(grant,owned) {
      events.push('OBSERVE_ORIGINAL');
      assert.equal(owned.child,child);
      assert.equal(recorded.reservation,grant.reservation);
      return {root:signed.expected.root,kit:signed.expected.kit,config:{binding:{
        ...fixture.context.config.binding,operation:grant.operation,requestId:grant.requestId,
        reservation:grant.reservation,subjectSha256:grant.subjectSha256,
        admissionBindingSha256:grant.bindingSha256
      }}};
    },
    async verifyPostExit({ticket,owned}) {
      events.push('POSTEXIT');
      const raw=fs.readFileSync(path.join(ticketRoot,'ticket.json'));
      assert.equal(fixture.hash(raw),ticket.ticketSha256);
      assert.equal(JSON.parse(raw).body.launchContext.config.binding.reservation,recorded.reservation);
      assert.equal(owned.child.exitCode,null);
      evidence={requestId:ticket.requestId,reservation:ticket.reservation,
        originalParent:{pid:owned.identity.pid,creationFiletime:owned.identity.creationFiletime},
        failurePresent:mode==='terminal',authenticatedNativeExit:true,numeric};
      return evidence;
    },
    async publishArchive({terminal}) {
      events.push('ARCHIVE');
      const receipt={requestId:terminal.requestId,reservation:terminal.reservation,
        archiveSha256:terminal.numeric.archiveSha256,readbackVerified:mode!=='archive'};
      const raw=fixture.raw(receipt);
      const file=path.join(out,'archive-readback-simulated.json');
      fs.writeFileSync(file,raw,{flag:'wx'});
      assert(fs.readFileSync(file).equals(raw));
      return receipt;
    },
    async finishOriginal(owned) {
      events.push('FINISH_ORIGINAL');
      const completion=once(owned.child,'exit');
      owned.child.stdin.end();
      assert.deepEqual(await completion,[0,null]);
    },
    async onRetained(value) {
      assert.equal(value.owned.child,child);
      events.push('RETAINED');
      retained=value;
    }
  });
  if (mode==='positive') {
    const final=await result;
    assert(final.released&&!fs.existsSync(path.join(state,'active.json')));
    assert(fs.existsSync(path.join(state,final.reservation+'-released.json')));
    assert.deepEqual(events,['ORIGINAL_START','REGISTRY_CHECK','OBSERVE_ORIGINAL','POSTEXIT','ARCHIVE','FINISH_ORIGINAL']);
  } else {
    await assert.rejects(result,new RegExp({authority:'IGAPS_AUTHORITY_PIN:trust',
      terminal:'IGAPS_LAUNCH_POSTEXIT',archive:'IGAPS_LAUNCH_ARCHIVE_READBACK'}[mode]));
    if (mode==='authority') {
      assert.deepEqual(events,[]);
      assert(!fs.existsSync(state));
    } else {
      assert(retained&&fs.existsSync(path.join(state,'active.json')));
      assert(!fs.existsSync(path.join(state,recorded.reservation+'-released.json')));
      assert.equal(child.exitCode,null);
      const stopped=once(child,'exit');
      child.stdin.end(); // only the isolated test witness
      await stopped;
      assert(events.includes('RETAINED')&&!events.includes('FINISH_ORIGINAL'));
    }
  }
  fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify({
    case:mode,events,fixtureNativeExitAndArchive:true,realReplicaCoordinator:mode!=='authority',
    releaseRecorded:mode==='positive',canonicalRegistryUsed:false,nativeExecution:false
  },null,2)+'\n',{flag:'wx'});
  // Ends the isolated fixture operator after checking retained state. No release command on failure.
  if (mode==='terminal'||mode==='archive') process.exit(0);
}
main().catch(error=>{console.error(error);process.exit(1);});
