'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.dirname(__dirname);
const bundle = fs.readFileSync(path.join(__dirname, 'finali/libreria.js'), 'utf8');
const planFile = path.join(root, 'BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json');
const sha = value => crypto.createHash('sha256').update(value).digest('hex');
const definition = JSON.parse(fs.readFileSync(planFile, 'utf8'));
const armOrder = definition.armOrder;
const sources = Object.fromEntries(armOrder.map(arm => {
   const bytes = fs.readFileSync(path.join(process.argv[2], definition.stages[arm].spfc.inputFits));
   assert.equal(sha(bytes), definition.stages[arm].spfc.inputFitsSha256);
   return [arm, bytes];
}));
function canonical(value) {
   if (value !== null && typeof value === 'object')
      return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
   return JSON.stringify(value);
}

function fixture(fault) {
   const env = vm.createContext({console, Buffer});
   vm.runInContext(bundle, env);
   const reservation = 'a0a00000-0000-0000-0000-000000000001';
   const directory = 'O:/fixture/' + reservation + '/';
   const state = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/';
   const current = state.replace(/state\/$/, 'CURRENT.json');
   const operation = 'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
   const scope = {operation, reservation, request: 'fixture-request', session: 2};
   const descriptorSha256 = sha(fs.readFileSync(planFile));
   const nonce = '1'.repeat(32);
   const run = {...scope, nonce, descriptorSha256};
   const record = Buffer.from(JSON.stringify({protocol: 'DSG_PI_SERIAL_V1', milestone: 'BKL-046',
                    operation, reservation, coordinatorPid: 111}));
   const exactTime = '{"pid":222,"creationFiletime":134401234567890001,"callerPid":333}';
   const original = Buffer.from(exactTime);
   const currentRaw = Buffer.from('{"protocol":"DSG_PI_COMMON_COORDINATION_R4"}');
   const data = new Map([[state+'active.json', record], [state+reservation+'-acquired.json', record],
      [state+reservation+'-original.json', original], [current, currentRaw]]);
   const authority = {...scope, currentSha256: sha(currentRaw), activeSha256: sha(record),
                      originalSha256: sha(original), guardianPid: 111, parentPid: 222, callerPid: 333,
                      parentFiletime: fault === 'filetime' ? '134401234567890000' : '134401234567890001',
                      descriptorSha256};
   if (fault === 'current') data.set(current, Buffer.from('{}'));
   const stages = structuredClone(definition.stages);
   const gaiaPaths = definition.gaiaLeaves.map(leaf => 'U:/fixture/' + leaf);
   const inputs = {}, slots = {};
   for (const [index, arm] of armOrder.entries()) {
      const step = stages[arm], n = index+1;
      step.invocation = 'fixture-stage-' + n;
      step.spfc.inputFits = 'U:/fixture/' + step.spfc.inputFits;
      step.spfc.outputXisf = directory + step.spfc.outputXisf;
      step.mgc.inputXisf = step.spfc.outputXisf;
      step.mgc.outputXisf = directory + step.mgc.outputXisf;
      slots[arm] = {...scope, field: 'Orion', arm, invocation: step.invocation};
      inputs[arm] = {fits: {path: step.spfc.inputFits, byteLength: sources[arm].length, sha256: sha(sources[arm])},
         binding: {inputSha256: sha(sources[arm]), settingsSha256: '1'.repeat(64), catalogSha256: '2'.repeat(64),
            pixInsightSha256: '3'.repeat(64), configuredGaiaSha256: '4'.repeat(64),
            filterExports: {baselineCatalogSha256: '5'.repeat(64), readbackCatalogSha256: '6'.repeat(64)}}};
      data.set(step.spfc.inputFits, sources[arm]);
      data.set(directory+'stage-'+n+'-request.json', Buffer.from(JSON.stringify({descriptorSha256, nonce,
         schema: 'BKL046_DECAM_DIFFERENTIAL_REQUEST_V1', scope: JSON.parse(canonical(slots[arm])), sequence: n})));
   }
   const plan = {scope, descriptorSha256, nonce, stages, gaiaPaths};
   const seen = {captures: [], models: [], frames: [], closed: false};
   let outstanding = null, upload = null;
   env.decamPjsrFileIO = () => ({
      exists: file => data.has(file), size: file => data.get(file).length, read: file => data.get(file),
      hashBytes: sha, utf8: value => Buffer.from(value, 'utf8'),
      write(file, value) { assert(!data.has(file)); data.set(file, value); },
      move(from, to) { assert(!data.has(to)); data.set(to, data.get(from)); data.delete(from); }
   });
   env.openDecamPjsrPipe = () => ({
      close() { seen.closed = true; },
      receiveAcceptance() { assert(outstanding); const ack = outstanding; outstanding = null; return ack; },
      send(text) {
         if (upload) {
            upload.raw += text;
            if (upload.raw.length < upload.header.byteLength) return;
            assert.equal(sha(upload.raw), upload.header.replySha256);
            const {arm, sequence, replySha256} = upload.header;
            outstanding = canonical({schema: 'BKL046_DECAM_DIFFERENTIAL_REPLY_PUBLISHED_V1', arm, sequence, replySha256});
            upload = null;
            return;
         }
         const frame = JSON.parse(text);
         const {arm, sequence} = frame;
         if (frame.schema === 'BKL046_DECAM_DIFFERENTIAL_SPFC_REQUEST_V1') {
            const proof = {arm, field: 'Orion', inputFitsSha256: stages[arm].spfc.inputFitsSha256,
               xisfSha256: frame.xisfSha256, samplesCompared: 8376324, pixelValuesEqual: true,
               wcsKeywordSamples: 1089, wcsKeywordMaximumArcsec: 0};
            outstanding = canonical({schema: 'BKL046_DECAM_DIFFERENTIAL_SPFC_PROOF_V1', claimSha256: sha(text), proof});
         } else if (frame.schema === 'BKL046_DECAM_DIFFERENTIAL_REPLY_UPLOAD_V1') {
            upload = {header: frame, raw: ''};
         } else {
            assert.equal(frame.schema, 'BKL046_DECAM_DIFFERENTIAL_OUTPUT_FRAME_V1');
            seen.frames.push(arm);
            if (sequence < 3) outstanding = canonical({...run, arm, sequence, replySha256:
               fault === 'continuation' ? '0'.repeat(64) : frame.replySha256, nextArm: armOrder[sequence],
               nextSequence: sequence+1, decision: 'MODEL_REVIEWED'});
         }
      }
   });
   env.Gaia = class {
      static DataRelease_3_SP = 9;
      executeGlobal() {
         this.isValid = true; this.databaseHasMeanSpectrumData = true;
         this.databaseFilePaths = gaiaPaths.slice();
         return true;
      }
   };
   env.captureDecamSpfc = (step, hooks) => {
      hooks.assertAdmittedInput(step, step.inputFits);
      hooks.assertFreshOutput(step, step.outputXisf);
      seen.captures.push(step.arm);
      const begin = hooks.mark('SPFC_CALIBRATION_START'), end = hooks.mark('SPFC_CALIBRATION_END');
      data.set(step.outputXisf, Buffer.from('fixture SPFC ' + step.arm));
      const pin = hooks.holdSavedOutput(step, step.outputXisf);
      const proof = hooks.verifyFullProduct(step, pin);
      return hooks.publishSpfcObservation(step, pin, {formatReadback: proof,
         executeGlobal: true, isValid: true, startOrdinal: begin, endOrdinal: end,
         processSettings: {}, properties: [], xisfReadback: {endOrdinal: hooks.mark('SPFC_XISF_READBACK'), properties: []}});
   };
   env.invokeDecamModel = (step, hooks) => {
      hooks.assertAdmittedInput(step, step.inputXisf);
      hooks.assertConsoleExclusive();
      hooks.assertFreshOutput(step, step.outputXisf);
      seen.models.push(step.scope.arm);
      const begin = hooks.mark('MGC_START'), end = hooks.mark('MGC_END');
      const log = hooks.retainConsole(step, Buffer.from('fixture MGC log\n'));
      data.set(step.outputXisf, Buffer.from('fixture MGC ' + step.scope.arm));
      const pin = hooks.holdSavedModel(step, step.outputXisf);
      const model = hooks.retainModelEvidence(step, pin,
         {readWithoutNormalization: true, endOrdinal: hooks.mark('MGC_MODEL_READBACK')});
      return hooks.publishMgcEvidence(step, {scope: step.scope, startOrdinal: begin, endOrdinal: end, model, console: log,
         nativeStatus: {executeGlobal: true, isValid: true}, outcome: 'MODEL_READ_BACK'});
   };
   const launch = {plan, authority, directory, requestWaitMs: 2000, inputs,
      endpoint: '\\\\.\\pipe\\BKL046-MARS-PIPE-'+'8'.repeat(32)};
   return {run: () => env.runDecamDifferentialEntry(launch), seen};
}

const good = fixture();
assert.deepEqual(Array.from(good.run()), Array(3).fill('MODEL_READ_BACK'));
assert.deepEqual(good.seen.frames, armOrder);
assert(good.seen.closed);
for (const [fault, reason] of [['filetime','DECAM_ENTRY_RUNTIME_RECORD_SCOPE'], ['current','DECAM_ENTRY_RUNTIME_CURRENT_PIN'],
                               ['continuation','DECAM_DIFFERENTIAL_PIPE_ACCEPTANCE_BINDING']]) {
   const item = fixture(fault);
   assert.throws(item.run, new RegExp(reason));
   assert.equal(item.seen.models.length, fault === 'continuation' ? 1 : 0);
}
console.log(JSON.stringify({stagesWired: good.seen.frames, rejected: ["filetime", "current", "continuation"],
   nativeAPIsSimulated: true, canonicalAdmissionRequested: false, pixInsightStarted: false}));
