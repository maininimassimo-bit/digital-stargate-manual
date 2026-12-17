'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {createStorage}=require('./storage.cjs');

const [kit,output,source]=process.argv.slice(2).map(value=>path.resolve(value));
const root=path.join(output,'requests');
fs.mkdirSync(root);
const raw=Buffer.from(fs.readFileSync(path.join(source,'uscite.json')));
const report=JSON.parse(raw);
const sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const row=report.images[0];
const frame=fs.readFileSync(path.join(source,row.name));
let nextRequest=0;
const cases={};

function fixture() {
  const requestId='10000000-1000-4000-9000-'+String(++nextRequest).padStart(12,'0');
  const admission={requestId,reservation:'20000000-2000-4000-9000-000000000001',
    subjectSha256:'a'.repeat(64),admissionBindingSha256:'b'.repeat(64),pid:73,
    creationFiletime:'134400000000000001'};
  let mode='';
  const storage=createStorage({root,kit,admission,verifyCurrent(binding) {
    const approved={...admission,inputManifestSha256:report.inputManifestSha256};
    if (mode==='request') approved.requestId='90000000-9000-4000-9000-000000000009';
    if (mode==='reservation') approved.reservation='90000000-9000-4000-9000-000000000009';
    if (mode==='process') approved.creationFiletime='134400000000000002';
    if (mode==='expired') return null;
    assert.equal(binding.subjectSha256,approved.subjectSha256);
    return approved;
  }});
  return {storage,setMode:value=>mode=value,box:path.join(root,admission.requestId),admission};
}
function confirms(label,expected,check) {
  assert.throws(check,error=>error.code===expected||error.message===expected,label);
  cases[label]=expected;
}
for (const key of ['request','reservation','process','expired']) {
  const f=fixture();
  f.storage.beginExclusive();
  f.setMode(key);
  confirms(key,'IGAPS_STORAGE_CONTEXT_NOT_CURRENT',
    ()=>f.storage.stageExclusive(row.name,frame,row.sha256));
  assert.deepEqual(fs.readdirSync(path.join(f.box,'numerical')),[]);
}
{
  const f=fixture();
  f.storage.beginExclusive();
  confirms('nestedPath','IGAPS_STORAGE_STAGE_BINDING',
    ()=>f.storage.stageExclusive('../'+row.name,frame,row.sha256));
}
{
  const f=fixture();
  f.storage.beginExclusive();
  confirms('unlistedInput','IGAPS_STORAGE_INPUT_NAME',
    ()=>f.storage.resolveReadOnlyInput('../manifest-scienza.json'));
}
{
  const f=fixture();
  f.storage.beginExclusive();
  fs.writeFileSync(path.join(f.box,'numerical',row.name),'existing',{flag:'wx'});
  confirms('preexistingFile','EEXIST',
    ()=>f.storage.stageExclusive(row.name,frame,row.sha256));
  assert.equal(fs.readFileSync(path.join(f.box,'numerical',row.name),'utf8'),'existing');
}
{
  const f=fixture();
  f.storage.beginExclusive();
  f.storage.stageExclusive(row.name,frame,row.sha256);
  confirms('incompleteSet','IGAPS_STORAGE_SEAL_BINDING',
    ()=>f.storage.sealExclusive('uscite.json',raw,sha(raw)));
}
function stageAll(f) {
  f.storage.beginExclusive();
  for (const item of report.images) {
    const raw=fs.readFileSync(path.join(source,item.name));
    f.storage.stageExclusive(item.name,raw,item.sha256);
  }
}
{
  const f=fixture();
  stageAll(f);
  const file=path.join(f.box,'numerical',row.name);
  const changed=Buffer.from(frame);
  changed[0]^=1;
  fs.writeFileSync(file,changed);
  confirms('changedAfterStage','IGAPS_STORAGE_OUTPUT_CHANGED',
    ()=>f.storage.sealExclusive('uscite.json',raw,sha(raw)));
  assert(!fs.existsSync(path.join(f.box,'numerical-seal.json')));
}
const f=fixture();
stageAll(f);
const result=f.storage.sealExclusive('uscite.json',raw,sha(raw));
assert.equal(result.sha256,sha(raw));
const seal=JSON.parse(fs.readFileSync(path.join(f.box,'numerical-seal.json')));
assert.equal(seal.bindingSha256,sha(fs.readFileSync(path.join(f.box,'binding.json'))));
assert.equal(seal.manifestSha256,sha(raw));
confirms('reseal','IGAPS_STORAGE_STATE',()=>f.storage.sealExclusive('uscite.json',raw,sha(raw)));
fs.writeFileSync(path.join(output,'riepilogo.json'),JSON.stringify({
  outputImages:seal.images,inventorySha256:seal.manifestSha256,relativeNumericalFolder:path.relative(output,path.join(f.box,'numerical')),
  negativeControls:cases,authority:'SIMULATED',actualAdmission:false,releaseRequested:false
},null,2)+'\n',{flag:'wx'});
