'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {createExitSigner,readSignedExit}=require('./exit_receipt.cjs');
const [windowFixture,bootstrapFile,out]=process.argv.slice(2);
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const key=crypto.generateKeyPairSync('ed25519'),other=crypto.generateKeyPairSync('ed25519');
const publicKey=key.publicKey.export({type:'spki',format:'der'}).toString('base64');
const exit=JSON.parse(fs.readFileSync(path.join(windowFixture,'exit.json')));
const frameBytes=fs.readFileSync(path.join(windowFixture,'frame.bmp'));
const sealBytes=fs.readFileSync(path.join(windowFixture,'seal.json'));
const seal=JSON.parse(sealBytes);
assert.equal(sha(frameBytes),exit.captureSha256);
assert.equal(sha(sealBytes),exit.sealSha256);
const iso=ms=>new Date(ms).toISOString();
const context={
  requestId:exit.requestId,reservation:exit.reservation,subjectSha256:'c'.repeat(64),
  admissionBindingSha256:'d'.repeat(64),activeSha256:'e'.repeat(64),originalSha256:'f'.repeat(64),
  sealSha256:sha(sealBytes),inventorySha256:seal.manifestSha256,storageBindingSha256:seal.bindingSha256,
  operation:'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001',
  inputManifestSha256:'cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9',
  pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
  process:Object.fromEntries(['pid','creationFiletime','sessionId','windowId'].map(k=>[k,exit[k]])),
  startedUtc:iso(Date.parse(exit.closedUtc)-2000)
};
const contextBytes=Buffer.from(JSON.stringify(context));
const markers=[];

function native(fault) {
  const writes=[];
  class ExternalProcess {
    start(){this.isRunning=true;}
    waitForStarted(){return true;}
    closeStandardInput(){this.isRunning=false;this.exitStatus=0;this.exitCode=fault==='bridge' ? 37 : 0;}
    waitForFinished(){return true;}
  }
  const vmContext=vm.createContext({ExternalProcess,ProcessExitStatus:{Normal:0}});
  const bootstrap=fs.readFileSync(bootstrapFile);
  assert.equal(sha(bootstrap),'c08d66679fca464e774d977a3e301efdec59616b9e9b81b263d1d8aaba095f5d');
  vm.runInContext(bootstrap.toString(),vmContext);
  vm.runInContext(fs.readFileSync(path.join(__dirname,'native_terminal.js'),'utf8'),vmContext);
  const options={used:false,nodeExecutable:'node.exe',bootstrapEntry:'b.cjs',generatedDescriptor:'x.json',binding:context};
  const retained={processes:[],resources:[],failures:[]};
  const modules={openStorage:()=>({sealExclusive:(name,bytes,digest)=>({name,sha256:digest})}),
    createAdapter:io=>io,sample(){},runNumericalBody(unused,io){
      if(fault!=='missingSeal') io.sealExclusive('uscite.json',Buffer.alloc(1),context.inventorySha256);
      return {stagedImages:2660,numericalInventorySealed:true};
    }};
  return {writes,run:()=>vmContext.finishIgapsNumericalBootstrap(options,retained,modules,v=>writes.push(v))};
}
const good=native();
good.run();
const consoleBytes=Buffer.from('IGAPS run log\n'+good.writes[0]+'\n');
assert.equal(good.writes.length,1);
for (const key of ['missingSeal','bridge']) {
  const instance=native(key);
  assert.throws(instance.run,new RegExp(key==='bridge'?'IGAPS_PJSR_BRIDGE_RETAINED':'IGAPS_TERMINAL_NOT_READY'));
  assert.deepEqual(instance.writes,[]);
  markers.push(key);
}
const observed={...context.process,requestId:context.requestId,reservation:context.reservation,
  captureSha256:sha(frameBytes),consoleSha256:sha(consoleBytes)};
const registry={activeSha256:context.activeSha256,originalSha256:context.originalSha256,
  originalParentStillOwned:true,reservationStillHeld:true};
const archive=Buffer.from('offline test for authenticated final envelope');
const issue={exit,registry,archive,sealedUtc:iso(Date.parse(exit.closedUtc)-1000),
  observedUtc:iso(Date.parse(exit.exitedUtc)+1000),failurePresent:false};
const params={consoleBytes,frameBytes,sealBytes,observed};
function session() {return createExitSigner({context,privateKey:key.privateKey,expectedPublic:publicKey,contextBytes});}
const goodSigner=session();
goodSigner.confirmTerminal(params);
const packet=goodSigner.issue(issue);
const verified=readSignedExit(packet,publicKey,contextBytes);
assert.equal(verified.sha256,sha(verified.bytes));
const envelope=JSON.parse(verified.bytes);
assert.equal(envelope.captureSha256,exit.captureSha256);
assert.equal(envelope.exit.creationFiletime,exit.creationFiletime);
assert.equal(envelope.archiveSha256,sha(archive));
const controls=[...markers];
function rejects(label,pattern,fn) {assert.throws(fn,new RegExp(pattern));controls.push(label);}
rejects('secondEnvelope','IGAPS_EXIT_ORDER',()=>goodSigner.issue(issue));
rejects('noConsole','IGAPS_EXIT_ORDER',()=>session().issue(issue));
rejects('foreignWindow','IGAPS_EXIT_TERMINAL_OBSERVATION',()=>session().confirmTerminal({
  ...params,observed:{...observed,windowId:'0x1'}}));
for (const [label,lines] of [['duplicate',good.writes.join('\n')+'\n'+good.writes[0]],['otherMarker',
  good.writes[0].replace(context.requestId,'10000000-1000-4000-9000-000000000009')]]) {
  const bytes=Buffer.from(lines);
  rejects(label,'IGAPS_EXIT_EXACT_CONSOLE_MARKER',()=>session().confirmTerminal({
    ...params,consoleBytes:bytes,observed:{...observed,consoleSha256:sha(bytes)}}));
}
for (const [label,pattern,patch] of [
  ['wrongExit','IGAPS_EXIT_OWNED_EXIT',{exit:{...exit,creationFiletime:'134400000010000009'}}],
  ['leaseLost','IGAPS_EXIT_REGISTRY',{registry:{...registry,reservationStillHeld:false}}],
  ['failurePresent','IGAPS_EXIT_OWNED_EXIT',{failurePresent:true}]]) {
  const signer=session();
  signer.confirmTerminal(params);
  rejects(label,pattern,()=>signer.issue({...issue,...patch}));
}
rejects('wrongSigner','IGAPS_EXIT_SIGNATURE',()=>readSignedExit(packet,
  other.publicKey.export({type:'spki',format:'der'}).toString('base64'),contextBytes));
rejects('wrongContext','IGAPS_EXIT_CONTEXT_PIN',()=>readSignedExit(packet,publicKey,
  Buffer.from(JSON.stringify({...context,activeSha256:'0'.repeat(64)}))));
const summary={signedExitAccepted:true,oneNativeMarker:true,realWitnessCaptureAndExit:true,
  pixInsightConsoleSimulated:true,archivePayloadSimulated:true,cryptographyActual:true,negativeControls:controls,
  nativeAdmissionRequested:false};
fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify(summary,null,2)+'\n',{flag:'wx'});
