'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const scope = Object.freeze({
    operationRef: '05664aa9514d4debb235d72284e00693',
    candidateArchiveSha256: 'a3f6b0c813c96619eb12f9b1ac4ede6dcb7fada9d5e2f26f0b7e893bb09eb17a',
    reviewBaselineSha256: '3a8e3c275a9f63f0fbcda3f1952e90a6b3ccdd52ff916818edb814b871970fd3',
    materialSha256: 'c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120',
});
const authorityPin = '854434619113780fedf52d38c7b8ecedc92ef876e5376ca827d6365282936e4e';
const roles = Object.freeze({ARB: 'arbPublic', RQ: 'rqPublic', OWNER: 'ownerPublic', SUPERVISOR: 'supervisorPublic'});
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value) && value !== '0'.repeat(64);

function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object') {
        return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
    }
    return JSON.stringify(value);
}

function readSmall(file, cap = 65536) {
    const stat = fs.lstatSync(file);
    if (!stat.isFile() || stat.nlink !== 1 || stat.size <= 0 || stat.size > cap) {
        throw Error('F06_ATTESTATION_FILE');
    }
    const raw = fs.readFileSync(file);
    if (raw.length !== stat.size) throw Error('F06_ATTESTATION_FILE');
    return raw;
}

function readPinned(file, expected, cap) {
    const raw = readSmall(file, cap);
    if (hash(raw) !== expected) throw Error('F06_ATTESTATION_CANDIDATE_PIN');
    return raw;
}

function fields(record, names) {
    if (record === null || typeof record !== 'object' || Array.isArray(record)) {
        throw Error('F06_ATTESTATION_FIELDS');
    }
    const keys = Object.keys(record).sort();
    const expected = [...names].sort();
    if (keys.length !== expected.length || keys.some((key, index) => key !== expected[index])) {
        throw Error('F06_ATTESTATION_FIELDS');
    }
}

function inspectCandidate(directory, materialFile) {
    readPinned(path.join(directory, 'F06-M51-ingresso-operativo-candidata.zip'), scope.candidateArchiveSha256, 16 * 1024 * 1024);
    readPinned(path.join(directory, 'review-subject.json'), scope.reviewBaselineSha256);
    const material = JSON.parse(readPinned(materialFile, scope.materialSha256));
    if (material.operationRef !== scope.operationRef || material.selectedGroupRef !== 'CAL-SERIES-04') {
        throw Error('F06_ATTESTATION_MATERIAL');
    }
    const file = path.join(directory, 'launcher', 'authority.cjs');
    const raw = readPinned(file, authorityPin);
    const instance = {exports: {}};
    const load = vm.compileFunction(raw.toString('utf8'), ['require', 'module', 'exports'], {filename: file});
    load(name => {
        if (name !== 'node:crypto') throw Error('F06_ATTESTATION_AUTHORITY_IMPORT');
        return crypto;
    }, instance, instance.exports);
    const readTrust = instance.exports.readTrust;
    if (typeof readTrust !== 'function') throw Error('F06_ATTESTATION_AUTHORITY_EXPORT');
    return readTrust;
}

function verify({candidateDir, materialPath, attestationRaw, authenticatedAttestationSha256, trustRaw, nowMs}) {
    if (!digest(authenticatedAttestationSha256)) throw Error('F06_ATTESTATION_EXTERNAL_PIN');
    if (!Buffer.isBuffer(attestationRaw) || attestationRaw.length > 65536 ||
        hash(attestationRaw) !== authenticatedAttestationSha256) {
        throw Error('F06_ATTESTATION_EXTERNAL_PIN');
    }
    const statement = JSON.parse(attestationRaw.toString('utf8'));
    if (!Buffer.from(canonical(statement), 'utf8').equals(attestationRaw)) {
        throw Error('F06_ATTESTATION_CANONICAL');
    }
    fields(statement, ['protocol', ...Object.keys(scope), 'trustSha256', 'notBeforeMs', 'expiresAtMs', 'roleBindings']);
    if (statement.protocol !== 'DSG_BKL051_F06_TRUST_ATTESTATION_V1' ||
        Object.entries(scope).some(([field, value]) => statement[field] !== value)) {
        throw Error('F06_ATTESTATION_SCOPE');
    }
    if (!Number.isSafeInteger(nowMs) || !Number.isSafeInteger(statement.notBeforeMs) ||
        !Number.isSafeInteger(statement.expiresAtMs) || statement.expiresAtMs <= statement.notBeforeMs ||
        nowMs < statement.notBeforeMs || nowMs >= statement.expiresAtMs) {
        throw Error('F06_ATTESTATION_TIME');
    }
    if (!digest(statement.trustSha256) || !Buffer.isBuffer(trustRaw) || trustRaw.length > 65536 ||
        hash(trustRaw) !== statement.trustSha256) {
        throw Error('F06_ATTESTATION_TRUST_PIN');
    }
    const readTrust = inspectCandidate(candidateDir, materialPath);
    const trust = readTrust(trustRaw, statement.trustSha256);
    fields(statement.roleBindings, Object.keys(roles));
    const bindings = statement.roleBindings;
    for (const [role, key] of Object.entries(roles)) {
        const binding = bindings[role];
        fields(binding, ['principal', 'spkiSha256']);
        if (typeof binding.principal !== 'string' ||
            !/^[a-z][a-z0-9._-]{1,63}:[a-z0-9][a-z0-9._-]{1,127}$/.test(binding.principal) ||
            binding.spkiSha256 !== hash(Buffer.from(trust[key], 'base64'))) {
            throw Error('F06_ATTESTATION_ROLE_BINDING:' + role);
        }
    }
    if (bindings.ARB.principal === bindings.RQ.principal) throw Error('F06_ATTESTATION_REVIEW_INDEPENDENCE');
    return Object.freeze({
        ...scope,
        attestationSha256: authenticatedAttestationSha256,
        trustSha256: statement.trustSha256,
        expiresAtMs: statement.expiresAtMs,
        authorityVerifierSha256: authorityPin,
        boundRoles: Object.keys(roles),
        status: 'VERIFIED_INPUT_FOR_NEW_FREEZE',
        reviewOrGrantIssued: false,
        admissionRequested: false,
    });
}

module.exports = {verify, canonical, scope, roles};

if (require.main === module) {
    const [candidateDir, materialPath, attestationPath, authenticatedAttestationSha256, trustPath, ...extra] = process.argv.slice(2);
    if (!trustPath || extra.length) throw Error('F06_ATTESTATION_ARGUMENTS');
    const receipt = verify({
        candidateDir, materialPath, authenticatedAttestationSha256,
        attestationRaw: readSmall(attestationPath), trustRaw: readSmall(trustPath), nowMs: Date.now(),
    });
    console.log(JSON.stringify(receipt));
}

