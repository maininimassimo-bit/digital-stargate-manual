'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {spawn} = require('node:child_process');
const {OriginalParentChannel} = require('./candidato/probe_parent_channel_r2.cjs');
const {makeParser} = require('./candidato/probe_passive_parser.cjs');

async function main() {
  const scope = {
    operationRef: 'c'.repeat(32), sessionNonce: 'd'.repeat(32),
    planSha256: 'e'.repeat(64), implementationSha256: 'f'.repeat(64),
  };
  const child = spawn(process.argv[2], [
    '-I', '-B', '-S', path.join(__dirname, 'collauda-canale.py'), '--pipe',
  ], {stdio: ['pipe', 'pipe', 'pipe']});
  const owner = new OriginalParentChannel(child, scope, makeParser(fs.readFileSync, crypto));
  try {
    for (const command of ['status', 'prepare', 'release']) {
      const response = await owner.request(command);
      assert.equal(response.command, command);
      assert.equal(response.parentExit0Eligible, false);
      assert.equal(Object.hasOwn(response.result, 'archiveProof'), false);
    }
    assert.throws(() => owner.originalExitResponse(), /ORIGINAL_EXIT_RECEIPT_REQUIRED/);
    const response = await owner.request('exit');
    assert.equal(response.command, 'exit');
    assert.equal(response.parentExit0Eligible, true);
    assert.equal(Object.hasOwn(response, 'archiveProof'), false);
    const proof = response.result.archiveProof;
    assert.equal(proof.operation, scope.operationRef);
    assert.equal(proof.reservation, 'c99236a3-8900-4bfc-aae7-bb0e1bc6fa87');
    assert.deepEqual(Object.keys(proof.records).sort(), ['operation-prefinal.zip', 'postexit-accounting.json']);
    assert.deepEqual(await owner.closePromise, {code: 0, signal: null});
    assert.equal(owner.failed, false);
    assert.equal(owner.originalExitResponse(), response);
    const originalSha = proof.records['operation-prefinal.zip'].sha256;
    assert.throws(() => {proof.records['operation-prefinal.zip'].sha256 = 'a'.repeat(64);}, TypeError);
    assert.throws(() => {proof.records['operation-prefinal.zip'].identity[1] = 'b'.repeat(32);}, TypeError);
    assert.throws(() => {response.result.archiveProof = {};}, TypeError);
    const forged = structuredClone(response);
    forged.result.archiveProof.records['operation-prefinal.zip'].sha256 = 'a'.repeat(64);
    const originalRaw = Buffer.from(owner.frames.at(-1));
    owner.frames.at(-1).fill(0);
    assert.equal(owner.originalExitResponse().result.archiveProof.records['operation-prefinal.zip'].sha256, originalSha);
    owner.frames.at(-1).set(originalRaw);
    owner.lastResponse = forged;
    assert.throws(() => owner.originalExitResponse(), /ORIGINAL_EXIT_RECEIPT_REQUIRED/);
    owner.lastResponse = response;
    assert.equal(owner.originalExitResponse().result.archiveProof.records['operation-prefinal.zip'].sha256, originalSha);
    const summary = {schema: 'BKL046_R18_EXIT_RECEIPT_CUSTODY_V1', commands: 4,
      proofNestedOnlyOnExit: true, exactOriginalChannel: true, exactPassiveParser: true,
      parentExitCode: 0, nestedMutationRejected: true, publicResponseReplacementRejected: true,
      publicRawFrameMutationCannotChangeProof: true, earlyReadRejected: true, canonicalRegistryAccesses: 0, pixInsightStarted: false};
    fs.writeFileSync(process.argv[3], JSON.stringify(summary, null, 2) + '\n', {flag: 'wx'});
  } catch (error) {
    if (child.exitCode === null) child.kill();
    if (owner.stderr.length) process.stderr.write(owner.stderr);
    throw error;
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });

