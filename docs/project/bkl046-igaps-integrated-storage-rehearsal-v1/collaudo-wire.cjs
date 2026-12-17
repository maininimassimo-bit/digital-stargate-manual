'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {createStorageProtocol}=require('./storage_wire.cjs');
const root=process.argv[2];
const sandbox=vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root,'storage_external_process.js'),'utf8'),sandbox);
const binding={requestId:'a',reservation:'b',subjectSha256:'c',admissionBindingSha256:'d'};
const seen=[];
const fakeStorage={
  resolveReadOnlyInput:name=>path.resolve(root,name),
  beginExclusive:()=>seen.push('begin'),
  stageExclusive(name,bytes,sha256) {
    seen.push('stage');
    return {name,bytes:bytes.length,sha256};
  },
  sealExclusive(name,bytes,sha256) {
    seen.push('seal');
    return {name,bytes:bytes.length,sha256};
  }
};
const handle=createStorageProtocol(fakeStorage,binding);
let pending='';
const proc={
  isRunning:true,
  set stdin(packet) {pending=handle(packet.slice(0,-1))+'\n';},
  get stdout() {
    const text=pending.slice(0,29);
    pending=pending.slice(29);
    return {length:text.length,toString:()=>text};
  },
  waitForDataAvailable:()=>pending.length>0
};
const adapter=sandbox.openIgapsStorageStream(proc,binding);
assert.equal(adapter.resolveReadOnlyInput('manifest-scienza.json'),path.resolve(root,'manifest-scienza.json'));
adapter.beginExclusive();
const sha='a'.repeat(64);
const plane=Buffer.alloc(15376);
assert.equal(adapter.stageExclusive('frame.f32',{toBase64:()=>plane.toString('base64')},sha).bytes,15376);
assert.equal(adapter.sealExclusive('uscite.json',{toBase64:()=>Buffer.from('{}').toString('base64')},sha).bytes,2);
assert.deepEqual(seen,['begin','stage','seal']);
assert.throws(()=>adapter.beginExclusive(),/IGAPS_SUPERVISOR_STREAM_TERMINAL/);
const wrong=createStorageProtocol(fakeStorage,binding);
assert.throws(()=>wrong(JSON.stringify({seq:1,action:'OPEN',arguments:{...binding,reservation:'foreign'}})),
              /IGAPS_SUPERVISOR_STREAM_BINDING/);
assert.throws(()=>wrong(JSON.stringify({seq:2,action:'OPEN',arguments:binding})),
              /IGAPS_SUPERVISOR_STREAM_TERMINAL/);
const packet=(seq,action,args)=>JSON.stringify({seq,action,arguments:args});
const corrupt=createStorageProtocol(fakeStorage,binding);
corrupt(packet(1,'OPEN',binding));
corrupt(packet(2,'BEGIN',{}));
assert.throws(()=>corrupt(packet(3,'STAGE',{name:'p',sha256:sha,base64:'AA'})),/IGAPS_SUPERVISOR_BASE64/);
assert.deepEqual(seen,['begin','stage','seal','begin']);
const record={roundTripClientServer:'SIMULATED_EXTERNALPROCESS',fragmentedResponses:true,
  negativeControls:['foreignBinding','retryAfterBindingFailure','operationAfterSeal','nonCanonicalBase64']};
fs.writeFileSync(path.join(root,'riscontro-wire.json'),JSON.stringify(record,null,2)+'\n',{flag:'wx'});
