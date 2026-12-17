'use strict';
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const {createHash,generateKeyPairSync,randomBytes,randomUUID} = require('node:crypto');
const {once} = require('node:events');
const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');
const {connect} = require('./parent_operator.cjs');
const {makePostExit} = require('./native_postexit.cjs');
const {createPublisher} = require('./publish_archive.cjs');

const [original, lab, h, hUnc, k, kit, python, coordinator] = process.argv.slice(2);
const sha = raw => createHash('sha256').update(raw).digest('hex');
const node = fs.realpathSync.native(process.execPath);
const entry = path.join(__dirname,'postexit_cli.py');
const runtime = {python,pythonSha256:sha(fs.readFileSync(python)),entry,entrySha256:sha(fs.readFileSync(entry)),
  modules:__dirname,oracle:path.join(kit,'oracolo.json'),manifest:path.join(kit,'manifest-calcolo.json')};
const retainedSeal = JSON.parse(fs.readFileSync(path.join(original,'aperture-seal.json')));
const {operation,inputManifestSha256} = retainedSeal;
const subjectSha256=sha(fs.readFileSync(path.join(__dirname,'launcher-subject.json')));
const window = {pid:5530,creationFiletime:'134400000010000002',sessionId:1,windowId:'0x123'};

function send(child,data) {
  child.stdin.write(JSON.stringify(data)+'\n');
}

async function receive(lines,status) {
  const {value,done}=await lines.next();
  assert(!done,'Replica guardian closed without '+status);
  const msg=JSON.parse(value);
  assert.equal(msg.status,status);
  return msg;
}

async function exercise(mode) {
  const root = path.join(lab,mode);
  const results = path.join(root,'results');
  const dispatch = path.join(root,'dispatch');
  fs.mkdirSync(results,{recursive:true});
  fs.mkdirSync(dispatch);
  const requestId = randomUUID();
  const output = path.join(dispatch,requestId);
  fs.mkdirSync(output);
  const resultFolder = path.join(results,requestId);
  fs.cpSync(original,resultFolder,{recursive:true,force:false,errorOnExist:true});
  const {privateKey,publicKey} = generateKeyPairSync('ed25519');
  const trusted = publicKey.export({type:'spki',format:'der'}).toString('base64');
  const nonce = randomBytes(16).toString('hex');
  const trustFile = path.join(root,'trust.json');
  fs.writeFileSync(trustFile,JSON.stringify({schema:'BKL046_IGAPS_PARENT_CHANNEL_TRUST_V1',
    subjectSha256,channelNonce:nonce,operatorPublic:trusted}));
  const state=path.join(root,'state-replica');
  const guard=spawn(python,['-I','-S','-B',path.join(__dirname,'guardian_replica.py'),coordinator,state,operation],
    {windowsHide:true});
  let diagnostics='';
  guard.stderr.on('data',raw=>{diagnostics+=raw;});
  const guardClosed=once(guard,'close');
  const guardReader=readline.createInterface({input:guard.stdout});
  const lines=guardReader[Symbol.asyncIterator]();
  let child;
  let terminalGuard=false;
  try {
    const {reservation}=await receive(lines,'LEASE_READY');
    const active=path.join(state,'active.json');
    const acquired=path.join(state,reservation+'-acquired.json');
    const originalRecord=path.join(state,reservation+'-original.json');
    const released=path.join(state,reservation+'-released.json');
    child = spawn(python,['-I','-S','-B',path.join(__dirname,'parent_replica.py'),node,
      path.join(__dirname,'verify_parent_action.cjs'),trustFile,dispatch,results,hUnc,k,coordinator,state],{windowsHide:true});
    let errors = '';
    child.stderr.on('data',data=>{errors+=data;});
    let releases = 0;
    try {
      const ready = readline.createInterface({input:child.stdout});
      const [pid] = await once(ready,'line',{signal:AbortSignal.timeout(10000)});
      ready.close();
      const parent=JSON.parse(pid);
      assert.equal(parent.pid,child.pid);
      send(guard,{command:'BIND_ORIGINAL',...parent});
      const ack=await receive(lines,'ORIGINAL_BOUND');
      assert.deepEqual({pid:ack.pid,creationFiletime:ack.creationFiletime},parent);
      const activeSha256=sha(fs.readFileSync(active));
      const originalSha256=sha(fs.readFileSync(originalRecord));
      const verifyRecords=()=>{
        assert.equal(sha(fs.readFileSync(acquired)),activeSha256);
        assert.equal(sha(fs.readFileSync(originalRecord)),originalSha256);
      };
      assert.equal(ack.callerPid,process.pid);
      if (mode==='early-release') {
        send(guard,{command:'RELEASE'});
        const [code]=await guardClosed;
        terminalGuard=true;
        assert.notEqual(code,0);
        assert.match(diagnostics,/ORIGINAL_PARENT_NOT_EXITED/);
        assert.equal(child.exitCode,null);
        verifyRecords();
        assert(fs.existsSync(active)&&!fs.existsSync(released));
        const closed=once(child,'close');
        child.stdin.end();
        await closed;
        return {mode,releases,retained:true,guardError:'ORIGINAL_PARENT_NOT_EXITED'};
      }
      const binding = {operation,requestId,reservation,subjectSha256,admissionBindingSha256:'c'.repeat(64),
        inputManifestSha256,originalParent:parent,activeSha256,originalSha256,operatorPid:process.pid,guardianPid:guard.pid,commonR4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150'};
      for (const name of ['binding.json','aperture-seal.json']) {
        const file = path.join(resultFolder,name);
        const record = JSON.parse(fs.readFileSync(file));
        Object.assign(record,{requestId,reservation,subjectSha256,admissionBindingSha256:binding.admissionBindingSha256,
          pid:parent.pid,creationFiletime:parent.creationFiletime});
        fs.writeFileSync(file,JSON.stringify(record));
      }
      const owned = {identity:parent,child};
      const grant = {...binding,bindingSha256:binding.admissionBindingSha256,witness:binding};
      const signer = mode==='wrong-signature' ? generateKeyPairSync('ed25519').privateKey : privateKey;
      const channel = connect(owned,{requestId,reservation,subjectSha256,nonce,signer,timeoutMs:10000});
      child.stdout.resume();
      const closed = once(child,'close');
      if (mode==='wrong-signature') {
        await assert.rejects(channel.send('OPEN',binding));
        assert.equal((await closed)[0],1);
        assert.match(errors,/IGAPS_PARENT_UNAUTHENTICATED_ACTION/);
        guard.stdin.end();
        await guardClosed; terminalGuard=true; verifyRecords();
        assert(fs.existsSync(active)&&!fs.existsSync(released));
        return {mode,releases,retained:true};
      }
      await channel.send('OPEN',binding);
      const startedUtc = new Date().toISOString();
      await channel.send('START',{intentSha256:'d'.repeat(64)});
      assert.deepEqual(await channel.send('SELECT',{}),window);
      const ticket = {requestId,reservation,ticketSha256:'e'.repeat(64)};
      const verify = makePostExit({layout:{root:results,dispatchRoot:dispatch},runtime,
        signer:privateKey,publicKey:trusted,waitMs:10000});
      const terminal = await verify({ticket,grant,owned,window,startedUtc,dispatch:{status:'STARTUP_TICKET_PUBLISHED'},
        observeTerminal:context=>channel.send('TERMINAL',{context}),verifyLease:async()=>{verifyRecords(); assert.equal(sha(fs.readFileSync(active)),activeSha256); return binding;}});
      const roots=[{role:'H_PHYSICAL',path:h,resolved:fs.realpathSync.native(h)},
        {role:'K_HOSTED_VM',path:k,resolved:fs.realpathSync.native(k)}];
      const stored=createPublisher(roots)({terminal,ticket,grant});
      if (mode==='wrong-context') {
        await assert.rejects(channel.send('FINISH',{...stored,contextSha256:'0'.repeat(64)}));
        assert.equal((await closed)[0],1);
        assert.match(errors,/IGAPS_ARCHIVE_TERMINAL_CONTEXT_PIN/);
        guard.stdin.end();
        const [code]=await guardClosed;
        terminalGuard=true;
        assert.notEqual(code,0);
        assert.match(diagnostics,/GUARDIAN_INPUT_LOST_OR_OVERSIZE/);
        assert(fs.existsSync(active)&&!fs.existsSync(released));
      } else {
        const finish=await channel.send('FINISH',stored);
        assert.deepEqual(finish,{archiveSha256:stored.archiveSha256,receiptSha256:stored.receiptSha256,copiesVerified:2});
        assert.equal((await closed)[0],0);
        assert(fs.existsSync(active)&&!fs.existsSync(released));
        send(guard,{command:'RELEASE'});
        await receive(lines,'LEASE_RELEASED');
        assert.equal((await guardClosed)[0],0);
        terminalGuard=true;
        assert(!fs.existsSync(active));
        const receipt=JSON.parse(fs.readFileSync(released));
        assert.equal(receipt.parentExitCode,0);
        assert.equal(receipt.reservation,reservation);
        releases++;
      }
      verifyRecords();
      return {mode,releases,retained:releases===0,verifiedCases:terminal.numeric.verifiedCases,
        comparedApertures:terminal.numeric.comparedApertures};
    } finally {
      if (child.exitCode===null && child.signalCode===null) child.stdin.end();
    }
  } finally {
    if (!terminalGuard) {
      guard.stdin.end();
      await guardClosed;
    }
  }
}

(async()=>{
  const scenarios=[];
  for (const mode of ['complete','wrong-context','wrong-signature','early-release']) scenarios.push(await exercise(mode));
  const report={scenarios,signedChannel:true,independentDualReadback:true,installedR4Replica:true,windowsProcessIdentity:true,guiEmulated:true,
    canonicalAdmissionRequested:false,pixInsightStarted:false};
  fs.writeFileSync(path.join(lab,'riepilogo.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify(report));
})().catch(error=>{console.error(error);process.exitCode=1;});
