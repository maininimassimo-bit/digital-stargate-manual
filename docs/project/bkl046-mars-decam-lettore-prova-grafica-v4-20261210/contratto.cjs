'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const source = path.resolve(__dirname, '../BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/osservatore.cjs');
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
assert.equal(sha(fs.readFileSync(source)), '7bfc55a6a8b5fcb259c42e6304d3ebf73e46a36ad91b85feb0c92e9f08ddd550');
const { bindRemoteWindowVerifier, respondWindowChallenge } = require(source);
const original = JSON.parse(fs.readFileSync(0));
const keys = crypto.generateKeyPairSync('ed25519');
const subjectSha256 = 'a'.repeat(64);
const ticket = {
    operation: original.operation, reservation: original.reservation,
    originalParentPid: original.originalParentPid, session: original.session,
    pid: original.originalParentPid + 1, hwnd: 384, creationFiletime: original.originalParentFiletime,
    imageSha256: 'b'.repeat(64), bindingSha256: 'c'.repeat(64), terminalSha256: 'd'.repeat(64),
    frameSha256: 'e'.repeat(64), request: 'protected-window-test', nonce: 'f'.repeat(32),
};
const authority = {
    subjectSha256, observerPublicKey: keys.publicKey,
    observerKeySha256: sha(keys.publicKey.export({ type: 'spki', format: 'der' })),
};
let exchanges = 0;
const respond = challenge => {
    exchanges++;
    return respondWindowChallenge(challenge, {
        subjectSha256, readLease: () => original, readExpectedWindow: () => ticket,
        verifyWin32: () => true,
        sign: bytes => crypto.sign(null, bytes, keys.privateKey),
    });
};

assert.equal(bindRemoteWindowVerifier({ ...authority, readLease: () => original, exchange: respond })(ticket), true);
const { originalParentFiletime, ...previousProjection } = original;
assert.throws(() => bindRemoteWindowVerifier({
    ...authority, readLease: () => previousProjection, exchange: respond,
})(ticket), /DECAM_WINDOW_WITNESS_SCOPE/);
assert.equal(exchanges, 1);
let changed = original;
assert.throws(() => bindRemoteWindowVerifier({
    ...authority, readLease: () => changed,
    exchange(challenge) {
        const signed = respond(challenge);
        changed = { ...original, originalParentFiletime: (BigInt(originalParentFiletime) + 1n).toString() };
        return signed;
    },
})(ticket), /DECAM_WINDOW_WITNESS_LEASE_DRIFT/);
assert.equal(exchanges, 2);
