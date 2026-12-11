'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');

const manifestPin='cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9';
const schema='BKL046_IGAPS_BILINEAR_RESULT_INVENTORY_V1';
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const hex=/^[a-f0-9]{64}$/;
const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const phases=[[0,0],[8,0],[0,8],[8,8],[4,12]];
const exposures=['pointed','offset'];

function readStable(file,max) {
  const attrs=fs.lstatSync(file,{bigint:true});
  assert(attrs.isFile()&&!attrs.isSymbolicLink()&&attrs.nlink===1n&&
    attrs.size>0n&&attrs.size<=BigInt(max), 'IGAPS_STORAGE_FILE_TYPE');
  const same=stat=>['dev','ino','size','mtimeNs','ctimeNs','nlink'].every(k=>attrs[k]===stat[k]);
  const fd=fs.openSync(file,'r');
  try {
    assert(same(fs.fstatSync(fd,{bigint:true})),'IGAPS_STORAGE_FILE_MOVED');
    const raw=fs.readFileSync(fd);
    assert(BigInt(raw.length)===attrs.size && same(fs.fstatSync(fd,{bigint:true})) &&
      same(fs.lstatSync(file,{bigint:true})),'IGAPS_STORAGE_FILE_CHANGED');
    return raw;
  } finally {
    fs.closeSync(fd);
  }
}

function writeFresh(file,raw) {
  const fd=fs.openSync(file,'wx');
  try {
    fs.writeFileSync(fd,raw);
    fs.fsyncSync(fd);
  } finally {
    fs.closeSync(fd);
  }
  assert(readStable(file,raw.length).equals(raw),'IGAPS_STORAGE_WRITE_READBACK');
}

function fixedDirectory(dir) {
  assert(path.isAbsolute(dir),'IGAPS_STORAGE_ABSOLUTE_ROOT');
  assert(fs.realpathSync.native(dir)===path.normalize(dir)&&
    fs.lstatSync(dir).isDirectory()&&!fs.lstatSync(dir).isSymbolicLink(),'IGAPS_STORAGE_ROOT_ID');
  const stat=fs.lstatSync(dir,{bigint:true});
  return [stat.dev,stat.ino];
}

function sameDirectory(dir,identity) {
  assert.deepEqual(fixedDirectory(dir),identity,'IGAPS_STORAGE_DIRECTORY_CHANGED');
}

function createStorage({root,kit,admission,verifyCurrent}) {
  const {requestId,reservation,subjectSha256,admissionBindingSha256,pid,creationFiletime}=admission;
  assert(uuid.test(requestId)&&uuid.test(reservation)&&hex.test(subjectSha256)&&
    hex.test(admissionBindingSha256)&&Number.isSafeInteger(pid)&&pid>0&&
    typeof creationFiletime==='string'&&/^[1-9][0-9]{14,19}$/.test(creationFiletime)&&
    typeof verifyCurrent==='function','IGAPS_STORAGE_BINDING_FIELDS');
  const binding=Object.freeze({requestId,reservation,subjectSha256,admissionBindingSha256,
    pid,creationFiletime,inputManifestSha256:manifestPin});
  const rootIdentity=fixedDirectory(root), kitIdentity=fixedDirectory(kit);
  const inputs=path.join(kit,'ingressi'), inputIdentity=fixedDirectory(inputs);
  const manifest=path.join(kit,'manifest-scienza.json');
  const raw=readStable(manifest,8388608);
  assert.equal(digest(raw),manifestPin,'IGAPS_STORAGE_INPUT_MANIFEST');
  const rows=JSON.parse(raw).cases;
  const sources=new Set(), allowed=new Set(), staged=new Map();
  for (const row of rows) {
    assert(/^[A-Za-z0-9-]+$/.test(row.id),'IGAPS_STORAGE_CASE');
    for (const exposure of exposures) {
      const stem=row.id+'-'+exposure;
      sources.add(stem+'.f32');
      for (const [x,y] of phases) allowed.add(stem+'-px'+x+'-py'+y+'.f32');
    }
  }
  assert(sources.size===532&&allowed.size===2660,'IGAPS_STORAGE_DOMAIN');
  const box=path.join(root,requestId);
  const output=path.join(box,'numerical');
  const boundFile=path.join(box,'binding.json');
  const bound=Buffer.from(JSON.stringify(binding));
  let directory, outputIdentity;
  let state='NEW';

  function authorize() {
    const current=verifyCurrent(binding);
    assert(current&&Object.keys(binding).every(key=>current[key]===binding[key]),
      'IGAPS_STORAGE_CONTEXT_NOT_CURRENT');
    sameDirectory(root,rootIdentity);
    if (directory) {
      sameDirectory(box,directory);
      assert(readStable(boundFile,2048).equals(bound),'IGAPS_STORAGE_BINDING_READBACK');
      sameDirectory(output,outputIdentity);
    }
  }

  function stage(name, rawBytes, expected) {
    assert(state==='OPEN','IGAPS_STORAGE_STATE');
    try {
      authorize();
      const bytes=Buffer.from(rawBytes);
      assert(allowed.has(name)&&!staged.has(name)&&bytes.length===15376&&
        digest(bytes)===expected,'IGAPS_STORAGE_STAGE_BINDING');
      writeFresh(path.join(output,name),bytes);
      authorize();
      const row=Object.freeze({name,bytes:bytes.length,sha256:expected});
      staged.set(name,row);
      return row;
    } catch (error) {
      state='FAILED';
      throw error;
    }
  }

  function seal(name, rawBytes, expected) {
    assert(state==='OPEN','IGAPS_STORAGE_STATE');
    try {
      authorize();
      const bytes=Buffer.from(rawBytes);
      assert(name==='uscite.json'&&bytes.length>0&&bytes.length<=1048576&&
        digest(bytes)===expected&&staged.size===allowed.size,'IGAPS_STORAGE_SEAL_BINDING');
      const report=JSON.parse(bytes);
      assert(report.schema===schema&&report.inputManifestSha256===manifestPin&&
        report.images.length===staged.size&&new Set(report.images.map(row=>row.name)).size===staged.size,
        'IGAPS_STORAGE_INVENTORY');
      assert.deepEqual(new Set(fs.readdirSync(output)),new Set(staged.keys()),'IGAPS_STORAGE_OUTPUT_SET');
      for (const row of report.images) {
        assert.deepEqual(row,staged.get(row.name),'IGAPS_STORAGE_INVENTORY_ROW');
        const saved=readStable(path.join(output,row.name),15376);
        assert(saved.length===row.bytes&&digest(saved)===row.sha256,'IGAPS_STORAGE_OUTPUT_CHANGED');
      }
      const target=path.join(output,name);
      authorize();
      writeFresh(target,bytes);
      authorize();
      const sealingRecord=Buffer.from(JSON.stringify({schema:'BKL046_IGAPS_NUMERICAL_SEAL_V1',
        bindingSha256:digest(bound),manifestSha256:expected,images:staged.size}));
      writeFresh(path.join(box,'numerical-seal.json'),sealingRecord);
      state='SEALED';
      return {name,bytes:bytes.length,sha256:expected};
    } catch (error) {
      state='FAILED';
      throw error;
    }
  }

  return {
    beginExclusive() {
      assert(state==='NEW','IGAPS_STORAGE_STATE');
      try {
        authorize();
        fs.mkdirSync(box);
        directory=fixedDirectory(box);
        fs.mkdirSync(output);
        outputIdentity=fixedDirectory(output);
        writeFresh(boundFile,bound);
        authorize();
        state='OPEN';
      } catch (error) {
        state='FAILED';
        throw error;
      }
    },
    resolveReadOnlyInput(name) {
      assert(state==='NEW'||state==='OPEN','IGAPS_STORAGE_STATE');
      authorize();
      sameDirectory(kit,kitIdentity);
      sameDirectory(inputs,inputIdentity);
      if (name==='manifest-scienza.json') return manifest;
      assert(sources.has(name),'IGAPS_STORAGE_INPUT_NAME');
      return path.join(inputs,name);
    },
    stageExclusive: stage,
    sealExclusive: seal
  };
}

module.exports={createStorage};
