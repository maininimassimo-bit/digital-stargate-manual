'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');

const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const hex = /^[a-f0-9]{64}$/;
const noncePattern = /^[a-f0-9]{32}$/;
const routes = new Map([
  ['OPEN', 'OPEN'], ['START', 'STARTED'], ['SELECT', 'SELECTED'],
  ['DISPATCH', 'DISPATCHED'], ['TERMINAL', 'NATIVE_EXITED'], ['FINISH', 'FINISHED']
]);
const responseLimit = 65536;

function connect(owned, {requestId, reservation, subjectSha256, nonce, signer, timeoutMs = 45000}) {
  assert(uuid.test(requestId) && uuid.test(reservation) && hex.test(subjectSha256) &&
    noncePattern.test(nonce) && signer?.type === 'private' && signer.asymmetricKeyType === 'ed25519' &&
    Number.isSafeInteger(timeoutMs) && timeoutMs > 0 && timeoutMs <= 120000, 'IGAPS_OPERATOR_SCOPE');
  const child = owned.child;
  assert(child.pid === owned.identity.pid && child.exitCode === null && child.signalCode === null &&
    child.stdin && child.stdout, 'IGAPS_OPERATOR_ORIGINAL');

  let sequence = 0;
  let pending;
  let failure;
  let buffered = Buffer.alloc(0);
  function fail(error) {
    failure ??= error;
    if (pending) {
      const call = pending;
      pending = undefined;
      clearTimeout(call.timer);
      call.reject(failure);
    }
  }

  child.stdin.on('error', fail);
  child.stdout.on('error', fail);
  child.once('error', fail);
  child.once('close', () => {
    if (sequence !== routes.size || pending || buffered.length)
      fail(Error('IGAPS_OPERATOR_ORIGINAL_CLOSED'));
  });
  child.stdout.on('data', bytes => {
    if (failure) return;
    if (!pending || buffered.length + bytes.length > responseLimit)
      return fail(Error('IGAPS_OPERATOR_UNSOLICITED_OR_OVERSIZE'));
    buffered = Buffer.concat([buffered, bytes]);
    const end = buffered.indexOf(10);
    if (end < 0) return;
    try {
      assert.equal(end, buffered.length - 1, 'IGAPS_OPERATOR_MULTIPLE_RESPONSES');
      const reply = JSON.parse(buffered.subarray(0, end));
      assert(reply.seq === sequence && reply.status === pending.expected,
        'IGAPS_OPERATOR_RESPONSE_SCOPE');
      const call = pending;
      pending = undefined;
      buffered = Buffer.alloc(0);
      clearTimeout(call.timer);
      call.resolve(reply.value);
    } catch (error) {
      fail(error);
    }
  });

  function send(action, data) {
    if (failure) throw failure;
    if (pending || [...routes.keys()][sequence] !== action ||
        child.exitCode !== null || child.signalCode !== null) {
      fail(Error('IGAPS_OPERATOR_ACTION_ORDER'));
      throw failure;
    }
    const seq = sequence + 1;
    const body = Buffer.from(JSON.stringify({schema: 'BKL046_IGAPS_PARENT_ACTION_V1',
      channelNonce: nonce, seq, action, requestId, reservation, subjectSha256, data}));
    assert(body.length <= 32768, 'IGAPS_OPERATOR_REQUEST_OVERSIZE');
    const packet = JSON.stringify({bodyBase64: body.toString('base64'),
      signature: crypto.sign(null, body, signer).toString('base64')});
    sequence = seq;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => fail(Error('IGAPS_OPERATOR_RESPONSE_TIMEOUT')), timeoutMs);
      pending = {resolve, reject, timer, expected: routes.get(action)};
      child.stdin.write(packet + '\n', error => { if (error) fail(error); });
    });
  }
  return Object.freeze({send});
}

function parentBinding(grant, owned, inventorySha256) {
  const witness = grant.witness;
  assert(grant.status === 'ADMITTED' && witness && hex.test(inventorySha256) &&
    witness.originalParent.pid === owned.child.pid &&
    witness.originalParent.pid === owned.identity.pid &&
    witness.originalParent.creationFiletime === owned.identity.creationFiletime &&
    witness.operatorPid === owned.identity.callerPid, 'IGAPS_OPERATOR_ADMISSION_BINDING');
  return Object.freeze({
    operation: grant.operation, requestId: grant.requestId, reservation: grant.reservation,
    subjectSha256: grant.subjectSha256, admissionBindingSha256: grant.bindingSha256,
    commonR4ManifestSha256: grant.r4ManifestSha256, inputManifestSha256: grant.inputManifestSha256,
    inventorySha256, ...witness
  });
}

module.exports = {connect, parentBinding};
