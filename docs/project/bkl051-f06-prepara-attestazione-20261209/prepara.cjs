'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const verifierPath = 'O:/BKL051-M51-F06-attestazione-trust-20261204/verifica.cjs';
const candidateDir = 'O:/BKL051-M51-F06-candidata-revisione-20261204';
const materialPath = 'O:/BKL051-M51-F06-materiale-20261204/material.json';
const verifierSha256 = '504fc17fb14f0a0f5b6fb73be98bfe1971c4cd26ece607919306942745004185';
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const principalSyntax = /^[a-z][a-z0-9._-]{1,63}:[a-z0-9][a-z0-9._-]{1,127}$/;
const publicPemSyntax = /^-----BEGIN PUBLIC KEY-----\r?\n([A-Za-z0-9+/=\r\n]+)\r?\n-----END PUBLIC KEY-----\r?\n?$/;

function prepare({entries, notBeforeMs, expiresAtMs, nowMs}) {
    assert.equal(sha(fs.readFileSync(verifierPath)), verifierSha256, 'F06_PREPARE_VERIFIER_PIN');
    const {roles, scope, canonical, verify} = require(verifierPath);
    assert.deepEqual(Object.keys(entries).sort(), Object.keys(roles).sort(), 'F06_PREPARE_ROLE_SET');
    const trust = {protocol: 'DSG_BKL051_F06_TRUST_V2'};
    const roleBindings = {};
    for (const [role, field] of Object.entries(roles)) {
        const {principal, publicPem} = entries[role];
        assert(typeof principal === 'string' && principalSyntax.test(principal), 'F06_PREPARE_PRINCIPAL');
        assert(typeof publicPem === 'string' && publicPem.length <= 512 && publicPemSyntax.test(publicPem),
            'F06_PREPARE_PUBLIC_PEM_REQUIRED');
        const key = crypto.createPublicKey(publicPem);
        assert.equal(key.asymmetricKeyType, 'ed25519', 'F06_PREPARE_ED25519_REQUIRED');
        const spki = key.export({format: 'der', type: 'spki'});
        trust[field] = spki.toString('base64');
        roleBindings[role] = {principal, spkiSha256: sha(spki)};
    }
    assert.notEqual(roleBindings.ARB.principal, roleBindings.RQ.principal, 'F06_PREPARE_INDEPENDENT_REVIEW');
    assert.equal(new Set(Object.values(roleBindings).map(role => role.spkiSha256)).size, 4,
        'F06_PREPARE_DISTINCT_KEYS');
    const trustRaw = Buffer.from(canonical(trust));
    const attestationRaw = Buffer.from(canonical({
        protocol: 'DSG_BKL051_F06_TRUST_ATTESTATION_V1', ...scope, trustSha256: sha(trustRaw),
        notBeforeMs, expiresAtMs, roleBindings,
    }));
    const sha256Attestation = sha(attestationRaw);
    // This local digest tests structure and package coherence. PR authentication is separate.
    const checked = verify({candidateDir, materialPath, attestationRaw, trustRaw,
        authenticatedAttestationSha256: sha256Attestation, nowMs});
    assert.equal(checked.attestationSha256, sha256Attestation);
    return {trustRaw, attestationRaw, summary: {status: 'PREPARED_FOR_OWNER_ATTESTATION',
        operationRef: scope.operationRef, trustSha256: checked.trustSha256, attestationSha256: sha256Attestation,
        publicKeyFingerprints: Object.fromEntries(Object.entries(roleBindings).map(([role, binding]) => [
            role, binding.spkiSha256,
        ])), expiresAtMs, ownerAttested: false, uploaded: false, admissionRequested: false}};
}

function explicitUtc(value) {
    assert(typeof value === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z$/.test(value),
        'F06_PREPARE_EXPLICIT_UTC_REQUIRED');
    const time = Date.parse(value);
    assert(Number.isSafeInteger(time) && new Date(time).toISOString() ===
        (value.length === 20 ? value.replace('Z', '.000Z') : value), 'F06_PREPARE_INVALID_UTC');
    return time;
}

function main() {
    const [input, output, ...extra] = process.argv.slice(2);
    assert(input && output && !extra.length, 'Usage: node prepara.cjs input.json new-directory');
    const config = JSON.parse(fs.readFileSync(input, 'utf8'));
    const entries = Object.fromEntries(Object.entries(config.roles).map(([role, args]) => {
        const file = path.resolve(path.dirname(input), args.publicKeyFile);
        const stat = fs.lstatSync(file);
        assert(stat.isFile() && stat.size <= 512, 'F06_PREPARE_PUBLIC_FILE');
        return [role, {principal: args.principal, publicPem: fs.readFileSync(file, 'utf8')}];
    }));
    const {trustRaw, attestationRaw, summary} = prepare({entries, nowMs: Date.now(),
        notBeforeMs: explicitUtc(config.notBeforeUtc), expiresAtMs: explicitUtc(config.expiresUtc)});
    fs.mkdirSync(output);
    fs.writeFileSync(path.join(output, 'trust.json'), trustRaw, {flag: 'wx'});
    fs.writeFileSync(path.join(output, 'attestation.json'), attestationRaw, {flag: 'wx'});
    console.log(JSON.stringify(summary));
}

module.exports = {prepare, explicitUtc};
if (require.main === module) {
    try { main(); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
