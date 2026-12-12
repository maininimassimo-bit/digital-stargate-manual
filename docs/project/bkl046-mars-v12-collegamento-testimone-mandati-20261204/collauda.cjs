'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { createBridge } = require('./collega.cjs');

const [archive, out] = process.argv.slice(2);
const verifier = path.resolve(archive, 'BKL046-MARS-v12-autorizzazione-recupero-20261204', 'verifica.cjs');
const sha = value => crypto.createHash('sha256').update(value).digest('hex');
assert.equal(sha(fs.readFileSync(verifier)), '048da8db40e54ea60506506007dc7a5c05e39076f0870863950a49ac94d0dbda');
const existing = require(verifier);
const { bytes, hash, verify } = existing;
const requestRaw = fs.readFileSync(path.resolve(archive,
    'BKL046-MARS-v12-oggetto-recupero-20261203', 'oggetto.json'));
const subjectInput = JSON.parse(requestRaw);
const canon = path.resolve(archive, 'BKL046-MARS-v12-identita-canoniche-20261204', 'riscontro.json');
const live = JSON.parse(fs.readFileSync(canon));
assert.equal(sha(fs.readFileSync(canon)), 'a4fb62850a2ffeeb6e26099f990411b1fd95d05f2a39aac02394ab34f38e6d62');
const id = live.reservation;
const recordNames = ['active.json', id + '-acquired.json', id + '-original.json'];
const records = Object.fromEntries(recordNames.map(name => [name, live.files[name].sha256]));
const exactWindow = live.window;
const keys = Object.fromEntries(['arb', 'rq', 'issuer'].map(role => [role, crypto.generateKeyPairSync('ed25519')]));
const trustRaw = bytes({
    schema: 'BKL046_MARS_V12_RECOVERY_TRUST_V1',
    ...Object.fromEntries(Object.entries(keys).map(([role, key]) =>
        [role, key.publicKey.export({ format: 'der', type: 'spki' }).toString('base64')]))
});
const trustedPin = hash(trustRaw);
const programHashes = { close: 'a'.repeat(64), closeGuard: 'b'.repeat(64), reconciler: 'c'.repeat(64) };
const subjectRaw = bytes({
    schema: 'BKL046_MARS_V12_RECOVERY_SUBJECT_V1',
    host: live.host,
    reservation: id,
    operation: live.operation,
    requestSha256: hash(requestRaw),
    window: exactWindow,
    records,
    programs: programHashes
});
assert.equal(subjectInput.reservation, id);
const subjectSha256 = hash(subjectRaw);
function sign(role, body) {
    const signature = crypto.sign(null, bytes(body), keys[role].privateKey).toString('base64');
    return bytes({ body, signature });
}
const review = { schema: 'BKL046_MARS_V12_RECOVERY_REVIEW_V1', decision: 'APPROVED', subjectSha256 };
const arbRaw = sign('arb', { ...review, role: 'ARB' });
const rqRaw = sign('rq', { ...review, role: 'RQ', arbSha256: hash(arbRaw) });
const base = {
    schema: 'BKL046_MARS_V12_RECOVERY_GRANT_V1', issued: 1000, expires: 4000,
    subjectSha256, trustSha256: trustedPin, arbSha256: hash(arbRaw), rqSha256: hash(rqRaw)
};
const closePackets = { trustedPin, trustRaw, subjectRaw, requestRaw, programHashes, arbRaw, rqRaw,
    grantRaw: sign('issuer', { ...base, mode: 'CLOSE' }) };
const fixtureReceipt = {
    pid: exactWindow.pid, creationFiletime: exactWindow.creationFiletime, window: exactWindow.hwnd,
    exitCode: 0, sameProcessHandle: true, closeRequests: 1, reservationReleased: false
};
const bridge = createBridge(existing);
const nonce = 'e'.repeat(32);
const issue = () => bridge.prepare(closePackets, exactWindow, 2000, nonce);
const c = issue();
const e = bridge.complete(c.token, c.attemptRaw, fixtureReceipt);
const reconcileGrant = sign('issuer', { ...base, mode: 'RECONCILE',
    attemptSha256: hash(c.attemptRaw), sameHandleExitSha256: hash(e.exitRaw) });
const reconciliation = verify({ ...closePackets, grantRaw: reconcileGrant, mode: 'RECONCILE', nowMs: 2001,
    attemptRaw: c.attemptRaw, exitRaw: e.exitRaw });
assert.equal(reconciliation.mode, 'RECONCILE');
assert.equal(reconciliation.actionExecuted, false);

const refused = [];
function reject(label, fn, reason) {
    assert.throws(fn, error => String(error.message).includes(reason), label);
    refused.push(label);
}
reject('expiredCloseMandate', () => bridge.prepare(closePackets, exactWindow, 4000, nonce), 'GRANT_TIME');
reject('changedWindow', () => bridge.prepare(closePackets, { ...exactWindow, hwnd: 2 }, 2000, nonce),
       'OBSERVED_ORIGINAL_WINDOW');
reject('wrongTrustPin', () => bridge.prepare({ ...closePackets, trustedPin: '0'.repeat(64) },
    exactWindow, 2000, nonce), 'TRUST_PIN');
reject('unsignedClose', () => bridge.prepare({
    ...closePackets, grantRaw: bytes({ body: { ...base, mode: 'CLOSE' }, signature: '' })
}, exactWindow, 2000, nonce), 'SIGNATURE_INVALID');
reject('forgedContext', () => bridge.complete(Object.freeze({}), c.attemptRaw, fixtureReceipt),
    'REUSED_CLOSE_CONTEXT');
reject('attemptAlreadyPresent', () => bridge.prepare({ ...closePackets, attemptRaw: c.attemptRaw },
    exactWindow, 2000, nonce), 'CLOSE_ALREADY_ATTEMPTED');
reject('invalidAttemptId', () => bridge.prepare(closePackets, exactWindow, 2000, 'not-a-guid'), 'ATTEMPT_ID');
reject('secondCompletion', () => bridge.complete(c.token, c.attemptRaw, fixtureReceipt), 'REUSED_CLOSE_CONTEXT');
const d = issue();
reject('changedDurableAttempt', () => bridge.complete(d.token, Buffer.concat([d.attemptRaw, Buffer.from(' ')]),
    fixtureReceipt), 'DURABLE_ATTEMPT_BYTES_CHANGED');
reject('uncertainAttemptCannotBeRetried', () => bridge.complete(d.token,d.attemptRaw,fixtureReceipt),
       'REUSED_CLOSE_CONTEXT');
for (const [label, change] of [['wrongExitStatus', { exitCode: 1 }], ['wrongHandle', { sameProcessHandle: false }],
    ['wrongPID', { pid: 7 }], ['twoRequests', { closeRequests: 2 }], ['unexpectedRelease', { reservationReleased: true }]]) {
    const context = issue();
    reject(label, () => bridge.complete(context.token, context.attemptRaw, { ...fixtureReceipt, ...change }),
        'CLOSE_PRIMITIVE_RECEIPT');
}
reject('closeGrantCannotReconcile', () => verify({ ...closePackets, mode: 'RECONCILE', nowMs: 2000,
    attemptRaw: c.attemptRaw, exitRaw: e.exitRaw }), 'SIGNED_SCOPE');
const report = {
    schema: 'BKL046_MARS_V12_CLOSE_WITNESS_BRIDGE_LAB_V1',
    originalVerifierSha256: sha(fs.readFileSync(verifier)),
    packetAcceptedByUnchangedReconcileVerifier: true,
    negativeControls: refused,
    cryptographicScope: 'EPHEMERAL_TEST_KEYS_AND_SYNTHETIC_CLOSE_PRIMITIVE_RECEIPT',
    actionExecuted: false,
    canonicalRegistryWritten: false,
    nativeAdmissionRequested: false
};
fs.writeFileSync(out, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
console.log(JSON.stringify(report));