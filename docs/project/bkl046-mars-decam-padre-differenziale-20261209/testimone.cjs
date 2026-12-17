'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const vm = require('node:vm');
const {createDifferentialProducer, differentialFrame, differentialPins} =
   require('../BKL046-MARS-DECam-Produttore-Differenziale-20261209/produttore.js');
const {bindDifferentialPipe} = require('../BKL046-MARS-DECam-Pipe-PJSR-Differenziale-20261209/ponte.js');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function canonical(value) {
   if (value !== null && typeof value === 'object')
      return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
   return JSON.stringify(value);
}
const files = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const definition = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const original = fs.readFileSync('O:/BKL046-MARS-DECam-produttore-ponte-v347/gaia-guard.js');
assert.equal(sha(original), '0cb252bd4ba3ee67fae63feeb32ebc008b50bf38d50c18e637fbaf780171b5aa');
vm.runInThisContext(original.toString('utf8'));

const stages = definition.stages;
const arms = definition.armOrder;
const gaiaPaths = definition.gaiaLeaves.map(leaf => 'U:/fixture/' + leaf);
for (const arm of arms) stages[arm].invocation = files[arm].slot.invocation;
const scope = JSON.parse(process.argv[4]);
const {nonce, descriptorSha256, ...sessionScope} = scope;
const plan = {scope: sessionScope, nonce, descriptorSha256, stages, gaiaPaths};
globalThis.Gaia = class {
   static DataRelease_3_SP = 9;
   executeGlobal() {
      this.isValid = true;
      this.databaseHasMeanSpectrumData = true;
      this.databaseFilePaths = gaiaPaths.slice();
      return true;
   }
};

const events = [], requests = {};
let pending = null;
const pipe = bindDifferentialPipe(plan, {
   send(text) { events.push({writeHex: Buffer.from(text, 'ascii').toString('hex')}); },
   receiveAcceptance() {
      assert.equal(typeof pending, 'string');
      const next = pending;
      pending = null;
      events.push({readJSON: next});
      return next;
   }
}, sha, () => true, differentialFrame, differentialPins);

globalThis.captureDecamSpfc = (stage, hooks) => {
   const specimen = files[stage.arm];
   const {slot, refs, proof} = specimen;
   const image = refs.calibratedImage;
   assert.equal(hooks.slot.arm, slot.arm);
   const claim = canonical({...scope, ...slot, schema: 'BKL046_DECAM_DIFFERENTIAL_SPFC_REQUEST_V1',
                            sequence: hooks.number, byteLength: image.byteLength, xisfSha256: image.sha256});
   pending = canonical({schema: 'BKL046_DECAM_DIFFERENTIAL_SPFC_PROOF_V1', claimSha256: sha(claim), proof});
   return pipe.verifySpfc(slot, hooks.number, stage, {sha256: image.sha256}, image.byteLength);
};
globalThis.invokeDecamModel = (stage, hooks) => {
   assert.equal(hooks.ready.path, stage.inputXisf);
   return {scope: stage.scope, startOrdinal: 5, endOrdinal: 6, outcome: "MODEL_READ_BACK"};
};

const producer = createDifferentialProducer(plan, {
   hashAscii: sha,
   verifyRequest: (slot, n, digest) => n === stages[slot.arm].sequence && digest === requests[slot.arm],
   readRequest(n) {
      const slot = files[arms[n-1]].slot;
      const text = JSON.stringify({descriptorSha256, nonce, schema: 'BKL046_DECAM_DIFFERENTIAL_REQUEST_V1',
                                   scope: Object.fromEntries(Object.keys(slot).sort().map(key => [key, slot[key]])),
                                   sequence: n});
      requests[slot.arm] = sha(text);
      return {text, sha256: requests[slot.arm]};
   },
   spfcHooks: (slot, number) => ({slot, number}),
   holdCalibration(slot, n, proof) {
      return {path: stages[slot.arm].spfc.outputXisf, formatReadback: proof,
              xisfSha256: files[slot.arm].refs.calibratedImage.sha256};
   },
   mgcHooks: (_slot, _sequence, ready) => ({ready}),
   freezeEvidence(slot) {
      const {refs, evidence} = files[slot.arm];
      return {artifacts: refs, evidence};
   },
   publishReply(n, text, digest) {
      pending = canonical({schema: 'BKL046_DECAM_DIFFERENTIAL_REPLY_PUBLISHED_V1',
                           arm: arms[n-1], sequence: n, replySha256: digest});
      return pipe.publishReply(n, text, digest);
   },
   verifyPublication: pipe.verifyPublication,
   sendFrame: pipe.sendFrame,
   readAcceptance(expected) {
      pending = canonical(expected);
      return pipe.readAcceptance(expected);
   },
   verifyAcceptance: pipe.verifyAcceptance
});
for (const arm of arms) assert.equal(producer.advance(), "MODEL_READ_BACK", arm);
assert.equal(pending, null);
console.log(JSON.stringify({events, requests}));
