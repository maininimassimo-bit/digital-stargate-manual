'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const {createReviewVerifier} = require('./review_authority.cjs');
const {makeFrozenProbePackage} = require('./reviewed_probe_package.cjs');
const {loadProtectedEntry} = require('./protected_entry.cjs');

const repo = 'O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/';
const version = repo + 'vm-dsg-shared-candidata-python-r17-20261207/';
const descriptions = [
    ['8cafd774c62849b2f9c3193f1f82c98b', 'a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471'],
    ['82b3a29786968f86f95bbc2a6305ea30', '6f384f21cca02d8c41455662f919c28c8eb7e6f79867ce084a8003cfc5a5e9fd'],
];

const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
function canonical(value) {
    if (value !== null && typeof value === 'object') {
        return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
    }
    return JSON.stringify(value);
}

function bytes(value) {
    return Buffer.from(canonical(value));
}

function sign(body, signer) {
    return bytes({body, signature: crypto.sign(null, bytes(body), signer.privateKey).toString('base64')});
}

const reviewerArb = crypto.generateKeyPairSync('ed25519');
const reviewerRq = crypto.generateKeyPairSync('ed25519');
const foreign = crypto.generateKeyPairSync('ed25519');
const scope = 'FULL_API_PROBE_OPERATION';
const protocol = 'DSG_CAL_API_PROBE_SIGNED_REVIEW_V1';
const publicKey = signer => signer.publicKey.export({type:'spki', format:'der'}).toString('base64');
const policy = {protocol:'DSG_CAL_API_PROBE_REVIEW_POLICY_V1', scope,
                arbPublic:publicKey(reviewerArb), rqPublic:publicKey(reviewerRq)};
const rawPolicy = bytes(policy);
const policySha = sha(rawPolicy);
const verify = createReviewVerifier(rawPolicy, policySha);
const FrozenProbePackage = makeFrozenProbePackage(verify);
const checks = [];

function pass(name, exercise) {
    exercise();
    checks.push(name);
}

function reject(name, exercise, expectedError) {
    pass(name, () => assert.throws(exercise, expectedError));
}

for (const [operationRef, subjectSha256] of descriptions) {
    const descriptorPath = version + 'candidate-descriptor-' + operationRef + '.json';
    const raw = fs.readFileSync(descriptorPath);
    assert.equal(sha(raw), subjectSha256);
    const descriptor = JSON.parse(raw);
    assert.equal(descriptor.scope.operationRef, operationRef);
    const body = {protocol, scope, decision:'APPROVED', role:'ARB', subjectSha256, operationRef,
                  nativeStarted:false, evidenceSha256:sha(Buffer.from('test ARB evidence'))};
    const arbRaw = sign(body, reviewerArb);
    const rqBody = {...body, role:'RQ', arbSha256:sha(arbRaw),
                    evidenceSha256:sha(Buffer.from('test RQ evidence'))};
    const rqRaw = sign(rqBody, reviewerRq);
    const selected = descriptorPath.slice(0, -5);
    const arbPath = selected + '.fixture-arb.json';
    const rqPath = selected + '.fixture-rq.json';
    const reviews = new Map([[arbPath, arbRaw], [rqPath, rqRaw]]);
    const allowed = new Set([descriptorPath, ...descriptor.rows.map(row => row.path)]);
    const host = {fs:{readFileSync(file) {
        if (reviews.has(file)) return reviews.get(file);
        assert(allowed.has(file) && !file.includes('/state/'), file);
        return fs.readFileSync(file);
    }}, crypto, require, cp:{spawn() {assert.fail('Process launch during review checks');}}};
    const pin = (file, raw) => ({path:file, sha256:sha(raw), byteLength:raw.length});
    const descriptorPin = pin(descriptorPath, raw);
    const reviewPins = {ARB:pin(arbPath, arbRaw), RQ:pin(rqPath, rqRaw)};
    const label = operationRef.slice(0, 4) + ':';

    pass(label + 'exact approved pair loads the real root definition without admission', () => {
        const packageInstance = new FrozenProbePackage(host, descriptorPin, reviewPins);
        const root = packageInstance.loadRoot();
        assert.equal(typeof root.admitOnce, 'function');
        assert.equal(root.scope.operationRef, operationRef);
    });
    pass(label + 'file change is detected again on the same package and failure is retained', () => {
        const packageInstance = new FrozenProbePackage(host, descriptorPin, reviewPins);
        try {
            reviews.set(rqPath, sign({...rqBody, decision:'BLOCKED'}, reviewerRq));
            assert.throws(() => packageInstance.assertCurrent(), /PIN_CHANGED/);
        } finally {
            reviews.set(rqPath, rqRaw);
        }
        assert.throws(() => packageInstance.loadRoot(), /ORIGINAL_PACKAGE_CONTEXT/);
    });
    reject(label + 'unsigned report', () => verify(bytes(body), rqRaw, subjectSha256, operationRef),
           /F06_AUTHORITY_FIELDS/);
    reject(label + 'same public identity cannot verify both roles',
           () => verify(arbRaw, sign(rqBody, reviewerArb), subjectSha256, operationRef),
           /F06_AUTHORITY_SIGNATURE/);
    reject(label + 'foreign signer', () => verify(sign(body, foreign), rqRaw, subjectSha256, operationRef),
           /F06_AUTHORITY_SIGNATURE/);
    reject(label + 'RQ linked to different ARB bytes',
           () => verify(arbRaw, sign({...rqBody, arbSha256:'0'.repeat(64)}, reviewerRq), subjectSha256, operationRef),
           /RQ_ARB_LINK/);
    reject(label + 'blocked ARB', () => verify(sign({...body, decision:'BLOCKED'}, reviewerArb), rqRaw,
           subjectSha256, operationRef), /REVIEW_SCOPE_ARB/);
    reject(label + 'subject differs', () => verify(arbRaw, rqRaw, '0'.repeat(64), operationRef),
           /REVIEW_SCOPE_ARB/);
    reject(label + 'operation differs', () => verify(arbRaw, rqRaw, subjectSha256, '0'.repeat(32)),
           /REVIEW_SCOPE_ARB/);
    reject(label + 'signed RQ already started native',
           () => verify(arbRaw, sign({...rqBody, nativeStarted:true}, reviewerRq), subjectSha256, operationRef),
           /REVIEW_SCOPE_RQ/);
    reject(label + 'duplicated fields rejected', () => verify(Buffer.from(arbRaw.toString().replace(
           '{"body":', '{"body":null,"body":')), rqRaw, subjectSha256, operationRef), /F06_AUTHORITY_CANONICAL/);
}

reject('foreign policy against original pinned hash', () => createReviewVerifier(bytes(
    {...policy, arbPublic:publicKey(foreign)}), policySha), /TRUST_PIN/);
const sameKey = bytes({...policy, arbPublic:policy.rqPublic});
reject('same key in both role slots', () => createReviewVerifier(sameKey, sha(sameKey)), /INDEPENDENT_KEYS_AND_SCOPE/);
reject('authority unavailable before production entry is pinned', () => loadProtectedEntry(rawPolicy),
       /TRUST_ANCHOR_REQUIRED/);
reject('no alternate unguarded package class', () => makeFrozenProbePackage(undefined),
       /PROTECTED_REVIEW_VERIFIER_REQUIRED/);

console.log(JSON.stringify({schema:'BKL046_API_PROBE_R4_R18_AUTHORITY_TEST_V1', checks, subjects:descriptions,
    ephemeralKeys:true, productionPolicyInstalled:false, nativeAdmissionRequested:false,
    canonicalRegistryAccesses:0, pixInsightStarted:false}, null, 2));
