'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const SUBJECT = '6907e92810b69e55e7306e6ea8a854054600da480ef4d733a33e4a7efe718921';
const ARCHIVE = 'fed451da98f768b5492b215605bc1c33e1ef1d9c4013a5b3a0290d86b455f93f';
const OPERATION = 'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001';
const SCOPE = 'BKL046_IGAPS_COMPLETE_VM_LAUNCHER';
const ROLES = ['arb', 'rq', 'deployment', 'enrollment', 'supervisor'];
const SCHEMAS = {arb: 'BKL046_IGAPS_ARB_APPROVAL_V1', rq: 'BKL046_IGAPS_RQ_APPROVAL_V1'};
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const limit = 65536;

function decode(text) {
    assert.equal(typeof text, 'string', 'IGAPS_REVIEW_BASE64');
    const raw = Buffer.from(text, 'base64');
    assert.equal(raw.toString('base64'), text, 'IGAPS_REVIEW_BASE64');
    return raw;
}

function packet(raw) {
    assert(Buffer.isBuffer(raw) && raw.length > 0 && raw.length <= limit, 'IGAPS_REVIEW_RECORD_SIZE');
    return JSON.parse(raw);
}

function readFolder(folder, withRq) {
    const required = withRq ? ['trust', 'arb', 'rq'] : ['trust', 'arb'];
    const resolved = fs.realpathSync.native(folder);
    return Object.fromEntries(required.map(role => {
        const file = path.join(resolved, role + '.json');
        const stat = fs.lstatSync(file);
        assert(stat.isFile() && !stat.isSymbolicLink() && stat.size <= limit, 'IGAPS_REVIEW_FILE:' + role);
        return [role, fs.readFileSync(file)];
    }));
}

function verify(records, trustPin, withRq) {
    assert(/^[a-f0-9]{64}$/.test(trustPin), 'IGAPS_REVIEW_ATTESTED_PIN_REQUIRED');
    const trust = packet(records.trust);
    assert.equal(hash(records.trust), trustPin, 'IGAPS_REVIEW_ATTESTED_PIN_MISMATCH');
    assert(trust.schema === 'BKL046_IGAPS_COMPLETE_ROLE_TRUST_V1' && trust.scope === SCOPE &&
        trust.subjectSha256 === SUBJECT, 'IGAPS_REVIEW_TRUST_SCOPE');
    const keys = Object.fromEntries(ROLES.map(role => {
        const raw = decode(trust.keys[role]);
        const key = crypto.createPublicKey({key: raw, type: 'spki', format: 'der'});
        assert(key.asymmetricKeyType === 'ed25519' && key.export({type: 'spki', format: 'der'}).equals(raw),
            'IGAPS_REVIEW_PUBLIC_KEY:' + role);
        return [role, key];
    }));
    assert.equal(new Set(ROLES.map(role => trust.keys[role])).size, ROLES.length, 'IGAPS_REVIEW_REUSED_KEY');

    function signed(role) {
        const raw = records[role];
        const record = packet(raw);
        const body = decode(record.bodyBase64);
        const signature = decode(record.signature);
        assert(body.length <= 8192 && signature.length === 64 &&
            crypto.verify(null, body, keys[role], signature), 'IGAPS_REVIEW_SIGNATURE:' + role);
        const value = JSON.parse(body);
        assert(value.schema === SCHEMAS[role] && value.scope === SCOPE && value.operation === OPERATION &&
            value.subjectSha256 === SUBJECT && value.decision === 'APPROVED', 'IGAPS_REVIEW_SCOPE:' + role);
        return {value, sha256: hash(raw)};
    }

    const arb = signed('arb');
    const rq = withRq ? signed('rq') : undefined;
    if (rq) assert.equal(rq.value.arbSha256, arb.sha256, 'IGAPS_REVIEW_RQ_ARB_BINDING');
    return {schema: 'BKL046_IGAPS_V7_INDEPENDENT_REVIEW_READBACK_V1', subjectSha256: SUBJECT,
        trustSha256: trustPin, arbSha256: arb.sha256, rqSha256: rq?.sha256 ?? null,
        status: rq ? 'ARB_AND_RQ_VERIFIED' : 'ARB_VERIFIED_RQ_PENDING',
        deploymentVerified: false, enrollmentConsumed: false, admissionRequested: false};
}

function main() {
    const [stage, folder, trustPin, candidate] = process.argv.slice(2);
    assert.equal(process.env.COMPUTERNAME?.toUpperCase(), 'DSG-SHARED');
    assert(process.argv.length === 6 && ['arb', 'both'].includes(stage) &&
        path.isAbsolute(folder) && path.isAbsolute(candidate),
        'Usage: node verifica.cjs <arb|both> <receipt directory> <attested trust sha256> <v7 candidate zip>');
    const file = fs.statSync(candidate);
    assert(file.isFile() && file.size <= 1024 * 1024 && hash(fs.readFileSync(candidate)) === ARCHIVE,
        'IGAPS_REVIEW_CANDIDATE_PIN');
    console.log(JSON.stringify(verify(readFolder(folder, stage === 'both'), trustPin, stage === 'both'), null, 2));
}

module.exports = {verify, SUBJECT, OPERATION, SCOPE};
if (require.main === module) {
    try { main(); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
