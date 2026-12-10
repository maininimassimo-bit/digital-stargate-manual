'use strict';
const assert = require('node:assert/strict');
const {createHash, generateKeyPairSync, randomBytes, sign} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {enrolled, runDirectoryFor} = require('./provider_enrollment.cjs');
const {makeRunObserver} = require('./run_observer.cjs');

const subjectRaw = fs.readFileSync(path.join(__dirname, '..', 'subject.json'));
const subject = JSON.parse(subjectRaw);
const digest = value => createHash('sha256').update(value).digest('hex');
const der = pair => pair.publicKey.export({type: 'spki', format: 'der'}).toString('base64');
const roles = Array.from({length: 3}, () => generateKeyPairSync('ed25519'));
const expected = {subjectSha256: digest(subjectRaw), providerSha256: subject.providerSha256,
    directory: __dirname, runDirectory: 'O:\\BKL046-Drizzle-pipe-smoke-' + randomBytes(16).toString('hex')};
const body = {...expected, schema: 'BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V3',
    operation: 'BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001', host: 'DSG-SHARED',
    witnessAppId: 'witness-app', witnessSession: 2, terminalControlLabel: 'Terminale testimone',
    sessionNonce: randomBytes(32).toString('hex'), expiresMs: Date.now() + 45000,
    ownerPublic: der(roles[1]), peerPublic: der(roles[2])};

function open(value, scope = expected) {
    const signature = sign(null, Buffer.from(JSON.stringify(value)), roles[0].privateKey).toString('base64');
    const raw = Buffer.from(JSON.stringify({body: value, signature}));
    return enrolled(raw, {providerEnrollmentSha256: digest(raw), deploymentPublicKey: roles[0].publicKey}, scope);
}

async function main() {
    const enrollment = open(body);
    assert.equal(runDirectoryFor(enrollment), expected.runDirectory);
    assert.throws(() => makeRunObserver({...enrollment}), /verified provider enrollment required/);
    assert.throws(() => open({...body, schema: body.schema.replace('V3', 'V2')}), /enrollment scope differs/);
    assert.throws(() => open({...body, runDirectory: body.runDirectory + '\\..\\other'}), /signed run directory differs/);
    assert.throws(() => open(body, {...expected, runDirectory: body.runDirectory.slice(0, -1) + 'z'}),
        /signed run directory differs/);
    assert.throws(() => fs.lstatSync(expected.runDirectory), {code: 'ENOENT'});
    const observer = makeRunObserver(enrollment);
    await assert.rejects(observer.inspectOriginal({expires: Date.now() - 10}), /independent run observation expired/);
    await assert.rejects(observer.readReceipt({expires: Date.now() + 10000}), /FileNotFoundError/);
    assert.throws(() => fs.lstatSync(expected.runDirectory), {code: 'ENOENT'});
    console.log(JSON.stringify({signedDirectoryBound: true, historicalScopeRejected: true, rewrittenScopeRejected: true,
        unsignedEnrollmentRejected: true, expiredReadRejected: true, absentRunRejectedByPinnedPython: true,
        absentRunPreserved: true, admissionRequested: false, pixInsightStarted: false}));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
