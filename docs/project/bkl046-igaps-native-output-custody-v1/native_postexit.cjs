'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const {setTimeout: delay} = require('node:timers/promises');
const {createExitSigner} = require('./exit_receipt.cjs');
const {verifyHandoff} = require('./postexit_handoff.cjs');

const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const imagePin = '76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943';
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

function read(file, limit) {
  assert.equal(fs.realpathSync.native(file), file, 'IGAPS_EVIDENCE_PATH');
  const before = fs.lstatSync(file, {bigint: true});
  const same = info => ['dev', 'ino', 'size', 'mtimeNs', 'birthtimeNs', 'nlink']
    .every(key => before[key] === info[key]);
  assert(before.isFile() && !before.isSymbolicLink() && before.nlink === 1n &&
    before.size > 0n && before.size <= BigInt(limit), 'IGAPS_EVIDENCE_FILE_TYPE');
  const fd = fs.openSync(file, 'r');
  try {
    assert(same(fs.fstatSync(fd, {bigint: true})), 'IGAPS_EVIDENCE_MOVED');
    const bytes = fs.readFileSync(fd);
    assert(BigInt(bytes.length) === before.size && same(fs.fstatSync(fd, {bigint: true})) &&
      same(fs.lstatSync(file, {bigint: true})), 'IGAPS_EVIDENCE_FILE_CHANGED');
    return bytes;
  } finally {
    fs.closeSync(fd);
  }
}

async function waitForSeal(seal, verifyLease, waitMs) {
  const deadline = performance.now() + waitMs;
  for (;;) {
    await verifyLease();
    try {
      fs.lstatSync(seal);
      return;
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
    assert(performance.now() < deadline, 'IGAPS_EVIDENCE_SEAL_TIMEOUT');
    await delay(Math.min(500, waitMs));
  }
}

function makePostExit({layout, runtime, freezeScript, freezeSha256, signer, publicKey,
  waitMs = 900000, clock = Date.now}) {
  assert(path.isAbsolute(layout.root) && path.isAbsolute(layout.dispatchRoot) &&
    path.isAbsolute(freezeScript) && Number.isSafeInteger(waitMs) &&
    waitMs > 0 && waitMs <= 3600000, 'IGAPS_EVIDENCE_CONFIG');
  let used = false;

  return async function postExit({ticket, grant, owned, dispatch, window, startedUtc,
    observeTerminal, verifyLease}) {
    assert(!used, 'IGAPS_EVIDENCE_USED');
    used = true;
    const {requestId, reservation, subjectSha256, operation, inputManifestSha256, witness} = grant;
    assert(uuid.test(requestId) && uuid.test(reservation) && ticket.requestId === requestId &&
      ticket.reservation === reservation && dispatch.status === 'DISPATCH_QUEUED_AWAIT_NATIVE_TERMINAL' &&
      window.pid !== owned.identity.pid && witness.originalParent.pid === owned.identity.pid &&
      witness.originalParent.creationFiletime === owned.identity.creationFiletime,
      'IGAPS_EVIDENCE_REQUEST_SCOPE');
    const numerical = path.join(layout.root, requestId);
    const output = path.join(layout.dispatchRoot, requestId);
    const seal = path.join(numerical, 'numerical-seal.json');
    const archivePath = path.join(output, 'numerical.zip');
    await waitForSeal(seal, verifyLease, waitMs);
    assert.equal(sha(read(freezeScript, 131072)), freezeSha256, 'IGAPS_EVIDENCE_FREEZE_PIN');
    assert.equal(sha(read(runtime.python, 16 * 1024 * 1024)), runtime.pythonSha256, 'IGAPS_EVIDENCE_PYTHON_PIN');
    const binding = {requestId, reservation, subjectSha256, admissionBindingSha256: grant.bindingSha256,
      inputManifestSha256, pid: witness.originalParent.pid,
      creationFiletime: witness.originalParent.creationFiletime};
    const frozen = JSON.parse(execFileSync(runtime.python, ['-I', '-S', '-B', freezeScript,
      numerical, archivePath], {input: JSON.stringify(binding), windowsHide: true,
      timeout: 120000, maxBuffer: 8192, stdio: ['pipe', 'pipe', 'pipe']}));
    assert(frozen.images === 2660 && Number.isSafeInteger(frozen.sealedMs), 'IGAPS_EVIDENCE_FREEZE_RESULT');
    const sealedUtc = new Date(frozen.sealedMs).toISOString();
    assert(Date.parse(startedUtc) <= frozen.sealedMs && frozen.sealedMs <= clock(), 'IGAPS_EVIDENCE_SEAL_TIME');
    const context = {schema: 'BKL046_IGAPS_POSTEXIT_CONTEXT_V1', operation, requestId, reservation,
      subjectSha256, admissionBindingSha256: grant.bindingSha256, inputManifestSha256, pixInsightSha256: imagePin,
      process: window, originalParent: witness.originalParent, startedUtc,
      activeSha256: witness.activeSha256, originalSha256: witness.originalSha256,
      inventorySha256: frozen.inventorySha256, sealSha256: frozen.sealSha256,
      storageBindingSha256: frozen.storageBindingSha256};
    const contextBytes = Buffer.from(JSON.stringify(context));
    const exitSigner = createExitSigner({context, contextBytes, privateKey: signer, expectedPublic: publicKey});
    await verifyLease();
    const {exit, observation} = await observeTerminal(context);
    exitSigner.confirmTerminal({consoleBytes: read(path.join(output, 'console.txt'), 65536),
      frameBytes: read(path.join(output, 'frame.bmp'), 32 * 1024 * 1024),
      sealBytes: read(seal, 4096), observed: observation});
    const archive = read(archivePath, 48 * 1024 * 1024);
    assert.equal(sha(archive), frozen.archiveSha256, 'IGAPS_EVIDENCE_FROZEN_ARCHIVE_CHANGED');
    const live = await verifyLease();
    assert.deepEqual(live.originalParent, context.originalParent, 'IGAPS_EVIDENCE_PARENT_CHANGED');
    const signedExit = exitSigner.issue({exit, registry: {...live, reservationStillHeld: true,
      originalParentStillOwned: true}, archive, sealedUtc, observedUtc: new Date(clock()).toISOString(),
      failurePresent: false});
    const terminal = verifyHandoff({runtime, publicKey, contextBytes, signedExit, archivePath, failurePresent: false});
    assert(terminal.numeric.numericAccepted && terminal.numeric.failedPhases === 0, 'IGAPS_EVIDENCE_NUMERIC_REJECTED');
    for (const [name, bytes] of [
      ['postexit-context.json', contextBytes], ['postexit-envelope.json', Buffer.from(JSON.stringify(signedExit))],
      ['postexit-proof.json', Buffer.from(JSON.stringify(terminal.numeric))]
    ]) {
      const file = path.join(output, name);
      fs.writeFileSync(file, bytes, {flag: 'wx', flush: true});
      assert(read(file, 32768).equals(bytes), 'IGAPS_EVIDENCE_REPORT_READBACK');
    }
    return terminal;
  };
}

module.exports = {makePostExit};
