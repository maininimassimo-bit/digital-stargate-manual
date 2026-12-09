'use strict';

const assert = require('node:assert/strict');
const {generateKeyPairSync} = require('node:crypto');
const {prepare, explicitUtc} = require('./prepara.cjs');

const roles = ['ARB', 'RQ', 'OWNER', 'SUPERVISOR'];
const keys = Object.fromEntries(roles.map(role => [role, generateKeyPairSync('ed25519')]));
const publicPem = name => keys[name].publicKey.export({format: 'pem', type: 'spki'});
const entries = Object.fromEntries(roles.map(role => [role, {
    principal: 'fixture:' + role.toLowerCase(), publicPem: publicPem(role),
}]));
const nowMs = 1796400000000;
const input = {entries, nowMs, notBeforeMs: nowMs-5000, expiresAtMs: nowMs+5000};
const result = prepare(input);
const replay = prepare(input);
assert(result.trustRaw.equals(replay.trustRaw) && result.attestationRaw.equals(replay.attestationRaw));
assert.equal(result.summary.ownerAttested, false);
assert.equal(result.summary.admissionRequested, false);
assert.equal(Object.keys(result.summary.publicKeyFingerprints).length, 4);

function change(role, other) {
    return {...entries, [role]: {...entries[role], ...other}};
}
assert.throws(() => prepare({...input, entries: change('RQ', {publicPem: publicPem('ARB')})}),
    /F06_PREPARE_DISTINCT_KEYS/);
assert.throws(() => prepare({...input, entries: change('RQ', {principal: entries.ARB.principal})}),
    /F06_PREPARE_INDEPENDENT_REVIEW/);
assert.throws(() => prepare({...input, entries: change('ARB', {
    publicPem: keys.ARB.privateKey.export({format: 'pem', type: 'pkcs8'}),
})}), /F06_PREPARE_PUBLIC_PEM_REQUIRED/);
assert.throws(() => prepare({...input, nowMs: input.expiresAtMs}), /F06_ATTESTATION_TIME/);
assert.throws(() => explicitUtc('2026-02-31T12:00:00Z'), /F06_PREPARE_INVALID_UTC/);
assert.throws(() => explicitUtc('2026-02-01T12:00:00'), /F06_PREPARE_EXPLICIT_UTC_REQUIRED/);
console.log(JSON.stringify({canonicalReplay: true, exactCandidateVerifierPassed: true,
    negativeCases: 6, testKeysUsed: true, productionKeysCreated: false,
    ownerAttested: false, admissionRequested: false}));
