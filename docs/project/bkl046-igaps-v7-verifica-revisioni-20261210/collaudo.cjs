'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const {verify, SUBJECT, OPERATION, SCOPE} = require('./verifica.cjs');

const OLD = 'f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766';
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const json = value => Buffer.from(JSON.stringify(value));

function fixture() {
    const roles = ['arb', 'rq', 'deployment', 'enrollment', 'supervisor'];
    const keys = Object.fromEntries(roles.map(role => [role, crypto.generateKeyPairSync('ed25519')]));
    const publicKeys = Object.fromEntries(roles.map(role =>
        [role, keys[role].publicKey.export({type: 'spki', format: 'der'}).toString('base64')]));
    const root = keySet => json({schema: 'BKL046_IGAPS_COMPLETE_ROLE_TRUST_V1', scope: SCOPE,
        subjectSha256: SUBJECT, keys: keySet});
    const sign = (role, extra = {}) => {
        const body = json({schema: 'BKL046_IGAPS_' + role.toUpperCase() + '_APPROVAL_V1',
            scope: SCOPE, operation: OPERATION, subjectSha256: SUBJECT, decision: 'APPROVED', ...extra});
        return json({bodyBase64: body.toString('base64'),
            signature: crypto.sign(null, body, keys[role].privateKey).toString('base64')});
    };
    const trust = root(publicKeys);
    const arb = sign('arb');
    const rq = sign('rq', {arbSha256: hash(arb)});
    return {records: {trust, arb, rq}, sign, duplicateKeyRoot: root({...publicKeys, rq: publicKeys.arb})};
}

function main() {
    const {records, sign, duplicateKeyRoot} = fixture();
    const pin = hash(records.trust);
    const arb = verify({trust: records.trust, arb: records.arb}, pin, false);
    const pair = verify(records, pin, true);
    assert.equal(arb.status, 'ARB_VERIFIED_RQ_PENDING');
    assert.equal(arb.rqSha256, null);
    assert.equal(pair.status, 'ARB_AND_RQ_VERIFIED');
    assert.equal(pair.rqSha256, hash(records.rq));
    assert.equal(pair.arbSha256, arb.arbSha256);
    assert.equal(pair.deploymentVerified, false);
    assert.equal(pair.admissionRequested, false);

    assert.throws(() => verify(fixture().records, pin, true), /IGAPS_REVIEW_ATTESTED_PIN_MISMATCH/);
    assert.throws(() => verify({...records, arb: sign('arb', {subjectSha256: OLD})}, pin, false),
        /IGAPS_REVIEW_SCOPE:arb/);
    assert.throws(() => verify({...records, rq: sign('rq', {arbSha256: 'f'.repeat(64)})}, pin, true),
        /IGAPS_REVIEW_RQ_ARB_BINDING/);
    assert.throws(() => verify({...records, rq: fixture().records.rq}, pin, true), /IGAPS_REVIEW_SIGNATURE:rq/);
    assert.throws(() => verify({...records, trust: duplicateKeyRoot}, hash(duplicateKeyRoot), true),
        /IGAPS_REVIEW_REUSED_KEY/);
    assert.throws(() => verify({...records, rq: undefined}, pin, true), /IGAPS_REVIEW_RECORD_SIZE/);

    const folder = fs.mkdtempSync(path.join(fs.realpathSync.native(os.tmpdir()), 'igaps-v7-review-'));
    const candidate = path.resolve(__dirname,
        '../BKL046-IGAPS-v7-Rilettura-Rilascio-20261210/candidata-igaps-v7.zip');
    const call = stage => JSON.parse(execFileSync(process.execPath,
        [path.join(__dirname, 'verifica.cjs'), stage, folder, pin, candidate]));
    for (const role of ['trust', 'arb']) fs.writeFileSync(path.join(folder, role + '.json'), records[role], {flag: 'wx'});
    assert.deepEqual(call('arb'), arb);
    fs.writeFileSync(path.join(folder, 'rq.json'), records.rq, {flag: 'wx'});
    assert.deepEqual(call('both'), pair);

    console.log(JSON.stringify({schema: 'BKL046_IGAPS_V7_REVIEW_INTAKE_FIXTURE_V1',
        subjectSha256: SUBJECT, acceptedTestStages: [arb.status, pair.status],
        refused: ['different-trust-root', 'old-v6-subject', 'unlinked-rq', 'foreign-rq-signature',
            'reused-role-key', 'missing-rq'], productionReviewsVerified: false,
        commandLineVerified: true, admissionRequested: false, nativeExecutions: 0, scientificClosures: 0}, null, 2));
}

main();
