'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const {execFileSync} = require('node:child_process');
const path = require('node:path');
const {bindDifferentialPipe} = require('./ponte.js');
const producerFolder = '../BKL046-MARS-DECam-Produttore-Differenziale-20261209';
const {differentialFrame, differentialPins} = require(producerFolder + '/produttore.js');
const sha = value => crypto.createHash('sha256').update(value, 'ascii').digest('hex');
function canonical(value) {
   if (value !== null && typeof value === 'object')
      return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
   return JSON.stringify(value);
}
const session = Number(process.argv[2]);
assert(Number.isSafeInteger(session) && session > 0);
const rawProducer = JSON.parse(execFileSync(process.execPath, [path.join(__dirname, producerFolder, 'collaudo.cjs'),
                                    String(session)], {encoding: 'utf8'}));
const arms = Object.keys(differentialPins);
const scope = JSON.parse(rawProducer.replies[0]).scope;
const plan = {scope: {operation: scope.operation, request: scope.request, reservation: scope.reservation, session},
              nonce: 'a'.repeat(32), descriptorSha256: 'b'.repeat(64),
              stages: Object.fromEntries(arms.map(arm => [arm, {invocation: 'fixture-' + arm}]))};
const run = {...plan.scope, nonce: plan.nonce, descriptorSha256: plan.descriptorSha256};

function trial(fault) {
   const events = [], replies = [];
   const client = bindDifferentialPipe(plan, {
      send(text) { events.push({write: Buffer.from(text, 'ascii').toString('hex')}); },
      receiveAcceptance() {
         const next = replies.shift();
         events.push({read: Buffer.from(next.length.toString(16).padStart(4, '0')+next, 'ascii').toString('hex')});
         return next;
      }
   }, sha, () => fault !== 'admission', differentialFrame, differentialPins);

   function reject(fn, reason) {
      assert.throws(fn, new RegExp('DECAM_DIFFERENTIAL_PIPE_' + reason));
   }
   let prior = null;
   const stages = [];
   for (const [index, arm] of arms.entries()) {
      const step = index+1;
      const text = rawProducer.replies[index], reply = JSON.parse(text), slot = reply.scope;
      const product = reply.artifacts.calibratedImage.sha256;
      if (prior) {
         const expected = {...run, arm: prior.arm, sequence: index, replySha256: prior.digest,
                           nextArm: arm, nextSequence: step, decision: 'MODEL_REVIEWED'};
         replies.push(canonical(fault === 'stale-acceptance' ? {...expected, replySha256: '0'.repeat(64)} : expected));
         if (fault === 'stale-acceptance') {
            reject(() => client.readAcceptance(expected), 'ACCEPTANCE_BINDING');
            return [];
         }
         const ack = client.readAcceptance(expected);
         assert.equal(client.verifyAcceptance({...ack}, expected), false);
         assert.equal(client.verifyAcceptance(ack, expected), true);
      }
      const size = 123*step;
      const claim = canonical({...run, ...slot, schema: 'BKL046_DECAM_DIFFERENTIAL_SPFC_REQUEST_V1',
                               sequence: step, byteLength: size, xisfSha256: product});
      const proof = {arm: fault === 'crossed-proof' ? 'gradientOnly' : arm, field: 'Orion',
                     inputFitsSha256: differentialPins[arm], xisfSha256: product,
                     samplesCompared: 8376324, wcsKeywordSamples: 1089, wcsKeywordMaximumArcsec: 0,
                     pixelValuesEqual: true};
      replies.push(canonical({schema: 'BKL046_DECAM_DIFFERENTIAL_SPFC_PROOF_V1', claimSha256: sha(claim), proof}));
      const verify = () => client.verifySpfc(slot, step,
         {arm, field: 'Orion', inputFitsSha256: differentialPins[arm]}, {sha256: product}, size);
      if (fault === 'crossed-proof' || fault === 'admission') {
         reject(verify, fault === 'admission' ? 'ADMISSION' : 'SPFC_PROOF');
         reject(verify, 'SPFC_SCOPE');
         return [];
      }
      assert.deepEqual(verify(), proof);
      const replySha = sha(text);
      const ack = {schema: 'BKL046_DECAM_DIFFERENTIAL_REPLY_PUBLISHED_V1', arm, sequence: step,
                   replySha256: fault === 'wrong-publication' ? '0'.repeat(64) : replySha};
      replies.push(canonical(ack));
      if (fault === 'wrong-publication') {
         reject(() => client.publishReply(step, text, replySha), 'PUBLICATION_ACK');
         reject(() => client.publishReply(step, text, replySha), 'PUBLICATION');
         return [];
      }
      const accepted = client.publishReply(step, text, replySha);
      assert.equal(client.verifyPublication(text, accepted), true);
      assert.equal(client.sendFrame(rawProducer.frames[index]), true);
      prior = {arm, digest: replySha};
      stages.push({arm, requestSha256: reply.requestSha256, proof});
   }
   assert.equal(replies.length, 0);
   return {events, stages};
}

const faults = ['crossed-proof', 'admission', 'wrong-publication', 'stale-acceptance'];
for (const fault of faults) trial(fault);
console.log(JSON.stringify({run, ...trial(), negativeCases: faults}));
