'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');


const manifestPin="5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19";
const schema="BKL046_G191B2B_PJSR_APERTURE_RESULT_V1";
const digest=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const hex=/^[a-f0-9]{64}$/;
const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;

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
    typeof creationFiletime==="string"&&/^[1-9][0-9]{14,19}$/.test(creationFiletime)&&
    typeof verifyCurrent==="function","SATURATION_STORAGE_BINDING_FIELDS");
  assert.notEqual(root,kit,"SATURATION_STORAGE_SHARED_ROOT");
  const binding=Object.freeze({requestId,reservation,subjectSha256,admissionBindingSha256,
    pid,creationFiletime,inputManifestSha256:manifestPin});
  const rootIdentity=fixedDirectory(root), kitIdentity=fixedDirectory(kit);
  const inputs=path.join(kit,"ingressi"), inputIdentity=fixedDirectory(inputs);
  const manifest=path.join(kit,"manifest-scienza.json");
  const contents=readStable(manifest,262144);
  assert.equal(digest(contents),manifestPin,"SATURATION_STORAGE_MANIFEST_HASH");
  const fixture=JSON.parse(contents);
  assert(fixture.schema==="BKL046_G191B2B_9661_PJSR_APERTURE_FIXTURE_V1"&&
    Array.isArray(fixture.cases)&&fixture.cases.length===4,"G191_STORAGE_FIXTURE");
  const sources=new Map();
  for (const channel of ["short","long","masks"]) {
    const tiles=fixture.channelFields[channel];
    assert(Array.isArray(tiles)&&tiles.length===4,"G191_STORAGE_TILE_COUNT");
    for (const [i,entry] of tiles.entries()) {
      assert(entry.name==="g191b2b-"+channel+"-"+i+".f32"&&hex.test(entry.sha256),"G191_STORAGE_PLANE_ID");
      sources.set(entry.name,entry.sha256);
    }
  }
  const box=path.join(root,requestId), output=path.join(box,"numerical");
  const boundFile=path.join(box,"binding.json"), sealFile=path.join(box,"numerical-seal.json");
  const bound=Buffer.from(JSON.stringify(binding));
  let directory,outputIdentity,state="NEW";

  function authorize() {
    const current=verifyCurrent(binding);
    assert(current&&Object.keys(binding).every(key=>current[key]===binding[key]),
      "SATURATION_STORAGE_CONTEXT_NOT_CURRENT");
    sameDirectory(root,rootIdentity);
    if(directory) {
      sameDirectory(box,directory);
      sameDirectory(output,outputIdentity);
      assert(readStable(boundFile,2048).equals(bound),"SATURATION_STORAGE_BINDING_READBACK");
    }
  }

  function authorizeInput() {
    authorize();
    sameDirectory(kit,kitIdentity);
    sameDirectory(inputs,inputIdentity);
  }

  function validateReport(report) {
    const fields=(value,keys)=>value&&typeof value==="object"&&!Array.isArray(value)&&
      Object.keys(value).length===keys.length&&keys.every(key=>Object.hasOwn(value,key));
    const check=(got,want)=>Number.isFinite(got)&&Number.isFinite(want)&&
      Math.abs(got-want)<=1e-10*Math.max(1,Math.abs(want));
    assert(fields(report,["schema","fixtureSha256","cases"])&&report.schema===schema&&
      report.fixtureSha256===manifestPin&&Array.isArray(report.cases)&&report.cases.length===4,
      "G191_STORAGE_INVENTORY");
    for (const [i,actual] of report.cases.entries()) {
      const expected=fixture.cases[i];
      assert(fields(actual,["mode","skyPixels","shortRate","longRate","ratioMinusOne","calspecRelativeDifference"]),
        "G191_STORAGE_CASE_FIELDS");
      assert.equal(actual.mode,expected.mode,"G191_STORAGE_MODE");
      assert.deepEqual(actual.skyPixels,expected.skyPixels,"G191_STORAGE_SKY");
      for (const name of ["shortRate","longRate","ratioMinusOne"])
        assert(check(actual[name],expected[name]),"G191_STORAGE_NUMERIC");
      const spectra=fixture.calspecPhotonWeightedMeanFlam;
      assert(fields(actual.calspecRelativeDifference,Object.keys(spectra)),"G191_STORAGE_CALSPEC_SET");
      const flux=expected.longRate*fixture.photflam[1]/fixture.encircledEnergy;
      for (const [name,reference] of Object.entries(spectra))
        assert(check(actual.calspecRelativeDifference[name],flux/reference-1),"G191_STORAGE_CALSPEC");
    }
  }

  return {
    beginExclusive(){
      assert.equal(state,"NEW","SATURATION_STORAGE_STATE");
      try {
        authorize();
        fs.mkdirSync(box);
        directory=fixedDirectory(box);
        fs.mkdirSync(output);
        outputIdentity=fixedDirectory(output);
        writeFresh(boundFile,bound);
        authorize();
        state="OPEN";
      } catch(error) {
        state="FAILED";
        throw error;
      }
    },
    resolveReadOnlyInput(name){
      assert.equal(state,"OPEN","SATURATION_STORAGE_STATE");
      authorizeInput();
      if(name==="manifest-scienza.json"){
        assert.equal(digest(readStable(manifest,262144)),manifestPin,"SATURATION_STORAGE_MANIFEST_CHANGED");
        return manifest;
      }
      assert(sources.has(name),"SATURATION_STORAGE_INPUT_NAME");
      const file=path.join(inputs,name), bytes=readStable(file,16384);
      assert(bytes.length===16384&&digest(bytes)===sources.get(name),"SATURATION_STORAGE_INPUT_CHANGED");
      return file;
    },
    stageExclusive(){
      state="FAILED";
      throw Error("SATURATION_STORAGE_UNEXPECTED_PLANE_WRITE");
    },
    sealExclusive(name,rawBytes,expected){
      assert.equal(state,"OPEN","SATURATION_STORAGE_STATE");
      try {
        authorize();
        const bytes=Buffer.from(rawBytes);
        assert(name==="uscite.json"&&bytes.length>0&&bytes.length<=262144&&digest(bytes)===expected,
          "SATURATION_STORAGE_SEAL_BINDING");
        validateReport(JSON.parse(bytes));
        assert.deepEqual(fs.readdirSync(output),[],"SATURATION_STORAGE_OUTPUT_SET");
        authorize();
        writeFresh(path.join(output,name),bytes);
        authorize();
        const seal=Buffer.from(JSON.stringify({schema:"BKL046_G191B2B_NUMERICAL_SEAL_V1",
          bindingSha256:digest(bound),manifestSha256:expected,cases:4}));
        writeFresh(sealFile,seal);
        authorize();
        state="SEALED";
        return {name,bytes:bytes.length,sha256:expected};
      } catch(error) {
        state="FAILED";
        throw error;
      }
    }
  };
}
module.exports={createStorage};