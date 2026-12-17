'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { verifiedCloseProposal } = require('./worker-operativo.cjs');
const source = path.resolve(__dirname, '../BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/osservatore.cjs');
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
assert.equal(hash(fs.readFileSync(source)), '7bfc55a6a8b5fcb259c42e6304d3ebf73e46a36ad91b85feb0c92e9f08ddd550');
const { bindRemoteWindowVerifier, respondWindowChallenge } = require(source);
const original = { operation: 'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',
    reservation: '00000000-0000-4000-8000-000000000033', session: 2, originalParentPid: 2050,
    originalParentFiletime: '134400010000000001', currentSha256: 'a'.repeat(64),
    activeSha256: 'b'.repeat(64), originalSha256: 'c'.repeat(64) };
const ticket = { operation: original.operation, reservation: original.reservation,
    session: original.session, originalParentPid: original.originalParentPid,
    pid: 2051, hwnd: 384, creationFiletime: '134400010000000002', imageSha256: 'd'.repeat(64),
    bindingSha256: 'e'.repeat(64), terminalSha256: 'f'.repeat(64), frameSha256: '1'.repeat(64),
    request: 'test-orion', nonce: '2'.repeat(32) };
const keys = crypto.generateKeyPairSync('ed25519');
const scope = { subjectSha256: '3'.repeat(64), observerPublicKey: keys.publicKey,
    observerKeySha256: hash(keys.publicKey.export({ type: 'spki', format: 'der' })), readLease: () => original };

function exchange(challenge) {
    return respondWindowChallenge(challenge, { ...scope, readExpectedWindow: () => ticket,
        verifyWin32: () => true, sign: bytes => crypto.sign(null, bytes, keys.privateKey) });
}

const verify = bindRemoteWindowVerifier({ ...scope, exchange });
const reader = check => { assert.equal(check(ticket), true); return ticket; };
assert.deepEqual(verifiedCloseProposal(reader, verify),
    { ...ticket, originalHandleVerified: true, startPermitConsumed: true });
assert.throws(() => verifiedCloseProposal(() => ticket, verify), /DECAM_CLOSE_WORKER_PROOF_NOT_RETAINED/);
assert.throws(() => verifiedCloseProposal(check => check({ ...ticket, originalHandleVerified: true }), verify),
    /DECAM_CLOSE_WORKER_EXTERNAL_PROOF/);
const altered = bindRemoteWindowVerifier({ ...scope, exchange(challenge) {
    const body = JSON.parse(exchange(challenge));
    const signature = Buffer.from(body.signature, 'base64');
    signature[0] ^= 1;
    body.signature = signature.toString('base64');
    return Buffer.from(JSON.stringify(body));
} });
assert.throws(() => verifiedCloseProposal(reader, altered), /DECAM_WINDOW_WITNESS_SIGNATURE/);
console.log(JSON.stringify({ cryptographicVerifierUsed: true, externalProofFlagRejected: true,
    omittedVerificationRejected: true, alteredSignatureRejected: true, ephemeralObserverKey: true }, null, 2));
