'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {inspect, SUBJECT, DESCRIPTOR} = require('./verifica.cjs');

const parent = path.resolve(__dirname, '../BKL046-Drizzle-Descrittore-Firmato-20261210');
const candidate = path.join(parent, 'build-a', 'candidate');
const archive = path.join(parent, 'BKL046-Drizzle-launcher-candidate-rilascio-v9.zip');
const manifest = JSON.parse(fs.readFileSync(path.join(candidate, 'subject.json')));
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const encode = value => Buffer.from(JSON.stringify(value));
const folder = fs.mkdtempSync(path.join(fs.realpathSync.native(os.tmpdir()), 'bkl046-intake-test-'));
const keys = Object.fromEntries(['ARB', 'RQ', 'DEPLOY', 'OWNER', 'PEER']
    .map(role => [role, crypto.generateKeyPairSync('ed25519')]));
const publicKey = role => keys[role].publicKey.export({type: 'spki', format: 'der'}).toString('base64');
const store = (file, raw) => { fs.writeFileSync(path.join(folder, file), raw); return hash(raw); };
const sign = (file, role, body) => store(file, encode({body,
    signature: crypto.sign(null, encode(body), keys[role].privateKey).toString('base64')}));
const trustPin = store('trust.json', encode({schema: 'BKL046_DRIZZLE_AUTHORITY_TRUST_V1',
    ARB: publicKey('ARB'), RQ: publicKey('RQ'), DEPLOY: publicKey('DEPLOY')}));
const now = Date.now();
const enrollment = {schema: 'BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V4', operation: manifest.operation,
    host: 'DSG-SHARED', subjectSha256: SUBJECT, descriptorSha256: DESCRIPTOR, providerSha256: manifest.providerSha256,
    directory: folder, runDirectory: 'O:\\BKL046-Drizzle-pipe-smoke-' + 'a'.repeat(32),
    witnessSession: 2, witnessAppId: 'witness', terminalControlLabel: 'Terminale testimone',
    sessionNonce: 'b'.repeat(64), ownerPublic: publicKey('OWNER'), peerPublic: publicKey('PEER'), expiresMs: now + 60000};
const common = {operation: manifest.operation, host: 'DSG-SHARED', subjectSha256: SUBJECT,
    descriptorSha256: DESCRIPTOR, issuedMs: now - 1000, expiresMs: now + 60000};

function dossier({deploymentSigner = 'DEPLOY', descriptor = DESCRIPTOR, oldEnrollment = false, wrongArb = false} = {}) {
    const providerEnrollmentSha256 = sign('provider-enrollment.json', 'DEPLOY',
        {...enrollment, schema: oldEnrollment ? enrollment.schema.replace('V4', 'V3') : enrollment.schema});
    const arbSha256 = sign('ARB.json', 'ARB', {...common, schema: 'BKL046_DRIZZLE_EXACT_REVIEW_V2',
        descriptorSha256: descriptor, role: 'ARB', decision: 'APPROVED'});
    const rqSha256 = sign('RQ.json', 'RQ', {...common, schema: 'BKL046_DRIZZLE_EXACT_REVIEW_V2',
        role: 'RQ', decision: 'APPROVED', arbSha256: wrongArb ? '0'.repeat(64) : arbSha256});
    sign('DEPLOY.json', deploymentSigner, {...common, schema: 'BKL046_DRIZZLE_EXACT_DEPLOYMENT_V2',
        providerSha256: manifest.providerSha256, r4ManifestSha256: manifest.r4ManifestSha256,
        arbSha256, rqSha256, providerEnrollmentSha256});
}

try {
    const verify = () => inspect(candidate, archive, folder, trustPin);
    dossier();
    assert(verify().authorityVerified);
    assert.throws(() => inspect(candidate, archive, folder, '0'.repeat(64)), /attested trust digest differs/);
    dossier({wrongArb: true});
    assert.throws(verify, /RQ must approve this exact ARB/);
    dossier({deploymentSigner: 'OWNER'});
    assert.throws(verify, /invalid role signature/);
    dossier({descriptor: '0'.repeat(64)});
    assert.throws(verify, /authority subject or scope differs/);
    dossier({oldEnrollment: true});
    assert.throws(verify, /provider enrollment scope differs/);
    dossier();
    sign('provider-enrollment.json', 'DEPLOY', {...enrollment, terminalControlLabel: 'Altro'});
    assert.throws(verify, /deployment does not bind both reviews and the provider/);
    dossier();
    assert(verify().authorityVerified);
    console.log(JSON.stringify({exactArchiveAndMembersVerified: true, exactRoleAndEnrollmentFixtureVerified: true,
        failedVariants: 6, ephemeralKeys: true, installed: false, admissionRequested: false, pixInsightStarted: false}));
} finally {
    for (const leaf of ['trust.json', 'ARB.json', 'RQ.json', 'DEPLOY.json', 'provider-enrollment.json']) {
        const file = path.join(folder, leaf);
        if (fs.existsSync(file)) fs.unlinkSync(file);
    }
    fs.rmdirSync(folder);
}
