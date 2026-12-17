'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const vm = require('node:vm');
const {createDifferentialProducer, differentialPins} = require('./produttore.js');

const guard = fs.readFileSync('O:/BKL046-MARS-DECam-produttore-ponte-v347/gaia-guard.js');
const hash = data => crypto.createHash('sha256').update(data, 'ascii').digest('hex');
assert.equal(hash(guard), '0cb252bd4ba3ee67fae63feeB32ebc008b50bf38d50c18e637fbaF780171b5aa'.toLowerCase());
vm.runInThisContext(guard);
const arms = Object.keys(differentialPins);
const session = process.argv[2] === undefined ? 2 : Number(process.argv[2]);
assert(Number.isSafeInteger(session) && session > 0);
const gaiaPaths = [1, 2, 3, 4].map(number => 'U:/fixture/gdr3sp-1.0.0-s-0' + number + '.xpsd');
const launch = {
   nonce: 'a'.repeat(32), descriptorSha256: 'b'.repeat(64), gaiaPaths,
   scope: {operation: 'fixture-operation', request: 'fixture-request', reservation: 'fixture-reservation', session},
   stages: Object.fromEntries(arms.map(arm => [arm, {
      invocation: 'fixture-' + arm,
      spfc: {field: 'Orion', arm, inputFitsSha256: differentialPins[arm], inputFits: arm + '.fits',
             outputXisf: arm + '-calibrated.xisf'},
      mgc: {inputXisf: arm + '-calibrated.xisf', outputXisf: arm + '-model.xisf'}
   }]))
};

function fixture(fault) {
   const seen = {captures: [], models: [], replies: [], frames: []};
   const stage = number => arms[number-1];
   globalThis.Gaia = class {
      static DataRelease_3_SP = 9;
      executeGlobal() {
         this.isValid = true;
         this.databaseHasMeanSpectrumData = true;
         this.databaseFilePaths = gaiaPaths.slice();
         return true;
      }
   };
   globalThis.captureDecamSpfc = (plan, hooks) => {
      assert.equal(plan.arm, hooks.scope.arm);
      seen.captures.push(plan.arm);
      return plan.outputXisf;
   };
   globalThis.invokeDecamModel = (plan, hooks) => {
      assert.equal(plan.inputXisf, hooks.ready.path);
      seen.models.push(plan.scope.arm);
      return {scope: plan.scope, startOrdinal: 5, endOrdinal: 6,
              outcome: fault === 'no-model' ? 'NATIVE_CAUSE_UNPROVEN' : 'MODEL_READ_BACK'};
   };
   function wire(number) {
      const arm = stage(number);
      const value = JSON.stringify({descriptorSha256: launch.descriptorSha256, nonce: launch.nonce,
         schema: 'BKL046_DECAM_DIFFERENTIAL_REQUEST_V1',
         scope: {arm, field: 'Orion', invocation: launch.stages[arm].invocation, operation: launch.scope.operation,
                 request: launch.scope.request, reservation: launch.scope.reservation, session: launch.scope.session},
         sequence: number});
      return {text: value, sha256: hash(value)};
   }
   const operations = {
      readAcceptance(expected) {
         assert.equal(expected.replySha256, hash(seen.replies.at(-1)));
         return fault === 'wrong-acceptance' ? {...expected, nextArm: 'original'} : expected;
      },
      verifyAcceptance: () => fault !== 'unauthenticated-acceptance',
      readRequest(n) {
         const value = wire(n);
         return fault === 'wrong-request' ? {...value, text: value.text + ' '} : value;
      },
      hashAscii: hash,
      verifyRequest() { return !(fault === 'admission-lost' && seen.captures.length); },
      spfcHooks(scope) { return {scope}; },
      holdCalibration(scope, n, captured) {
         const pin = hash(captured);
         return {path: captured, xisfSha256: pin,
                 formatReadback: {field: scope.field, arm: fault === 'crossed-proof' ? 'gradientOnly' : scope.arm,
                    inputFitsSha256: differentialPins[scope.arm], xisfSha256: pin, pixelValuesEqual: true,
                    samplesCompared: 8376324, wcsKeywordSamples: 1089}};
      },
      mgcHooks(scope, sequence, ready) { return {scope, sequence, ready}; },
      freezeEvidence(scope, n, ready, mgc) {
         const artifacts = {calibratedImage: {sha256: ready.xisfSha256},
                            calibration: {sha256: 'd'.repeat(64)}, console: {sha256: 'e'.repeat(64)}};
         const evidence = {record: {scope: {...scope, calibratedImageSha256: ready.xisfSha256,
                              spfcReceiptSha256: artifacts.calibration.sha256},
                           consoleSha256: artifacts.console.sha256, startOrdinal: 5, endOrdinal: 6},
                           formatReadback: ready.formatReadback, nativeOutcome: mgc.outcome, testLabel: 'Orion π'};
         if (mgc.outcome === 'MODEL_READ_BACK') {
            artifacts.model = {sha256: 'f'.repeat(64)};
            evidence.modelReadback = {readWithoutNormalization: true, endOrdinal: fault === 'stale-model' ? 6 : 7,
                                      modelSha256: artifacts.model.sha256};
         }
         return {evidence, artifacts};
      },
      publishReply(n, text, digest) {
         assert.equal(hash(text), digest);
         assert(text.includes('\\u03c0'));
         seen.replies.push(text);
         return {sequence: n, arm: stage(n), replySha256: digest};
      },
      verifyPublication: () => fault !== 'publication-lost',
      sendFrame(text) {
         seen.frames.push(text);
         return fault !== 'send-lost';
      }
   };
   return {producer: createDifferentialProducer(launch, operations), seen};
}

const {producer, seen} = fixture();
for (const arm of arms) assert.equal(producer.advance(), 'MODEL_READ_BACK', arm);
assert.deepEqual(seen.models, arms);
assert.deepEqual(seen.captures, arms);
assert.throws(producer.advance, /DECAM_DIFFERENTIAL_CONSUMED/);
const negative = {
   'wrong-request': 'REQUEST',
   'crossed-proof': 'SPFC_CUSTODY',
   'admission-lost': 'ADMISSION',
   'stale-model': 'EVIDENCE',
   'publication-lost': 'PUBLICATION_UNCERTAIN',
   'send-lost': 'SEND_UNCERTAIN',
   'no-model': 'MODEL_REQUIRED',
   'wrong-acceptance': 'PARENT_ACCEPTANCE',
   'unauthenticated-acceptance': 'PARENT_ACCEPTANCE'
};
for (const [fault, reason] of Object.entries(negative)) {
   const test = fixture(fault);
   if (['no-model', 'wrong-acceptance', 'unauthenticated-acceptance'].includes(fault)) test.producer.advance();
   assert.throws(test.producer.advance, new RegExp('DECAM_DIFFERENTIAL_' + reason));
   assert.throws(test.producer.advance, /DECAM_DIFFERENTIAL_CONSUMED/);
}
console.log(JSON.stringify({frames: seen.frames, replies: seen.replies, negativeCases: Object.keys(negative)}));
