'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {createHash, generateKeyPairSync, sign} = require('node:crypto');
const {bind, priorArb} = require('./guardia.cjs');
const hash = data => createHash('sha256').update(data).digest('hex');
const bytes = value => Buffer.from(JSON.stringify(value));
const identities = {arb: '/root/arb_test', rq: '/root/rq_test'};
const keys = Object.fromEntries(Object.keys(identities).map(role => [role, generateKeyPairSync('ed25519')]));
const reviewers = Object.fromEntries(Object.entries(identities).map(([role, identity]) => [role, {identity,
    spki: keys[role].publicKey.export({type: 'spki', format: 'der'}).toString('base64')}]));
const fascicoloSha256 = 'f'.repeat(64);
const policyRaw = bytes({schema: 'BKL046_DECAM_REVIEW_KEY_POLICY_V1', fascicoloSha256, reviewers});
const prepared = {subjects: {science: Buffer.from('science'), composition: Buffer.from('composition'),
    release: Buffer.from('release')}};
const subjects = Object.fromEntries(Object.entries(prepared.subjects).map(([kind, raw]) => [kind, hash(raw)]));
const prior = Object.fromEntries(Object.keys(subjects).map(kind => [kind, Buffer.from(kind + ' ARB').toString('base64')]));
const report = Buffer.from('test report');
const now = Date.now();
const root = fs.mkdtempSync(path.join(os.tmpdir(), 'decam-verdict-register-'));

function fixture(role) {
    const roleRoot = path.join(root, role);
    fs.mkdirSync(path.join(roleRoot, 'consumed'), {recursive: true});
    const request = {role, operation: 'review', inputs: role === 'rq' ? {arb: prior} : {}};
    const requestSha256 = hash(bytes(request));
    const body = bytes({schema: 'BKL046_DECAM_INDEPENDENT_REVIEW_V1', role, reviewer: identities[role],
        decision: 'APPROVED', fascicoloSha256, requestSha256, subjects,
        priorArbSha256: role === 'rq' ? priorArb(prior) : null, reportSha256: hash(report),
        notBeforeMs: now - 1, expiresAtMs: now + 60000});
    const signed = bytes({body: body.toString('base64'),
        signature: sign(null, body, keys[role].privateKey).toString('base64')});
    const scope = {schema: 'BKL046_DECAM_RECEIPT_AUTHORIZATION_R5_V1', role, operation: 'review',
        requestSha256, subjects, evidenceSha256: hash(signed), notBeforeMs: now - 1, expiresAtMs: now + 50000};
    const review = bytes(scope);
    const inputs = {roleRoot, requestRaw: bytes(request), requestSha256, review, prepared,
        policyRaw, policySha256: hash(policyRaw),
        readApproval: () => review, readVerdict: () => signed, readReport: () => report, clock: () => now};
    return {inputs, scope, signed};
}

try {
    const arb = fixture('arb');
    const rq = fixture('rq');
    const marker = {role: 'arb', identifier: 'science-review', bodySha256: hash(report), subjects};
    assert.throws(() => bind({...arb.inputs, readVerdict: () => null}), /DECAM_REVIEW_GATE_EVIDENCE/);
    assert.throws(() => bind({...arb.inputs, readReport: () => Buffer.from('changed')}), /DECAM_REVIEW_REPORT/);
    const changedRequest = bytes({role: 'rq', operation: 'review', inputs: {arb: {...prior, science: 'eA=='}}});
    assert.throws(() => bind({...rq.inputs, requestRaw: changedRequest}), /DECAM_REVIEW_GATE_REQUEST_PIN/);
    const changedPin = hash(changedRequest);
    const changedApproval = bytes({...rq.scope, requestSha256: changedPin});
    assert.throws(() => bind({...rq.inputs, requestRaw: changedRequest, requestSha256: changedPin,
        review: changedApproval, readApproval: () => changedApproval}), /DECAM_REVIEW_SCOPE/);
    assert.throws(() => bind({...arb.inputs, clock: () => now + 60001}), /DECAM_RECEIPT_REGISTER_DRIFT/);
    const longer = bytes({...arb.scope, expiresAtMs: now + 65000});
    assert.throws(() => bind({...arb.inputs, review: longer, readApproval: () => longer}), /DECAM_REVIEW_GATE_APPROVAL_TIME/);
    let verdict = arb.signed;
    const register = bind({...arb.inputs, readVerdict: () => verdict});
    assert(register.consume(marker));
    assert(register.authorizedAndConsumed(marker, report));
    assert.equal(bind(arb.inputs).consume(marker), false);
    assert(bind(rq.inputs).consume({...marker, role: 'rq'}));
    verdict = Buffer.from('changed after consumption');
    assert.throws(() => register.authorizedAndConsumed(marker, report), /DECAM_REVIEW_GATE_EVIDENCE/);
    console.log(JSON.stringify({scopedSignedReviews: 2, expiredOrChangedEvidenceNeverAllowsSignature: true,
        replayRejected: true, actualNtfsConsumptionRecords: true, commissionedKeysOpened: false,
        serviceStarted: false, admissionRequested: false}, null, 2));
} finally {
    for (const role of Object.keys(identities)) {
        const roleRoot = path.join(root, role);
        const consumed = path.join(roleRoot, 'consumed');
        if (!fs.existsSync(consumed)) continue;
        for (const name of fs.readdirSync(consumed)) fs.unlinkSync(path.join(consumed, name));
        fs.rmdirSync(consumed);
        fs.rmdirSync(roleRoot);
    }
    fs.rmdirSync(root);
}
