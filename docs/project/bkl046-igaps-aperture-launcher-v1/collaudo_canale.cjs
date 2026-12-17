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

const [original, lab, h, hUnc, k, kit, python] = process.argv.slice(2);
const sha = raw => createHash('sha256').update(raw).digest('hex');
const node = fs.realpathSync.native(process.execPath);
const entry = path.join(__dirname,'postexit_cli.py');
const runtime = {python,pythonSha256:sha(fs.readFileSync(python)),entry,entrySha256:sha(fs.readFileSync(entry)),
  modules:__dirname,oracle:path.join(kit,'oracolo.json'),manifest:path.join(kit,'manifest-calcolo.json')};
const retainedSeal = JSON.parse(fs.readFileSync(path.join(original,'aperture-seal.json')));
const {operation,inputManifestSha256,subjectSha256} = retainedSeal;
const window = {pid:5530,creationFiletime:'134400000010000002',sessionId:1,windowId:'0x123'};

async function exercise(mode) {
  const root = path.join(lab,mode);
  const results = path.join(root,'results');
  const dispatch = path.join(root,'dispatch');
  fs.mkdirSync(results,{recursive:true});
  fs.mkdirSync(dispatch);
  const requestId = randomUUID(), reservation = randomUUID();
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
  const child = spawn(python,['-I','-S','-B',path.join(__dirname,'fixture_parent.py'),node,
    path.join(__dirname,'verify_parent_action.cjs'),trustFile,dispatch,results,hUnc,k],{windowsHide:true});
  let errors = '';
  child.stderr.on('data',data=>{errors+=data;});
  let releases = 0;
  try {
    const ready = readline.createInterface({input:child.stdout});
    const [pid] = await once(ready,'line',{signal:AbortSignal.timeout(10000)});
    ready.close();
    assert.equal(Number(pid),child.pid);
    const parent = {pid:child.pid,creationFiletime:'134400000010000001'};
    const binding = {operation,requestId,reservation,subjectSha256,admissionBindingSha256:'c'.repeat(64),
      inputManifestSha256,originalParent:parent,activeSha256:'a'.repeat(64),originalSha256:'b'.repeat(64)};
    for (const name of ['binding.json','aperture-seal.json']) {
      const file = path.join(resultFolder,name);
      const record = JSON.parse(fs.readFileSync(file));
      Object.assign(record,{requestId,reservation,admissionBindingSha256:binding.admissionBindingSha256,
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
      return {mode,releases};
    }
    await channel.send('OPEN',binding);
    const startedUtc = new Date().toISOString();
    await channel.send('START',{intentSha256:'d'.repeat(64)});
    assert.deepEqual(await channel.send('SELECT',{}),window);
    const ticket = {requestId,reservation,ticketSha256:'e'.repeat(64)};
    const verify = makePostExit({layout:{root:results,dispatchRoot:dispatch},runtime,
      signer:privateKey,publicKey:trusted,waitMs:10000});
    const terminal = await verify({ticket,grant,owned,window,startedUtc,dispatch:{status:'STARTUP_TICKET_PUBLISHED'},
      observeTerminal:context=>channel.send('TERMINAL',{context}),verifyLease:async()=>binding});
    const roots=[{role:'H_PHYSICAL',path:h,resolved:fs.realpathSync.native(h)},
      {role:'K_HOSTED_VM',path:k,resolved:fs.realpathSync.native(k)}];
    const stored=createPublisher(roots)({terminal,ticket,grant});
    if (mode==='wrong-context') {
      await assert.rejects(channel.send('FINISH',{...stored,contextSha256:'0'.repeat(64)}));
      assert.equal((await closed)[0],1);
      assert.match(errors,/IGAPS_ARCHIVE_TERMINAL_CONTEXT_PIN/);
    } else {
      const finish=await channel.send('FINISH',stored);
      assert.deepEqual(finish,{archiveSha256:stored.archiveSha256,receiptSha256:stored.receiptSha256,copiesVerified:2});
      assert.equal((await closed)[0],0);
      releases++;
    }
    return {mode,releases,verifiedCases:terminal.numeric.verifiedCases,
      comparedApertures:terminal.numeric.comparedApertures};
  } finally {
    if (child.exitCode===null && child.signalCode===null) child.stdin.end();
  }
}

(async()=>{
  const scenarios=[];
  for (const mode of ['complete','wrong-context','wrong-signature']) scenarios.push(await exercise(mode));
  const report={scenarios,signedChannel:true,independentDualReadback:true,releaseSimulation:true,
    canonicalAdmissionRequested:false,pixInsightStarted:false};
  fs.writeFileSync(path.join(lab,'riepilogo.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify(report));
})().catch(error=>{console.error(error);process.exitCode=1;});
