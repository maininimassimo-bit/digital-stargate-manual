'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {createHash, generateKeyPairSync, sign} = require('node:crypto');
const {build} = require('./politica.cjs');
const {verifier} = require('../BKL046-MARS-DECam-Prova-Verdetti-R5-20261210/verdetto.cjs');
const digest = value => createHash('sha256').update(value).digest('hex');
const bytes = value => Buffer.from(JSON.stringify(value));
const root = path.dirname(__dirname);
const index = fs.readFileSync(path.join(root, 'BKL046-MARS-DECam-Preflight-Ricevute-RQ-R5-20261210/commissioning-index.json'));
const indexSha256 = '26be93bd1d6c3c6a67aae03c5d2559b7dad1cc9a676c129c4ecb4823155d366d';
assert.equal(digest(index), indexSha256);
const keys = {arb: generateKeyPairSync('ed25519'), rq: generateKeyPairSync('ed25519')};
const now = Date.now();
const challenge = {schema: 'BKL046_DECAM_REVIEWER_CHALLENGES_V1', indexSha256, expiresAtMs: now + 60000,
    reviewers: {arb: {identity: '/root/arb_test', nonce: '1'.repeat(64)},
        rq: {identity: '/root/rq_test', nonce: '2'.repeat(64)}}};

function proof(role, pair, overrides = {}) {
    const raw = bytes({schema: 'BKL046_DECAM_REVIEWER_KEY_PROOF_V1', role, identity: challenge.reviewers[role].identity,
        indexSha256, nonce: challenge.reviewers[role].nonce, expiresAtMs: challenge.expiresAtMs,
        spki: pair.publicKey.export({format: 'der', type: 'spki'}).toString('base64'), ...overrides});
    return bytes({body: raw.toString('base64'), signature: sign(null, raw, pair.privateKey).toString('base64')});
}

const responses = {arb: proof('arb', keys.arb), rq: proof('rq', keys.rq)};
const input = {indexRaw: index, challenge, responses, now};
const policy = build(input);
assert.equal(JSON.parse(policy).fascicoloSha256, indexSha256);
assert.equal(typeof verifier(policy, digest(policy)), 'function');
assert.throws(() => build({...input, now: challenge.expiresAtMs}), /DECAM_REVIEW_IDENTITY_CHALLENGE/);
assert.throws(() => build({...input, indexRaw: Buffer.concat([index, Buffer.from(' ')])}), /DECAM_REVIEW_IDENTITY_CHALLENGE/);
assert.throws(() => build({...input, responses: {...responses, rq: responses.arb}}), /DECAM_REVIEW_IDENTITY_SCOPE/);
assert.throws(() => build({...input, responses: {...responses, rq: proof('rq', keys.arb)}}), /DECAM_REVIEW_IDENTITY_INDEPENDENCE/);
assert.throws(() => build({...input, responses: {...responses, rq: proof('rq', keys.rq, {nonce: '3'.repeat(64)})}}),
    /DECAM_REVIEW_IDENTITY_SCOPE/);
const invalid = JSON.parse(responses.rq);
invalid.signature = Buffer.alloc(64).toString('base64');
assert.throws(() => build({...input, responses: {...responses, rq: bytes(invalid)}}), /DECAM_REVIEW_IDENTITY_SIGNATURE/);
console.log(JSON.stringify({exactInstalledIndex: indexSha256, separatePossessionProofs: 2, refusals: 6,
    policyAcceptedByVerdictVerifier: true, fixtureOnly: true, ownerAttested: false, serviceStarted: false,
    admissionRequested: false}, null, 2));
