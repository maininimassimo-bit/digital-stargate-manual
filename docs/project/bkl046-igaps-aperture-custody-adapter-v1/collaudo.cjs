'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {PassThrough} = require('node:stream');
const {createApertureCustody} = require('./aperture_store.cjs');
const {serveAperturePipe} = require('./aperture_endpoint.cjs');
const {openIgapsApertureStream} = require('./aperture_stream.js');
const [inputRoot, lab] = process.argv.slice(2);
const kernelPath = path.join(inputRoot,'aperture_kernel.js');
const sha = raw=>crypto.createHash('sha256').update(raw).digest('hex');
assert.equal(sha(fs.readFileSync(kernelPath)),'52105dfc1ea125a828630414f7cb8f79a620b52694785e807f6ed225cbf4b7fc');
const {runBkl046ApertureBankV1} = require(kernelPath);
const expected = new Map(fs.readFileSync(path.join(inputRoot,'risultati.ndjson'),'utf8').trim().split('\n')
  .map(line=>[JSON.parse(line).id,Buffer.from(line+'\n')]));
const binding = Object.freeze({operation:'BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001',
  requestId:'10000000-1000-4000-9000-000000000001',reservation:'20000000-2000-4000-9000-000000000001',
  subjectSha256:'a'.repeat(64),admissionBindingSha256:'b'.repeat(64),
  inputManifestSha256:'d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f',
  pid:4512,creationFiletime:'134400000010000001'});

function fixture(mode) {
  const outputRoot=path.join(lab,mode);
  fs.mkdirSync(outputRoot);
  const run=path.join(outputRoot,binding.requestId);
  let valid=true, checks=0;
  const config={inputRoot,outputRoot,binding,verifyCurrent() {
    checks++;
    return valid?binding:null;
  }};
  return {config,run,lose:()=>{valid=false;},checks:()=>checks};
}

function makeProcess(answer) {
  let parts=[];
  return {
    isRunning:true,
    set stdin(frame) {
      assert(parts.length===0 && frame.endsWith('\n'));
      const reply=answer(frame.slice(0,-1))+'\n';
      parts=[reply.slice(0,7),reply.slice(7)];
    },
    get stdout() {return parts.shift();},
    waitForDataAvailable() {return parts.length>0;}
  };
}

async function main() {
  const happy=fixture('complete');
  const answer=createApertureCustody(happy.config);
  const ui=openIgapsApertureStream(makeProcess(answer),binding,18000);
  const seal=runBkl046ApertureBankV1({used:false,inputManifestSha256:binding.inputManifestSha256},ui);
  const sealed=fs.readFileSync(path.join(happy.run,'aperture-seal.json'));
  assert.equal(sha(sealed),seal.sha256);
  const record=JSON.parse(sealed);
  assert.equal(record.releaseAuthorized,false);
  assert.equal(record.caseCount,562);
  for(const item of record.cases) {
    const got=fs.readFileSync(path.join(happy.run,item.id+'.json'));
    assert(got.equals(expected.get(item.id)));
    assert.equal(sha(got),item.sha256);
  }
  assert.throws(()=>ui.readCase({}),/IGAPS_APSTORE_TERMINAL/);

  const edited=fixture('altered-output');
  const editor=openIgapsApertureStream(makeProcess(createApertureCustody(edited.config)),binding);
  assert.throws(()=>runBkl046ApertureBankV1({used:false,inputManifestSha256:binding.inputManifestSha256},
    {...editor,seal(receipt) {
      fs.appendFileSync(path.join(edited.run,receipt.cases[0].id+'.json'),' ');
      return editor.seal(receipt);
    }}),/IGAPS_APSTORE_RESULT_CHANGED/);
  assert(!fs.existsSync(path.join(edited.run,'aperture-seal.json')));

  const lost=fixture('lost-lease');
  const broken=openIgapsApertureStream(makeProcess(createApertureCustody(lost.config)),binding);
  const descriptor=broken.readManifest(binding.inputManifestSha256).value;
  broken.readCase(descriptor.cases[0]);
  lost.lose();
  assert.throws(()=>broken.stage({id:descriptor.cases[0].id,fluxA:1,fluxB:2}),/IGAPS_APSTORE_LEASE/);
  assert.equal(fs.readdirSync(lost.run).length,1);
  assert.throws(()=>broken.stage({id:descriptor.cases[0].id,fluxA:1,fluxB:2}),/IGAPS_STORAGE_STREAM_POISONED/);

  const foreign=fixture('foreign-request');
  const falseBinding={...binding,reservation:'20000000-2000-4000-9000-000000000007'};
  assert.throws(()=>openIgapsApertureStream(makeProcess(createApertureCustody(foreign.config)),falseBinding),
    /IGAPS_APSTORE_BINDING/);
  assert(!fs.existsSync(foreign.run));

  const outOfOrder=fixture('out-of-order');
  const stream=openIgapsApertureStream(makeProcess(createApertureCustody(outOfOrder.config)),binding);
  const manifest=stream.readManifest(binding.inputManifestSha256).value;
  assert.throws(()=>stream.readCase(manifest.cases[1]),/IGAPS_APSTORE_CASE_PIN/);
  assert(!fs.existsSync(path.join(outOfOrder.run,'aperture-seal.json')));

  const partial=fixture('partial-pipe');
  const input=new PassThrough(), output=new PassThrough();
  output.resume();
  const pending=serveAperturePipe({input,output,config:partial.config});
  const message=Buffer.from(JSON.stringify({seq:1,action:'OPEN',arguments:binding})+'\n');
  input.write(message.subarray(0,9));
  input.end(message.subarray(9));
  await assert.rejects(pending,/IGAPS_APPIPE_INCOMPLETE/);
  assert(!fs.existsSync(partial.run));

  const report={verifiedCases:562,fluxesCompared:1124,bytesEqualToPriorOfflineResult:true,
    readbackSealSha256:seal.sha256,leaseChecks:happy.checks(),releaseAuthorized:false,
    negatives:['alteredOutput','lostLease','foreignRequest','wrongCaseOrder','incompletePipe','sealedStreamReuse'],
    externalProcessEmulated:true,registryFixture:true,canonicalAdmissionRequested:false,pixInsightStarted:false};
  fs.writeFileSync(path.join(lab,'riepilogo.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify(report));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
