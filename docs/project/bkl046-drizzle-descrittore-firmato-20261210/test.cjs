'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const encode = value => Buffer.from(JSON.stringify(value));
const root = path.resolve(process.argv[2] ?? path.join(__dirname, '..'));
const subjectRaw = fs.readFileSync(path.join(root, 'subject.json'));
const subject = JSON.parse(subjectRaw);
const runtime = path.join(root, 'runtime');
const legacy = process.argv[3] === 'v8';
const descriptor = subject.memberSha256[legacy ? 'authority/protocollo.json' : 'authority/layout-descriptor.json'];
const subjectSha256 = digest(subjectRaw);
const {verifyAuthority} = require(path.join(runtime, 'autorita.cjs'));
const folder = fs.mkdtempSync(path.join(fs.realpathSync.native(os.tmpdir()), 'bkl046-review-fixture-'));
const roles = {ARB: crypto.generateKeyPairSync('ed25519'), RQ: crypto.generateKeyPairSync('ed25519'),
    DEPLOY: crypto.generateKeyPairSync('ed25519')};
const created = new Set();
const now = Date.now();
const other = '0'.repeat(64);

function store(name, raw) {
    fs.writeFileSync(path.join(folder, name), raw);
    created.add(name);
    return digest(raw);
}
function signed(role, body) {
    return store(role + '.json', encode({body,
        signature: crypto.sign(null, encode(body), roles[role].privateKey).toString('base64')}));
}
function authority(changedRole, withoutDescriptor = false) {
    const trust = {schema: 'BKL046_DRIZZLE_AUTHORITY_TRUST_V1'};
    for (const [role, key] of Object.entries(roles)) trust[role] = key.publicKey.export({type: 'spki', format: 'der'}).toString('base64');
    const trustSha256 = store('trust.json', encode(trust));
    const providerEnrollmentSha256 = 'f'.repeat(64);
    const {operation, providerSha256, r4ManifestSha256} = subject;
    const common = {operation, subjectSha256, host: 'DSG-SHARED', issuedMs: now - 1000, expiresMs: now + 60000};
    const fields = role => {
        const row = {...common};
        if (!(withoutDescriptor && role === changedRole)) row.descriptorSha256 = role === changedRole ? other : descriptor;
        return row;
    };
    const version = legacy ? 'V1' : 'V2';
    const arbSha256 = signed('ARB', {...fields('ARB'), schema: 'BKL046_DRIZZLE_EXACT_REVIEW_' + version,
        role: 'ARB', decision: 'APPROVED'});
    const rqSha256 = signed('RQ', {...fields('RQ'), schema: 'BKL046_DRIZZLE_EXACT_REVIEW_' + version,
        role: 'RQ', decision: 'APPROVED', arbSha256});
    signed('DEPLOY', {...fields('DEPLOY'), schema: 'BKL046_DRIZZLE_EXACT_DEPLOYMENT_' + version,
        providerSha256, r4ManifestSha256, providerEnrollmentSha256, arbSha256, rqSha256});
    return {subjectSha256, descriptorSha256: descriptor, providerSha256, r4ManifestSha256,
        providerEnrollmentSha256, trustSha256};
}

try {
    const policy = authority();
    assert(verifyAuthority(folder, policy, now).deploymentAuthenticated);
    if (legacy) {
        assert(verifyAuthority(folder, {...policy, descriptorSha256: other}, now).deploymentAuthenticated);
        console.log(JSON.stringify({version: 'v8', candidateSha256: subjectSha256,
            substitutedPolicyDescriptorAccepted: true, ephemeralKeys: true, admissionRequested: false}));
    } else {
        const {packageSubject} = require(path.join(runtime, 'operatore.cjs'));
        const {enrolled} = require(path.join(runtime, 'provider_enrollment.cjs'));
        assert.equal(verifyAuthority(folder, policy, now).descriptorSha256, descriptor);
        assert.equal(packageSubject(root, policy).operation, subject.operation);
        assert.throws(() => packageSubject(root, {...policy, descriptorSha256: other}), /descriptor pin differs/);
        assert.throws(() => verifyAuthority(folder, {...policy, descriptorSha256: other}, now), /authority subject or scope differs/);
        for (const role of ['ARB', 'RQ', 'DEPLOY']) {
            assert.throws(() => verifyAuthority(folder, authority(role), now), /authority subject or scope differs/);
            assert.throws(() => verifyAuthority(folder, authority(role, true), now), /authority subject or scope differs/);
        }
        const enrollment = {subjectSha256, descriptorSha256: descriptor, providerSha256: policy.providerSha256,
            directory: folder, runDirectory: 'O:\\BKL046-Drizzle-pipe-smoke-' + 'a'.repeat(32)};
        function parse(scope, version = 'V4') {
            const body = {...enrollment, schema: 'BKL046_DRIZZLE_PROVIDER_ENROLLMENT_' + version,
                operation: subject.operation, host: 'DSG-SHARED', sessionNonce: 'a'.repeat(64),
                expiresMs: now + 60000, witnessAppId: 'witness', witnessSession: 2, terminalControlLabel: 'Testimone',
                ownerPublic: roles.ARB.publicKey.export({type: 'spki', format: 'der'}).toString('base64'),
                peerPublic: roles.RQ.publicKey.export({type: 'spki', format: 'der'}).toString('base64')};
            const signature = crypto.sign(null, encode(body), roles.DEPLOY.privateKey).toString('base64');
            const raw = encode({body, signature});
            return enrolled(raw, {providerEnrollmentSha256: digest(raw), deploymentPublicKey: roles.DEPLOY.publicKey}, scope, now);
        }
        assert.equal(parse(enrollment).descriptorSha256, descriptor);
        assert.throws(() => parse({...enrollment, descriptorSha256: other}), /provider enrollment scope differs/);
        assert.throws(() => parse(enrollment, 'V3'), /provider enrollment scope differs/);
        console.log(JSON.stringify({version: 'v9', candidateSha256: subjectSha256, descriptorSha256: descriptor,
            signedRolesVerified: 3, changedOrMissingDescriptorRejected: 8, providerChangedOrHistoricalScopeRejected: 2,
            ephemeralKeys: true, admissionRequested: false}));
    }
} finally {
    for (const leaf of created) fs.unlinkSync(path.join(folder, leaf));
    fs.rmdirSync(folder);
}
