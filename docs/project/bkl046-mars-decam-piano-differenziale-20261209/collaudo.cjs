'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const root = path.dirname(__dirname);
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
function load(file, pin) {
   const bytes = fs.readFileSync(file);
   assert.equal(digest(bytes), pin);
   vm.runInThisContext(bytes.toString('utf8'));
}
const definition = JSON.parse(fs.readFileSync(path.join(__dirname, 'piano.json'), 'utf8'));
assert.equal(definition.reviewed, false);
assert.equal(definition.admissionRequested, false);
const producer = 'BKL046-MARS-DECam-Produttore-Differenziale-20261209/produttore.js';
const producerPath = path.join(root, producer);
assert.equal(digest(fs.readFileSync(producerPath)), definition.codeSha256[producer]);
const {createDifferentialProducer, differentialPins} = require(producerPath);
load('O:/BKL046-MARS-DECam-produttore-ponte-v347/gaia-guard.js',
   '0cb252bd4ba3ee67fae63feeb32ebc008b50bf38d50c18e637fbaf780171b5aa');
load('O:/BKL046-MARS-DECam-MGC-riscontro-v1/configura-mgc.js',
   '2a5968ef55f32f620df4c9b47d91d3fa2038ea5edbf810c8f9ae2377a4d6bcc1');
globalThis.Gaia = class { static DataRelease_3_SP = 9; };
const gaiaPaths = definition.gaiaLeaves.map(leaf => 'U:/fixture/' + leaf);
const stages = structuredClone(definition.stages);
const samplesSeen = new Set();
for (const [index, arm] of definition.armOrder.entries()) {
   const item = stages[arm];
   assert.equal(item.sequence, index+1);
   assert.equal(item.spfc.inputFitsSha256, differentialPins[arm]);
   assert.equal(item.spfc.samples.length, 5);
   samplesSeen.add(JSON.stringify(item.spfc.samples));
   item.invocation = 'fixture-stage-' + item.sequence;
   const step = item.mgc;
   const names = ['command', 'verbosity', 'inputFilePath', 'outputFilePath', 'gradientScale',
      'autoScaleFactors', 'enforceFieldLimits', 'allowMARSMosaics', 'edgeCorrection', 'useMARSDatabase',
      'marsDatabaseFiles', 'grayMARSFilter'];
   const shape = Object.fromEntries(names.map(name => [name, null]));
   const process = configureReferenceModel(shape, step.inputXisf, step.outputXisf, step.databaseTable, step.step);
   assert.equal(process.grayMARSFilter, 'R');
   assert.equal(process.gradientScale, 1024);
   assert.deepEqual(process.marsDatabaseFiles, [[true, definition.mars.leaf]]);
}
assert.equal(samplesSeen.size, 3);
const candidate = {
   scope: {operation: 'fixture', reservation: 'fixture', session: 2, request: 'fixture'},
   nonce: 'a'.repeat(32), descriptorSha256: 'b'.repeat(64), stages, gaiaPaths
};
assert.equal(typeof createDifferentialProducer(candidate, {}).advance, 'function');
const badPin = structuredClone(candidate);
badPin.stages.gradientOnly.spfc.inputFitsSha256 = differentialPins.original;
assert.throws(() => createDifferentialProducer(badPin, {}), /DECAM_DIFFERENTIAL_STAGE/);
const collision = structuredClone(candidate);
collision.stages.gradientOnly.mgc.outputXisf = collision.stages.original.mgc.outputXisf;
assert.throws(() => createDifferentialProducer(collision, {}), /DECAM_DIFFERENTIAL_PLAN_OUTPUTS/);
console.log(JSON.stringify({armDefinitionsAccepted: 3, distinctSentinelSets: samplesSeen.size,
   negativeCases: 2, admissionRequested: false, nativeExecutions: 0}));
