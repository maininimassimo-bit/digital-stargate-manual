'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const PIN = /^[a-f0-9]{64}$/;
const SUBJECT_PIN = 'b11dd36f2d582f1c4b68d01c6c6292f4cff3774774462ac3bac84b24be9b8532';
const MANIFEST_PIN = 'e2b486fd16151d047a1431b0850fa20e719db76305ad37b14c7066d6e090c383';
const VERIFIER_PIN = 'b1d5533d61e47f62c4f9bd5fbbf898d6d3f57d84e472fb9d6732df668fa641c5';
const NODE_PIN = 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const EXPECTED_FILES = ['apply.json', 'arb.json', 'rq.json', 'subject.json', 'trust.json'];

function digest(raw) {
    return crypto.createHash('sha256').update(raw).digest('hex');
}

function boundedRead(file) {
    const stat = fs.lstatSync(file);
    assert(stat.isFile() && !stat.isSymbolicLink() && stat.size > 0 && stat.size <= 32768,
        'MARS_PREFLIGHT_PACKET_TYPE_OR_SIZE');
    const raw = fs.readFileSync(file);
    assert.equal(raw.length, stat.size, 'MARS_PREFLIGHT_PACKET_CHANGED');
    return raw;
}

function readVerifier(file) {
    const code = boundedRead(file);
    assert.equal(digest(code), VERIFIER_PIN, 'MARS_PREFLIGHT_VERIFIER_PIN');
    const scope = { exports: {} };
    vm.compileFunction(code.toString('utf8'), ['require', 'module'])(require, scope);
    return scope.exports;
}

function preflight({ verifier, manifestRaw, subjectRaw, trustRaw, arbRaw, rqRaw, grantRaw, externalTrustPin, nowMs }) {
    assert(typeof externalTrustPin === 'string' && PIN.test(externalTrustPin), 'MARS_PREFLIGHT_TRUST_PIN_REQUIRED');
    assert.equal(digest(manifestRaw), MANIFEST_PIN, 'MARS_PREFLIGHT_MANIFEST_PIN');
    assert.equal(digest(subjectRaw), SUBJECT_PIN, 'MARS_PREFLIGHT_SUBJECT_PIN');
    const subject = JSON.parse(subjectRaw);
    assert.equal(subject.entryManifestSha256, MANIFEST_PIN, 'MARS_PREFLIGHT_SUBJECT_MANIFEST_BINDING');
    const receipt = verifier.verify({
        trustedPin: externalTrustPin, trustRaw, expectedSubjectSha256: SUBJECT_PIN, subjectRaw,
        arbRaw, rqRaw, grantRaw, mode: 'APPLY', nowMs,
    });
    const anchorCandidate = verifier.bytes({
        schema: 'BKL046_MARS_V12_DEPLOYMENT_ANCHOR_V1',
        manifestSha256: MANIFEST_PIN, subjectSha256: SUBJECT_PIN, trustSha256: externalTrustPin,
    });
    return Object.freeze({
        schema: 'BKL046_MARS_V12_TRANSITION_STAGING_PREFLIGHT_V1', reservation: subject.reservation,
        manifestSha256: MANIFEST_PIN, subjectSha256: SUBJECT_PIN, suppliedTrustSha256: externalTrustPin,
        arbSha256: digest(arbRaw), rqSha256: digest(rqRaw), applySha256: receipt.grantSha256,
        expiresUtc: new Date(receipt.expires).toISOString(),
        candidateAnchorSha256: digest(anchorCandidate),
        signaturesVerified: true, trustChannelAuthenticatedHere: false, productionAnchorInstalled: false,
        authorizesDeployment: false, actionExecuted: false,
    });
}

function run(argv) {
    assert.equal(argv.length, 4, 'MARS_PREFLIGHT_EXPECTED_FOUR_ARGUMENTS');
    const [submission, externalTrustPin, manifestPath, verifierPath] = argv;
    assert.equal(digest(fs.readFileSync(process.execPath)), NODE_PIN, 'MARS_PREFLIGHT_RUNTIME_PIN');
    const stat = fs.lstatSync(submission);
    assert(stat.isDirectory() && !stat.isSymbolicLink(), 'MARS_PREFLIGHT_PACKET_DIRECTORY');
    assert.deepEqual(fs.readdirSync(submission).sort(), EXPECTED_FILES, 'MARS_PREFLIGHT_PACKET_ROSTER');
    const fields = Object.fromEntries(Object.entries({
        subjectRaw: 'subject.json', trustRaw: 'trust.json', arbRaw: 'arb.json',
        rqRaw: 'rq.json', grantRaw: 'apply.json',
    }).map(([field, filename]) => [field, boundedRead(path.join(submission, filename))]));
    const out = preflight({
        verifier: readVerifier(verifierPath), manifestRaw: boundedRead(manifestPath),
        ...fields, externalTrustPin, nowMs: Date.now(),
    });
    process.stdout.write(JSON.stringify(out) + '\n');
}

module.exports = { preflight, readVerifier };

if (require.main === module) {
    try {
        run(process.argv.slice(2));
    } catch (error) {
        const scope = /MARS_(?:PREFLIGHT|TRANSITION)_[A-Z_]+/.exec(error.message);
        process.stdout.write(JSON.stringify({ error: scope ? scope[0] : 'MARS_PREFLIGHT_READ_OR_PARSE_FAILED' }) + '\n');
        process.exitCode = 2;
    }
}
