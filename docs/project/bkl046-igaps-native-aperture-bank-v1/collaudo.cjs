'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {bkl046ApertureFluxV1,runBkl046ApertureBankV1} = require('./aperture_kernel.js');

const [bundle, output] = process.argv.slice(2);
const read = name => fs.readFileSync(path.join(bundle,name));
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const json = data => Buffer.from(JSON.stringify(data)+'\n');
const manifestBytes = read('manifest-calcolo.json');
const manifest = JSON.parse(manifestBytes);
const manifestPin = sha(manifestBytes);
const bytes = read('aperture-input.ndjson');
assert.equal(sha(bytes),manifest.inputSha256);
let offset = 0;
const offsets = new Map();
for (const row of manifest.cases) {
  assert(!offsets.has(row.id));
  const end = offset + row.bytes;
  assert.equal(bytes[end-1],10);
  offsets.set(row.id,[offset,end]);
  offset = end;
}
assert.equal(offset,bytes.length);
const oracle = new Map(JSON.parse(read('oracolo.json')).map(row => [row.id,row.oracle]));
assert.equal(oracle.size,562);
const done = [];
const receipts = [];
const io = {
  readManifest(pin) {
    assert.equal(pin,manifestPin);
    return {sha256:manifestPin,value:manifest};
  },
  readCase(expected) {
    const line = bytes.subarray(...offsets.get(expected.id));
    return {bytes:line.length,sha256:sha(line),value:JSON.parse(line)};
  },
  stage(row) {
    done.push(row);
    const receipt = {id:row.id,sha256:sha(json(row))};
    receipts.push(receipt);
    return receipt;
  },
  seal(seal) {
    assert.deepEqual(seal,{caseCount:562,cases:receipts,inputManifestSha256:manifestPin});
    return {caseCount:562,sha256:sha(json(seal))};
  }
};
const context = {used:false,inputManifestSha256:manifestPin};
const seal = runBkl046ApertureBankV1(context,io);
assert.equal(seal.caseCount,562);
assert.equal(done.length,562);
let max = 0;
for (const row of done) {
  const truth = oracle.get(row.id);
  assert(truth);
  for (const [key,index] of [['fluxA',0],['fluxB',1]]) {
    const difference = Math.abs(row[key]-truth[index]);
    assert(difference<=1e-7+1e-11*Math.abs(truth[index]));
    max=Math.max(max,difference);
  }
}
assert.throws(()=>runBkl046ApertureBankV1(context,io),/IGAPS_APERTURE_CONTEXT/);
assert.throws(()=>runBkl046ApertureBankV1({used:false,inputManifestSha256:manifestPin},
  {...io,readCase(row){return {...io.readCase(row),sha256:'f'.repeat(64)};}}),/IGAPS_APERTURE_INPUT_PIN/);
assert.throws(()=>bkl046ApertureFluxV1({core:Array(49).fill(NaN),annulus:Array(248).fill(1)},248),
  /IGAPS_APERTURE_NONFINITE/);
assert.throws(()=>bkl046ApertureFluxV1({core:[1],annulus:Array(248).fill(1)},248),/IGAPS_APERTURE_LENGTH/);
const report={validatedCases:done.length, validatedApertures:done.length*2,
  maximumAbsoluteDifference:max, inputManifestSha256:manifestPin,
  oracleSha256:sha(read('oracolo.json')), resultSealSha256:seal.sha256,
  negativeControls:['reusedContext','changedCaseHash','nonfinite','wrongShape'],
  runtime:'Node offline JavaScript test',scientificClosure:false,pixInsightStarted:false};
fs.writeFileSync(path.join(output,'risultati.ndjson'),Buffer.concat(done.map(json)),{flag:'wx'});
fs.writeFileSync(path.join(output,'riepilogo.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(report));
