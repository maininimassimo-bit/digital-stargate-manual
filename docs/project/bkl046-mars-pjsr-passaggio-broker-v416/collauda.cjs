'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {prepare, encode, SERVICE_SID} = require('./passaggio.cjs');
const root = path.dirname(__dirname);
const authorityFile = path.join(root, 'BKL046-MARS-PJSR-autorita-terminale-v378', 'autorita.cjs');
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
assert.equal(digest(fs.readFileSync(authorityFile)), '433977a098e0e73ac41360d2e5a51652396c3c20698c2faba59d585208676502');
const {operation, plan, image, manifest} = require(authorityFile);
const registry = 'K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1\\state\\active.json';
const before = fs.readFileSync(registry);

function model(expired = false) {
    const roles = Object.fromEntries(['arb', 'rq', 'deployment', 'operator']
        .map(role => [role, crypto.generateKeyPairSync('ed25519')]));
    const signed = (body, role) => encode({
        body, signature: crypto.sign(null, encode(body), roles[role].privateKey).toString('base64'),
    });
    const launcherRaw = fs.readFileSync(path.join(root, 'BKL046-MARS-PJSR-SCM-client-v389', 'launcher-manifest.json'));
    const profileRaw = encode({scope: 'fixture only'});
    const launcherSha256 = digest(launcherRaw), profileSha256 = digest(profileRaw);
    const common = {
        operation, host: 'DSG-SHARED', launcherSha256, profileSha256,
        planSha256: plan, pixInsightSha256: image, r4ManifestSha256: manifest,
    };
    const trust = {
        schema: 'MARS_PJSR_ROLE_TRUST_V1',
        ...Object.fromEntries(Object.entries(roles).map(([role, pair]) =>
            [role, pair.publicKey.export({format: 'der', type: 'spki'}).toString('base64')])),
    };
    const trustRaw = encode(trust), trustSha256 = digest(trustRaw);
    const subjectRaw = encode({schema: 'MARS_PJSR_NATIVE_SUBJECT_V2', ...common});
    const subjectSha256 = digest(subjectRaw);
    const approval = {schema: 'MARS_PJSR_REVIEW_V1', operation, decision: 'APPROVED', subjectSha256};
    const arbRaw = signed({...approval, role: 'ARB'}, 'arb');
    const rqRaw = signed({...approval, role: 'RQ', arbSha256: digest(arbRaw)}, 'rq');
    const now = Date.now();
    const enrollmentRaw = signed({
        schema: 'MARS_PJSR_ENROLLMENT_V2', ...common, trustSha256, subjectSha256, arbSha256: digest(arbRaw),
        rqSha256: digest(rqRaw), operator: trust.operator, request: 'a'.repeat(32), nonce: 'b'.repeat(32),
        notBeforeMs: now-6000, expiresAtMs: expired ? now-1 : now+120000,
    }, 'deployment');
    const generated = crypto.generateKeyPairSync('ed25519').publicKey.export({format: 'der', type: 'spki'});
    const cipher = Buffer.from('synthetic ciphertext');
    const envelope = {
        schema: 'BKL046_MARS_PJSR_BOOTSTRAP_KEY_V1', serviceSid: SERVICE_SID,
        publicDer: generated.toString('base64'), publicSha256: digest(generated),
        cipher: cipher.toString('base64'), cipherSha256: digest(cipher),
    };
    const bootstrapRaw = Buffer.from(JSON.stringify(envelope) + '\n');
    return {
        basis: {
            bundleSha256: digest(bootstrapRaw), brokerPublicSha256: digest(generated), trustSha256,
            subjectSha256, launcherSha256, profileSha256, workloadSha256: 'c'.repeat(64),
            nodeSha256: 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484',
            pythonSha256: 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d',
            registryDirectoryIdentity: '1:2:3', claimDirectoryIdentity: '1:4:5', operatorSid: 'S-1-5-21-1-2-3-1000',
        },
        bootstrapRaw, review: {trustRaw, subjectRaw, arbRaw, rqRaw, enrollmentRaw}, launcherRaw, profileRaw,
    };
}

const input = model();
const output = prepare(input);
const worker = JSON.parse(output.get('worker-config.json'));
const service = JSON.parse(output.get('service/service-config.json'));
const client = JSON.parse(output.get('configuration.json'));
assert.equal(worker.keyBlobSha256, digest(output.get('broker-key.dpapi')));
assert.equal(client.brokerPublicSha256, digest(output.get('broker.pub.der')));
assert.equal(worker.brokerPublicSha256, client.brokerPublicSha256);
assert.equal(worker.python, service.python);
assert.equal(service.workerPolicySha256, digest(output.get('worker-config.json')));
assert.equal(client.serviceConfigurationSha256, digest(output.get('service/service-config.json')));
assert.equal(client.request, 'a'.repeat(32));
assert.equal(client.nonce, 'b'.repeat(32));
assert.deepEqual(prepare(input), output);
const tampered = JSON.parse(input.bootstrapRaw);
const modified = Buffer.from('rewritten synthetic blob');
tampered.cipher = modified.toString('base64');
tampered.cipherSha256 = digest(modified);
const rehashed = Buffer.from(JSON.stringify(tampered) + '\n');
const failures = [
    ['changedCipherWithRecomputedInnerPin', {...input, bootstrapRaw: rehashed}, /PJSR_HANDOFF_BOOTSTRAP_PIN/],
    ['wrongPublicKey', {...input, basis: {...input.basis, brokerPublicSha256: '0'.repeat(64)}}, /PJSR_HANDOFF_BROKER_PIN/],
    ['alteredProfile', {...input, profileRaw: encode({scope: 'altered'})}, /PJSR_HANDOFF_LAUNCHER_OR_PROFILE/],
    ['wrongTrustPin', {...input, basis: {...input.basis, trustSha256: '0'.repeat(64)}}, /PJSR_AUTH_PIN/],
    ['reviewFromOtherChain', {...input, review: {...input.review, rqRaw: model().review.rqRaw}}, /MARS_AUTH_SIGNATURE/],
    ['expiredEnrollment', model(true), /PJSR_AUTH_ENROLLMENT_EXPIRED/],
    ['runtimeMismatch', {...input, basis: {...input.basis, nodeSha256: '0'.repeat(64)}}, /PJSR_HANDOFF_RUNTIME/],
    ['invalidDirectoryIdentity', {...input, basis: {...input.basis, claimDirectoryIdentity: '1:4'}}, /PJSR_HANDOFF_DIRECTORY/],
];
for (const [, material, error] of failures) assert.throws(() => prepare(material), error);
assert.deepEqual(fs.readFileSync(registry), before);
const report = {
    schema: 'BKL046_MARS_PJSR_HANDOFF_FIXTURE_V1',
    actualLauncherManifest: true, ephemeralRoleKeys: true, signedChainValidated: true,
    identicalClientWorkerPublicPin: true, linkedScmPolicyPin: true, unchangedCanonical: true,
    outputFilesStaged: false, productionKeysIssued: false, canonicalAdmission: false,
    dpapiBlobSynthetic: true, rejected: failures.map(row => row[0]),
};
fs.writeFileSync(process.argv[2], JSON.stringify(report, null, 2) + '\n', {flag: 'wx', flush: true});
console.log(JSON.stringify(report));
