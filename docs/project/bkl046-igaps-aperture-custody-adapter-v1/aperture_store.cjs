'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const OPERATION = 'BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001';
const MANIFEST = 'd1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f';
const bindingKeys = ['operation','requestId','reservation','subjectSha256','admissionBindingSha256',
  'inputManifestSha256','pid','creationFiletime'];
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const hex = /^[a-f0-9]{64}$/;
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const json = data => Buffer.from(JSON.stringify(data)+'\n');

function fields(value, keys) {
  return value && typeof value === 'object' && !Array.isArray(value) &&
    Object.keys(value).length === keys.length && keys.every(k => Object.hasOwn(value,k));
}

function identity(folder) {
  assert(path.isAbsolute(folder) && fs.realpathSync.native(folder) === path.normalize(folder),
    'IGAPS_APSTORE_PATH');
  const info = fs.lstatSync(folder,{bigint:true});
  assert(info.isDirectory() && !info.isSymbolicLink(),'IGAPS_APSTORE_DIRECTORY');
  return {dev:info.dev,ino:info.ino,birthtimeNs:info.birthtimeNs};
}

function readStable(file, limit) {
  assert(fs.realpathSync.native(file) === path.normalize(file),'IGAPS_APSTORE_PATH');
  const first=fs.lstatSync(file,{bigint:true});
  assert(first.isFile() && !first.isSymbolicLink() && first.nlink===1n &&
    first.size>0n && first.size<=BigInt(limit),'IGAPS_APSTORE_FILE');
  const same=info=>['dev','ino','size','mtimeNs','birthtimeNs','nlink'].every(k=>first[k]===info[k]);
  const fd=fs.openSync(file,'r');
  try {
    assert(same(fs.fstatSync(fd,{bigint:true})),'IGAPS_APSTORE_FILE_CHANGED');
    const raw=fs.readFileSync(fd);
    assert(BigInt(raw.length)===first.size && same(fs.fstatSync(fd,{bigint:true})) &&
       same(fs.lstatSync(file,{bigint:true})),'IGAPS_APSTORE_FILE_CHANGED');
    return raw;
  } finally {fs.closeSync(fd);}
}

function writeOnce(file, raw) {
  fs.writeFileSync(file,raw,{flag:'wx',flush:true});
  assert(readStable(file,raw.length).equals(raw),'IGAPS_APSTORE_READBACK');
}

function createApertureCustody({inputRoot, outputRoot, binding, verifyCurrent}) {
  const fixed=Object.freeze(Object.fromEntries(bindingKeys.map(key=>[key,binding[key]])));
  assert(fixed.operation===OPERATION && fixed.inputManifestSha256===MANIFEST &&
    uuid.test(fixed.requestId) && uuid.test(fixed.reservation) &&
    hex.test(fixed.subjectSha256) && hex.test(fixed.admissionBindingSha256) &&
    Number.isSafeInteger(fixed.pid) && fixed.pid>0 && /^[0-9]{15,20}$/.test(fixed.creationFiletime) &&
    typeof verifyCurrent==='function','IGAPS_APSTORE_SCOPE');
  const inputId=identity(inputRoot), outputId=identity(outputRoot);
  assert(!(inputId.dev===outputId.dev && inputId.ino===outputId.ino),'IGAPS_APSTORE_SHARED_DIRECTORY');
  const run=path.join(outputRoot,fixed.requestId);
  let runId, input, manifest, offset=0, index=0, outstanding=null;
  const receipts=[];
  const guard=()=>{
    const now=verifyCurrent();
    assert(now && bindingKeys.every(key=>now[key]===fixed[key]),'IGAPS_APSTORE_LEASE');
    assert.deepEqual(identity(inputRoot),inputId,'IGAPS_APSTORE_INPUT_ROOT_CHANGED');
    assert.deepEqual(identity(outputRoot),outputId,'IGAPS_APSTORE_OUTPUT_ROOT_CHANGED');
    if(runId) assert.deepEqual(identity(run),runId,'IGAPS_APSTORE_RUN_CHANGED');
  };

  const operations = {
    OPEN(value) {
      assert(fields(value,bindingKeys) && bindingKeys.every(key=>value[key]===fixed[key]),'IGAPS_APSTORE_BINDING');
      return fixed;
    },
    MANIFEST(value) {
      assert(fields(value,['sha256']) && value.sha256===MANIFEST && !manifest,'IGAPS_APSTORE_MANIFEST');
      const raw=readStable(path.join(inputRoot,'manifest-calcolo.json'),131072);
      assert.equal(sha(raw),MANIFEST,'IGAPS_APSTORE_MANIFEST_PIN');
      manifest=JSON.parse(raw);
      assert(manifest.caseCount===562 && manifest.operation===OPERATION &&
        manifest.cases.length===562,'IGAPS_APSTORE_MANIFEST_SCOPE');
      input=readStable(path.join(inputRoot,'aperture-input.ndjson'),10*1024*1024);
      assert.equal(sha(input),manifest.inputSha256,'IGAPS_APSTORE_INPUT_PIN');
      fs.mkdirSync(run);
      runId=identity(run);
      writeOnce(path.join(run,'binding.json'),json(fixed));
      return {sha256:MANIFEST,value:manifest};
    },
    CASE(value) {
      assert(manifest && !outstanding && index<manifest.cases.length,'IGAPS_APSTORE_CASE_ORDER');
      const expected=manifest.cases[index];
      assert(fields(value,['id','bytes','sha256']) && Object.keys(expected).every(k=>value[k]===expected[k]),
        'IGAPS_APSTORE_CASE_PIN');
      const stop=offset+expected.bytes;
      const raw=input.subarray(offset,stop);
      assert(raw.length===expected.bytes && raw.at(-1)===10 && sha(raw)===expected.sha256,'IGAPS_APSTORE_CASE_BYTES');
      outstanding=expected.id;
      offset=stop;
      return {sha256:expected.sha256,bytes:expected.bytes,value:JSON.parse(raw)};
    },
    STAGE(value) {
      assert(fields(value,['id','fluxA','fluxB']) && outstanding===value.id &&
        typeof value.fluxA==='number' && Number.isFinite(value.fluxA) &&
        typeof value.fluxB==='number' && Number.isFinite(value.fluxB),'IGAPS_APSTORE_RESULT_SCOPE');
      const raw=json({id:value.id,fluxA:value.fluxA,fluxB:value.fluxB});
      writeOnce(path.join(run,value.id+'.json'),raw);
      const receipt={id:value.id,sha256:sha(raw)};
      receipts.push(receipt);
      outstanding=null;
      index++;
      return receipt;
    },
    SEAL(value) {
      assert(manifest && offset===input.length && !outstanding && index===562 &&
        fields(value,['inputManifestSha256','caseCount','cases']) && value.inputManifestSha256===MANIFEST &&
        value.caseCount===562 && Array.isArray(value.cases),'IGAPS_APSTORE_SEAL_SCOPE');
      assert.deepEqual(value.cases,receipts,'IGAPS_APSTORE_RECEIPTS');
      assert.deepEqual(new Set(fs.readdirSync(run)),new Set(['binding.json',...receipts.map(r=>r.id+'.json')]),
        'IGAPS_APSTORE_RESULT_SET');
      for(const r of receipts)
        assert.equal(sha(readStable(path.join(run,r.id+'.json'),2048)),r.sha256,'IGAPS_APSTORE_RESULT_CHANGED');
      assert(readStable(path.join(run,'binding.json'),8192).equals(json(fixed)),'IGAPS_APSTORE_BOUND_BYTES');
      guard();
      const seal=json({schema:'BKL046_IGAPS_APERTURE_RESULT_SEAL_V1',...fixed,caseCount:562,cases:receipts,
        releaseAuthorized:false});
      writeOnce(path.join(run,'aperture-seal.json'),seal);
      return {caseCount:562,sha256:sha(seal)};
    }
  };

  let state='NEW', sequence=0;
  return function answer(line) {
    assert(state!=='FAILED' && state!=='SEALED','IGAPS_APSTORE_TERMINAL');
    try {
      assert(typeof line==='string' && line.length<=131072 && /^[\x20-\x7e]+$/.test(line),'IGAPS_APSTORE_FRAME');
      const request=JSON.parse(line);
      assert(fields(request,['seq','action','arguments']) && request.seq===++sequence,'IGAPS_APSTORE_SEQUENCE');
      assert(Object.hasOwn(operations,request.action) &&
        (state==='NEW' ? request.action==='OPEN' : request.action!=='OPEN'),'IGAPS_APSTORE_ACTION');
      guard();
      const result=operations[request.action](request.arguments);
      guard();
      state=request.action==='SEAL'?'SEALED':'BOUND';
      return JSON.stringify({seq:sequence,ok:true,value:result});
    } catch(error) {
      state='FAILED';
      throw error;
    }
  };
}

module.exports={createApertureCustody,bindingKeys};
