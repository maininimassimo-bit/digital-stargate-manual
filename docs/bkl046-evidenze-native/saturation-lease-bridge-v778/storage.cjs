'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');


const manifestPin="5f84d7d057dc8b731e2239a64b5eea8cee86594531372f2aa9fccf803ebd3dd3";
const schema="bkl046-saturation-repair-metrics-v1";
const methods=["long_only","core_only","trail_hard","trail_taper_two","trail_taper_three"];
const numeric=["apertureRelativeError","coreRmsRelativeToReferencePeak","boundaryGradientRmsRelativeToReferencePeak"];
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
  assert.equal(fixture.scenarios.length,32,"SATURATION_STORAGE_FIXTURE_COUNT");
  const sources=new Map();
  for (const row of fixture.scenarios) {
    for(const entry of [...row.guideReferenceLong,row.support,row.aperture,row.trailBoundary,...Object.values(row.weights)]) {
      assert(/^plane-\d{3}\.f32$/.test(entry.name)&&hex.test(entry.sha256),"SATURATION_STORAGE_PLANE_ID");
      if(sources.has(entry.name)) assert.equal(entry.sha256,sources.get(entry.name));
      sources.set(entry.name,entry.sha256);
    }
  }
  assert.equal(sources.size,49,"SATURATION_STORAGE_INPUT_COUNT");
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
    assert(report.schema===schema&&report.fixtureSha256===manifestPin&&report.cases===32&&
      report.checks===160&&report.apertureRefusals===2&&Number.isFinite(report.maximumMetricDifference)&&
      report.maximumMetricDifference>=0&&report.maximumMetricDifference<=1e-5&&
      Array.isArray(report.rows)&&report.rows.length===32,"SATURATION_STORAGE_INVENTORY");
    let refusals=0, maximum=0;
    for(const [i,row] of report.rows.entries()){
      const expected=fixture.scenarios[i];
      assert.deepEqual(row.pixel,expected.pixel,"SATURATION_STORAGE_WRONG_PIXEL");
      assert.deepEqual(row.roots,expected.roots,"SATURATION_STORAGE_WRONG_EXPOSURES");
      assert.deepEqual(Object.keys(row.methods).sort(),[...methods].sort(),"SATURATION_STORAGE_METHOD_SET");
      for(const method of methods){
        const result=row.methods[method], reference=expected.expected[method];
        assert.equal(result.status,reference.status,"SATURATION_STORAGE_METHOD_STATUS");
        if(result.status==="OK"){
          for(const key of ["peakCount","referencePeakCount"])
            assert.equal(result[key],reference[key],"SATURATION_STORAGE_PEAK_COUNT");
          for(const key of numeric){
            assert(Number.isFinite(result[key]),"SATURATION_STORAGE_NONFINITE_METRIC");
            maximum=Math.max(maximum,Math.abs(result[key]-reference[key]));
          }
        } else {
          assert.equal(result.status,"REPLACEMENT_SUPPORT_DQ","SATURATION_STORAGE_REFUSAL");
          ++refusals;
        }
      }
    }
    assert(refusals===2&&maximum<=1e-5&&maximum===report.maximumMetricDifference,
      "SATURATION_STORAGE_METRIC_MISMATCH");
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
        const seal=Buffer.from(JSON.stringify({schema:"BKL046_SATURATION_NUMERICAL_SEAL_V1",
          bindingSha256:digest(bound),manifestSha256:expected,cases:32,checks:160,apertureRefusals:2}));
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