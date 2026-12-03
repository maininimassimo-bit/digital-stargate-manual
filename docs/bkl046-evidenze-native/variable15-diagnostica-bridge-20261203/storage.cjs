'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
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



const fixturePin="47581e2337bd18aa047e7bd95bfb796f98da930a770d426ee5e16cf005a90728";
const predictionPin="39b7f163edda34ccfa0ecb8e49282a8e26e7422101e181ee19086068791d72c8";
const manifestPin="1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec";
const kit=path.normalize("O:/BKL046-Variable15-bound-20261203");
const tag=Buffer.from("DSGCFA01");
const axis=[16,17,23,24,28,29,30,31,34,41];
const coordinates=axis.flatMap(x=>axis.map(y=>[x,y]));
const namePattern=/^(?:inputs|sidecars)\/[A-Za-z0-9._-]+\.(?:xisf|xdrz)$/;

function validatePacked(bytes,plan){
  assert(bytes.length>172812&&bytes.length<=262144&&bytes.subarray(0,8).equals(tag),"CFA_PACKED_HEADER");
  const size=bytes.readUInt32LE(8);
  assert(size>0&&size<=65536&&bytes.length===12+size+172800,"CFA_PACKED_EXTENT");
  const ascii=bytes.subarray(12,12+size);
  assert(ascii.every(byte=>byte>=32&&byte<=126),"CFA_PACKED_ASCII");
  const meta=JSON.parse(ascii);
  assert(meta.schema==="BKL046_CFA_PACKED_V1"&&meta.fixtureSha256===fixturePin&&
    meta.predictionPayloadSha256===predictionPin&&meta.bindingSha256===manifestPin&&
    meta.build===1719,"CFA_PACKED_BINDING");
  assert.deepEqual(meta.coordinates,coordinates,"CFA_PACKED_COORDINATES");
  assert(Array.isArray(meta.cases)&&meta.cases.length===72,"CFA_PACKED_CASES");
  for (const [i,row] of meta.cases.entries()){
    const item=plan[i];
    const expected=[item.pattern,item.scene,item.geometry].join("/");
    const kernel=item.kernel==="Square"?"Square":item.useLUT?"Variable15/LUT":"Variable15/direct";
    assert(row.case===expected&&row.configuration===kernel&&hex.test(row.parametersSha256),"CFA_PACKED_CASE_ID");
  }
  for (let offset=12+size;offset<bytes.length;offset+=8){
    const w=bytes.readFloatLE(offset),v=bytes.readFloatLE(offset+4);
    assert(Number.isFinite(w)&&w>=0&&Number.isFinite(v)&&(w>1e-7||v===0),"CFA_PACKED_VALUE");
  }
}


const DIAG_CHUNK=15376;
const DIAG_LIMIT=2097152;

function checkDiagnosticsAgainstPacked(diag,bytes){
  const n=bytes.readUInt32LE(8), meta=JSON.parse(bytes.subarray(12,12+n));
  assert.deepEqual(diag.coordinates,meta.coordinates,"CFA_DIAG_COORDINATES");
  let offset=12+n;
  for(const [i,row] of diag.cases.entries()){
    const expected=meta.cases[i];
    assert(row.state==="OBSERVED"&&row.case===expected.case&&
      row.configuration===expected.configuration&&typeof row.parametersBefore==="string"&&
      digest(Buffer.from(row.parametersBefore))===expected.parametersSha256&&
      Array.isArray(row.samples)&&row.samples.length===100,"CFA_DIAG_CASE");
    for(const pixel of row.samples){
      assert(pixel.length===3,"CFA_DIAG_CHANNELS");
      for(const pair of pixel){
        const w=bytes.readFloatLE(offset), v=bytes.readFloatLE(offset+4);
        assert(pair.length===2&&pair[0]===w&&pair[1]===(w>1e-7?v:null),"CFA_DIAG_SAMPLE");
        offset+=8;
      }
    }
  }
  assert.equal(offset,bytes.length,"CFA_DIAG_LENGTH");
}
function createStorage({root,admission,verifyCurrent}){
  const {requestId,reservation,subjectSha256,admissionBindingSha256,pid,creationFiletime}=admission;
  assert(uuid.test(requestId)&&uuid.test(reservation)&&hex.test(subjectSha256)&&
    hex.test(admissionBindingSha256)&&Number.isSafeInteger(pid)&&pid>0&&
    typeof creationFiletime==="string"&&/^[1-9][0-9]{14,19}$/.test(creationFiletime)&&
    typeof verifyCurrent==="function","CFA_STORAGE_BINDING_FIELDS");
  assert.notEqual(root,kit,"CFA_STORAGE_SHARED_ROOT");
  const binding=Object.freeze({requestId,reservation,subjectSha256,admissionBindingSha256,
    pid,creationFiletime,inputManifestSha256:manifestPin});
  const rootIdentity=fixedDirectory(root), kitIdentity=fixedDirectory(kit);
  const inputDirs=["inputs","sidecars"].map(name=>path.join(kit,name));
  const inputIds=inputDirs.map(fixedDirectory);
  const manifest=path.join(kit,"binding.json");
  const source=readStable(manifest,262144);
  assert.equal(digest(source),manifestPin,"CFA_STORAGE_MANIFEST_HASH");
  const fixture=JSON.parse(source);
  const pins=fixture.files;
  assert(fixture.fixtureSha256===fixturePin&&Object.keys(pins).length===148,"CFA_STORAGE_FIXTURE");
  for(const [name,info] of Object.entries(pins))
    assert((namePattern.test(name)||["protocollo.json","manifest.json","casi.json"].includes(name))&&
      hex.test(info.sha256)&&Number.isSafeInteger(info.bytes)&&info.bytes>0&&info.bytes<=262144,"CFA_STORAGE_INPUT_PIN");
  const box=path.join(root,requestId), output=path.join(box,"numerical");
  const boundFile=path.join(box,"binding.json"), sealFile=path.join(box,"numerical-seal.json");
  const bound=Buffer.from(JSON.stringify(binding));
  let directory,outputIdentity,state="NEW";
  const diagDir=path.join(box,"diagnostics-chunks"), diagPath=path.join(box,"diagnostics.json");
  const diagSeal=path.join(box,"diagnostics-seal.json");
  let diagnosticIdentity,diagnosticPin;
  const chunkPins=[];
  const chunkName=i=>"diagnostica-"+String(i).padStart(3,"0");

  function authorize(){
    const current=verifyCurrent(binding);
    assert(current&&Object.keys(binding).every(key=>current[key]===binding[key]),"CFA_STORAGE_NOT_CURRENT");
    sameDirectory(root,rootIdentity);
    sameDirectory(kit,kitIdentity);
    for(const [i,dir] of inputDirs.entries()) sameDirectory(dir,inputIds[i]);
    assert(readStable(manifest,262144).equals(source),"CFA_STORAGE_MANIFEST_CHANGED");
    if(directory){
      sameDirectory(box,directory);
      sameDirectory(output,outputIdentity);
      assert(readStable(boundFile,2048).equals(bound),"CFA_STORAGE_BINDING_READBACK");
    }
  }

  function readInput(name){
    assert(Object.hasOwn(pins,name),"CFA_STORAGE_INPUT_NAME");
    const pin=pins[name], file=path.join(kit,name), raw=readStable(file,pin.bytes);
    assert(raw.length===pin.bytes&&digest(raw)===pin.sha256,"CFA_STORAGE_INPUT_CHANGED");
    return raw;
  }

  function allInputs(){
    for(const name of Object.keys(pins)) readInput(name);
  }

  return {
    beginExclusive(){
      assert.equal(state,"NEW","CFA_STORAGE_STATE");
      try{
        authorize();
        allInputs();
        fs.mkdirSync(box);
        directory=fixedDirectory(box);
        fs.mkdirSync(output);
        outputIdentity=fixedDirectory(output);
        writeFresh(boundFile,bound);
        authorize();
        state="OPEN";
      }catch(error){state="FAILED";throw error;}
    },
    resolveReadOnlyInput(name){
      assert.equal(state,"OPEN","CFA_STORAGE_STATE");
      authorize();
      assert.equal(name,"casi.json","CFA_STORAGE_RESOLVE_SCOPE");
      readInput(name);
      return path.join(kit,name);
    },
    stageExclusive(name,rawBytes,expected){
      assert.equal(state,"OPEN","CFA_STORAGE_STATE");
      try{
        authorize();
        assert(!diagnosticIdentity || diagnosticPin===undefined,"CFA_DIAG_ALREADY_FINAL");
        const bytes=Buffer.from(rawBytes);
        assert(bytes.length===DIAG_CHUNK&&digest(bytes)===expected,"CFA_DIAG_FRAME");
        if(!diagnosticIdentity){
          fs.mkdirSync(diagDir);
          diagnosticIdentity=fixedDirectory(diagDir);
        }
        sameDirectory(diagDir,diagnosticIdentity);
        if(name==="diagnostica-indice"){
          const indexEnd=bytes.indexOf(0);
          assert(indexEnd>0&&bytes.subarray(indexEnd).every(n=>n===0),"CFA_DIAG_INDEX_PADDING");
          const config=JSON.parse(bytes.subarray(0,indexEnd).toString("ascii"));
          assert(Number.isSafeInteger(config.bytes)&&config.bytes>0&&config.bytes<=DIAG_LIMIT&&
            hex.test(config.sha256)&&config.chunks===chunkPins.length&&
            config.chunks===Math.ceil(config.bytes/DIAG_CHUNK),"CFA_DIAG_INDEX");
          const raw=Buffer.concat(chunkPins.map((pin,i)=>{
            const data=readStable(path.join(diagDir,chunkName(i)),DIAG_CHUNK);
            assert(data.length===DIAG_CHUNK&&digest(data)===pin,"CFA_DIAG_CHUNK_CHANGED");
            return data;
          }));
          assert(raw.subarray(config.bytes).every(n=>n===0),"CFA_DIAG_PADDING");
          const exact=raw.subarray(0,config.bytes);
          assert(digest(exact)===config.sha256,"CFA_DIAG_DIGEST");
          const doc=JSON.parse(exact);
          assert(doc.schema==="BKL046_CFA_SAMPLED_OUTPUTS_V1"&&doc.fixtureSha256===fixturePin&&
            doc.predictionPayloadSha256===predictionPin&&doc.bindingSha256===manifestPin&&doc.build===1719&&
            Array.isArray(doc.cases)&&doc.cases.length===72,"CFA_DIAG_SCHEMA");
          writeFresh(diagPath,exact);
          authorize();
          writeFresh(diagSeal,Buffer.from(JSON.stringify({schema:"BKL046_VARIABLE15_DIAGNOSTICS_V1",
            bindingSha256:digest(bound),bytes:exact.length,sha256:config.sha256,chunks:config.chunks})));
          diagnosticPin=config.sha256;
          authorize();
          return {name,bytes:exact.length,sha256:diagnosticPin};
        }
        assert(name===chunkName(chunkPins.length)&&chunkPins.length<Math.ceil(DIAG_LIMIT/DIAG_CHUNK),
          "CFA_DIAG_ORDER");
        writeFresh(path.join(diagDir,name),bytes);
        authorize();
        chunkPins.push(expected);
        return {name,bytes:bytes.length,sha256:expected};
      }catch(error){state="FAILED";throw error;}
    },
    sealExclusive(name,rawBytes,expected){
      assert.equal(state,"OPEN","CFA_STORAGE_STATE");
      try{
        authorize();
        allInputs();
        const bytes=Buffer.from(rawBytes);
        assert(name==="uscite.bin"&&digest(bytes)===expected,"CFA_STORAGE_SEAL_BINDING");
        validatePacked(bytes,JSON.parse(readInput("casi.json")));
        assert(diagnosticPin!==undefined,"CFA_DIAG_REQUIRED");
        const diagnostics=readStable(diagPath,DIAG_LIMIT);
        assert(digest(diagnostics)===diagnosticPin,"CFA_DIAG_CHANGED");
        checkDiagnosticsAgainstPacked(JSON.parse(diagnostics),bytes);
        assert.deepEqual(fs.readdirSync(output),[],"CFA_STORAGE_OUTPUT_SET");
        authorize();
        writeFresh(path.join(output,name),bytes);
        authorize();
        const seal=Buffer.from(JSON.stringify({schema:"BKL046_VARIABLE15_NUMERICAL_SEAL_V1",
          bindingSha256:digest(bound),manifestSha256:expected,cases:72}));
        writeFresh(sealFile,seal);
        authorize();
        state="SEALED";
        return {name,bytes:bytes.length,sha256:expected};
      }catch(error){state="FAILED";throw error;}
    }
  };
}
module.exports={createStorage};
