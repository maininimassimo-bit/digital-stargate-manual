'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {compileFunction}=require('node:vm');
const readline=require('node:readline');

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
compileFunction(source.toString().replace(from,'const ENTRY='+JSON.stringify(path.join(__dirname,'guard_replica.py'))+';'),
 ['require','module'])(require,slot);
const {startOriginal}=slot.exports;
process.env.DSG_IGAPS_TEST_COORD=coord;
process.env.DSG_IGAPS_TEST_STATE=replica;

async function main(){
  let readyChild;
  const owned=await startOriginal({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',
    python,milestone:'BKL-046',operation,start(){
      const helper=path.join(__dirname,'verify_parent_action.cjs');
      readyChild=spawn(python,['-I','-B','-S',path.join(__dirname,'parent_fixture.py'),root,
        fs.realpathSync.native(process.execPath),trustFile,coord,helpers,lease,replica,
        sha(fs.readFileSync(process.execPath)),sha(fs.readFileSync(helper)),sha(trust)],{
          windowsHide:true,stdio:['pipe','pipe','pipe','pipe']});
      return readyChild;
    }});
  assert.equal(owned.child,readyChild);
  let stderr='';
  owned.child.stderr.on('data',c=>{stderr=(stderr+c.toString()).slice(-12000);});
  const done=once(owned.child,'close');
  const active=fs.readFileSync(path.join(replica,'active.json'));
  const record=JSON.parse(active);
  const reservation=record.reservation;
  const original=fs.readFileSync(path.join(replica,reservation+'-original.json'));
  const b={requestId,reservation,subjectSha256,operation,admissionBindingSha256:'b'.repeat(64),
    inputManifestSha256:'cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9',
    commonR4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    originalParent:{pid:owned.identity.pid,creationFiletime:owned.identity.creationFiletime},
    operatorPid:process.pid,guardianPid:record.coordinatorPid,activeSha256:sha(active),
    originalSha256:sha(original),inventorySha256:'c'.repeat(64)};
  const replies=readline.createInterface({input:owned.child.stdout})[Symbol.asyncIterator]();
  let serial=0;
  async function call(action,data={},key=authority.privateKey){
    const body=raw({schema:'BKL046_IGAPS_PARENT_ACTION_V1',channelNonce:nonce,seq:++serial,action,
      requestId,reservation,subjectSha256,data});
    const packet=JSON.stringify({bodyBase64:body.toString('base64'),
      signature:crypto.sign(null,body,key).toString('base64')});
    owned.child.stdin.write(packet+'\n');
    const reply=await replies.next();
    if(reply.done)return null;
    const actual=JSON.parse(reply.value);
    assert.equal(actual.seq,serial);
    return actual;
  }
  assert.equal((await call('OPEN',b)).status,'OPEN');
  if(mode==='sequence'||mode==='signature'){
    const reply=await call(mode==='sequence'?'SELECT':'START',{},
      mode==='signature'?foreign.privateKey:authority.privateKey);
    assert.equal(reply,null);
    assert.deepEqual(await done,[1,null]);
    const label=mode==='sequence'?'IGAPS_PARENT_ACTION_ORDER':'IGAPS_PARENT_UNAUTHENTICATED_ACTION';
    assert.match(stderr,new RegExp(label));
    assert(fs.existsSync(path.join(replica,'active.json'))&&!fs.existsSync(path.join(run,'witness.txt')));
    fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify({mode,refused:label,witnessStarted:false,
      replicaLeaseRetained:true,actualPixInsightStarted:false}),{flag:'wx'});
    process.exit(0); // Ends the fixture operator. No RELEASE on this branch.
  }
  assert.equal((await call('START')).status,'STARTED');
  // Let the test window settle before sending the one SELECT attempt.
  await new Promise(resolve=>setTimeout(resolve,2200));
  const selection=await call('SELECT',{title:'BKL046 IGAPS parent channel fixture'});
  assert(selection,stderr);
  const {original:window,selector}=selection.value;
  const script=path.join(run,'native.js');
  const scriptBytes=Buffer.from('// test witness only records this inert command\n');
  const ticket=Buffer.from('fixture deployment ticket');
  fs.writeFileSync(script,scriptBytes,{flag:'wx'});
  fs.writeFileSync(path.join(run,'ticket.json'),ticket,{flag:'wx'});
  const intent=raw({schema:'BKL046_IGAPS_ONE_DISPATCH_V1',requestId,reservation,subjectSha256,
    admissionBindingSha256:b.admissionBindingSha256,ticketSha256:sha(ticket),scriptPath:script,
    scriptSha256:sha(scriptBytes),original:window});
  fs.writeFileSync(path.join(run,'dispatch-claim.json'),intent,{flag:'wx'});
  const pushed=await call('DISPATCH',{intentBase64:intent.toString('base64'),intentSha256:sha(intent),selector});
  assert(pushed,stderr);
  assert.equal(pushed.value.intentSha256,sha(intent));
  const seal=raw({schema:'BKL046_IGAPS_NUMERICAL_SEAL_V1',bindingSha256:'d'.repeat(64),
    manifestSha256:b.inventorySha256,images:2660});
  fs.writeFileSync(path.join(run,'numerical-seal.json'),seal,{flag:'wx'});
  await new Promise(resolve=>setTimeout(resolve,150));
  const terminal=await call('TERMINAL',{context:{requestId,reservation,subjectSha256,
    admissionBindingSha256:b.admissionBindingSha256,process:window,sealSha256:sha(seal),
    storageBindingSha256:'d'.repeat(64),inventorySha256:b.inventorySha256}});
  assert(terminal,stderr);
  assert.equal(terminal.status,'NATIVE_EXITED');
  assert(terminal.value.exit.sameHandle);
  assert.equal(sha(fs.readFileSync(path.join(run,'frame.bmp'))),terminal.value.exit.captureSha256);
  const finish=await call('FINISH',{requestId,reservation,readbackVerified:mode!=='archive',
    archiveSha256:'e'.repeat(64),receiptSha256:'f'.repeat(64)});
  if (mode==='archive') {
    assert.equal(finish,null);
    assert.deepEqual(await done,[1,null]);
    assert.match(stderr,/IGAPS_PARENT_FINISH_ARCHIVE/);
    assert(fs.existsSync(path.join(replica,'active.json')));
    assert(!fs.existsSync(path.join(replica,reservation+'-released.json')));
    fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify({mode,refused:'IGAPS_PARENT_FINISH_ARCHIVE',
      sameWitnessHandle:true,replicaLeaseRetained:true,pixInsightStarted:false}),{flag:'wx'});
    process.exit(0);
  }
  assert.equal(finish.status,'FINISHED');
  assert.deepEqual(await done,[0,null]);
  assert.equal((await owned.release()).status,'LEASE_RELEASED');
  assert(!fs.existsSync(path.join(replica,'active.json')));
  fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify({
    mode,realR4ReplicaAndOriginalParent:true,realInteractiveEndpoint:true,authenticatedCommands:serial,
    sameWitnessHandle:true,archiveReceiptSimulated:true,pixInsightStarted:false,canonicalRegistryUsed:false
  }),{flag:'wx'});
}
main().catch(error=>{console.error(error);process.exit(1);});
