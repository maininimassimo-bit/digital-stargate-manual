'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {compileFunction}=require('node:vm');
const {connect,parentBinding}=require('./parent_operator.cjs');
const {bridge}=require('./admission_bridge.cjs');
const fixtureRoot=process.argv[9];

const [mode,python,adapter,coord,helpers,lease,out]=process.argv.slice(2);
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const raw=x=>Buffer.from(JSON.stringify(x));
const root=path.join(out,'dispatch');
const replica=path.join(out,'state-replica');
const requestId='10000000-1000-4000-9000-000000000001';
const subjectSha256='a'.repeat(64);
const operation='BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001';
const nonce=crypto.randomBytes(16).toString('hex');
const authority=crypto.generateKeyPairSync('ed25519');
const foreign=crypto.generateKeyPairSync('ed25519');
const trust=raw({schema:'BKL046_IGAPS_PARENT_CHANNEL_TRUST_V1',subjectSha256,channelNonce:nonce,
  operatorPublic:authority.publicKey.export({type:'spki',format:'der'}).toString('base64')});
const trustFile=path.join(out,'trust.json');
fs.writeFileSync(trustFile,trust,{flag:'wx'});
fs.mkdirSync(root);
const run=path.join(root,requestId);
fs.mkdirSync(run);
const source=fs.readFileSync(adapter);
assert.equal(sha(source),'2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2');
const from="const ENTRY='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py';";
assert(source.toString().includes(from));
const slot={exports:{}};
compileFunction(source.toString().replace(from,'const ENTRY='+JSON.stringify(path.join(fixtureRoot,'guard_replica.py'))+';'),
 ['require','module'])(require,slot);
const {startOriginal}=slot.exports;
process.env.DSG_IGAPS_TEST_COORD=coord;
process.env.DSG_IGAPS_TEST_STATE=replica;

async function main(){
  let readyChild;
  let owned;
  let records;
  const admission=bridge({python,startOriginal,start(){
      const helper=path.join(fixtureRoot,'verify_parent_action.cjs');
      readyChild=spawn(python,['-I','-B','-S',path.join(fixtureRoot,'parent_fixture.py'),root,
        fs.realpathSync.native(process.execPath),trustFile,coord,helpers,lease,replica,
        sha(fs.readFileSync(process.execPath)),sha(fs.readFileSync(helper)),sha(trust)],{
          windowsHide:true,stdio:['pipe','pipe','pipe','pipe']});
      return readyChild;
    },onOwned(child){owned=child;},async readRegistry(ack){
      const active=fs.readFileSync(path.join(replica,'active.json'));
      const record=JSON.parse(active);
      const original=fs.readFileSync(path.join(replica,record.reservation+'-original.json'));
      records={reservation:record.reservation,activeSha256:sha(active),originalSha256:sha(original),
        operation,commonR4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
        originalParent:{pid:ack.pid,creationFiletime:ack.creationFiletime},
        operatorPid:ack.callerPid,guardianPid:record.coordinatorPid};
      return records;
    }});
  const grant=await admission({requestId,operation,subjectSha256,deploymentSha256:'d'.repeat(64),
    enrollmentSha256:'e'.repeat(64),r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    inputManifestSha256:'cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9'});
  assert.equal(owned.child,readyChild);
  assert.equal(grant.reservation,records.reservation);
  const reservation=grant.reservation;
  let stderr='';
  owned.child.stderr.on('data',c=>{stderr=(stderr+c.toString()).slice(-12000);});
  const done=once(owned.child,'close');
  assert.throws(()=>parentBinding(grant,{...owned,identity:{...owned.identity,creationFiletime:'1'}},'c'.repeat(64)),
    /IGAPS_OPERATOR_ADMISSION_BINDING/);
  const b=parentBinding(grant,owned,'c'.repeat(64));
  const {send}=connect(owned,{...b,nonce,signer:mode==='signature'?foreign.privateKey:authority.privateKey});
  if(mode==='signature'){
    await assert.rejects(send('OPEN',b),/IGAPS_OPERATOR_ORIGINAL_CLOSED/);
    assert.deepEqual(await done,[1,null]);
    assert.match(stderr,/IGAPS_PARENT_UNAUTHENTICATED_ACTION/);
  } else {
    await send('OPEN',b);
    if(mode==='sequence') {
      assert.throws(()=>send('SELECT',{}),/IGAPS_OPERATOR_ACTION_ORDER/);
      assert.throws(()=>send('START',{}),/IGAPS_OPERATOR_ACTION_ORDER/);
      owned.child.stdin.end();
      assert.deepEqual(await done,[1,null]);
    }
  }
  if(mode==='sequence'||mode==='signature'){
    assert(fs.existsSync(path.join(replica,'active.json'))&&!fs.existsSync(path.join(run,'witness.txt')));
    fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify({mode,refused:true,witnessStarted:false,
      replicaLeaseRetained:true,actualPixInsightStarted:false}),{flag:'wx'});
    process.exit(0);
  }
  await send('START',{});
  // Let the test window settle before sending the one SELECT attempt.
  await new Promise(resolve=>setTimeout(resolve,2200));
  const selection=await send('SELECT',{title:'BKL046 IGAPS parent channel fixture'});
  assert(selection,stderr);
  const {original:window,selector}=selection;
  const script=path.join(run,'native.js');
  const scriptBytes=Buffer.from('// test witness only records this inert command\n');
  const ticket=Buffer.from('fixture deployment ticket');
  fs.writeFileSync(script,scriptBytes,{flag:'wx'});
  fs.writeFileSync(path.join(run,'ticket.json'),ticket,{flag:'wx'});
  const intent=raw({schema:'BKL046_IGAPS_ONE_DISPATCH_V1',requestId,reservation,subjectSha256,
    admissionBindingSha256:b.admissionBindingSha256,ticketSha256:sha(ticket),scriptPath:script,
    scriptSha256:sha(scriptBytes),original:window});
  fs.writeFileSync(path.join(run,'dispatch-claim.json'),intent,{flag:'wx'});
  const pushed=await send('DISPATCH',{intentBase64:intent.toString('base64'),intentSha256:sha(intent),selector});
  assert(pushed,stderr);
  assert.equal(pushed.intentSha256,sha(intent));
  const seal=raw({schema:'BKL046_IGAPS_NUMERICAL_SEAL_V1',bindingSha256:'d'.repeat(64),
    manifestSha256:b.inventorySha256,images:2660});
  fs.writeFileSync(path.join(run,'numerical-seal.json'),seal,{flag:'wx'});
  await new Promise(resolve=>setTimeout(resolve,150));
  const terminal=await send('TERMINAL',{context:{requestId,reservation,subjectSha256,
    admissionBindingSha256:b.admissionBindingSha256,process:window,sealSha256:sha(seal),
    storageBindingSha256:'d'.repeat(64),inventorySha256:b.inventorySha256}});
  assert(terminal,stderr);
  assert(terminal.exit.sameHandle);
  assert.equal(sha(fs.readFileSync(path.join(run,'frame.bmp'))),terminal.exit.captureSha256);
  const finish=send('FINISH',{requestId,reservation,readbackVerified:mode!=='archive',
    archiveSha256:'e'.repeat(64),receiptSha256:'f'.repeat(64)});
  if (mode==='archive') {
    await assert.rejects(finish,/IGAPS_OPERATOR_ORIGINAL_CLOSED/);
    assert.deepEqual(await done,[1,null]);
    assert.match(stderr,/IGAPS_PARENT_FINISH_ARCHIVE/);
    assert(fs.existsSync(path.join(replica,'active.json')));
    assert(!fs.existsSync(path.join(replica,reservation+'-released.json')));
    fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify({mode,refused:'IGAPS_PARENT_FINISH_ARCHIVE',
      sameWitnessHandle:true,replicaLeaseRetained:true,pixInsightStarted:false}),{flag:'wx'});
    process.exit(0);
  }
  await finish;
  assert.deepEqual(await done,[0,null]);
  assert.equal((await owned.release()).status,'LEASE_RELEASED');
  assert(!fs.existsSync(path.join(replica,'active.json')));
  fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify({
    mode,realR4ReplicaAndOriginalParent:true,realInteractiveEndpoint:true,authenticatedCommands:6,
    sameWitnessHandle:true,archiveReceiptSimulated:true,pixInsightStarted:false,canonicalRegistryUsed:false
  }),{flag:'wx'});
}
main().catch(error=>{console.error(error);process.exit(1);});
