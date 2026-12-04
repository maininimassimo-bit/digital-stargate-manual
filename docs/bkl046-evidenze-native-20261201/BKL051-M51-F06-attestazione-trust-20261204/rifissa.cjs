'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {canonical, scope, roles, verify} = require('./verifica.cjs');
const sha = data => crypto.createHash('sha256').update(data).digest('hex');
const bytes = value => Buffer.from(canonical(value));

function fixtures(candidateDir, materialPath, root) {
    for (const label of ['a','b']) {
        const trust = {protocol: 'DSG_BKL051_F06_TRUST_V2'};
        const roleBindings = {};
        for (const [role, field] of Object.entries(roles)) {
            const publicDer = crypto.generateKeyPairSync('ed25519').publicKey.export({format: 'der', type: 'spki'});
            trust[field] = publicDer.toString('base64');
            roleBindings[role] = {principal: 'fixture:' + role.toLowerCase(), spkiSha256: sha(publicDer)};
        }
        const trustRaw = bytes(trust);
        const nowMs = 1796400000000;
        const attestationRaw = bytes({protocol: 'DSG_BKL051_F06_TRUST_ATTESTATION_V1', ...scope,
            trustSha256: sha(trustRaw), notBeforeMs: nowMs - 100, expiresAtMs: nowMs + 100, roleBindings});
        const receipt = verify({candidateDir, materialPath, attestationRaw, trustRaw,
                                authenticatedAttestationSha256: sha(attestationRaw), nowMs});
        assert.equal(receipt.trustSha256, sha(trustRaw));
        fs.writeFileSync(path.join(root, 'trust-' + label + '.json'), trustRaw, {flag: 'wx'});
    }
    console.log(JSON.stringify({fixture: true}));
}

function check(work, trustFile, staleSubject, label) {
    const read = name => fs.readFileSync(path.join(work, name));
    const launcher = path.join(work, 'launcher');
    const {verifyPackage} = require(path.join(launcher, 'pinned-loader.cjs'));
    const {readBoundPolicy, assertLedger} = require(path.join(launcher, 'deployment-binding.cjs'));
    const {readTrust} = require(path.join(launcher, 'authority.cjs'));
    const raw = read('review-subject.json');
    const prior = JSON.parse(read('baseline.json'));
    const subject = JSON.parse(raw);
    const boot = JSON.parse(read('package/bootstrap-manifest.json'));
    const checks = {directory: launcher, manifestSha256: sha(read('launcher/launcher-manifest.json')),
                    bootstrapBinding: subject.bootstrapBinding, expectedSubjectSha256: sha(raw)};
    const result = verifyPackage(checks);
    assert.throws(() => verifyPackage({...checks, expectedSubjectSha256: staleSubject}), /F06_PACKAGE_SUBJECT/);
    assert.throws(() => verifyPackage({...checks, bootstrapBinding: prior.bootstrapBinding}), /F06_PACKAGE_SUBJECT/);
    const trust = fs.readFileSync(trustFile);
    const verifier = read('launcher/authority.cjs');
    const opts = {trust, verifier, trustSha256: sha(trust), grantLedger: path.join(work,'ledger')};
    assertLedger(readBoundPolicy(boot, opts));
    readTrust(trust, opts.trustSha256);
    const otherTrust = read('trust-' + (label === 'a' ? 'b' : 'a') + '.json');
    assert.throws(() => readBoundPolicy(boot, {...opts, trust: otherTrust, trustSha256: sha(otherTrust)}),
                  /F06_DEPLOYMENT_POLICY_TRUST/);
    console.log(JSON.stringify({subjectSha256: result.subjectSha256, verifiedModules: result.moduleCount,
        staleSubjectRejected: true, staleBootstrapRejected: true, alternateAttestedTrustRejectedByBoundPolicy: true,
        fixtureLedgerIdentityVerified: true}));
}

const [mode, ...rest] = process.argv.slice(2);
if (mode === 'fixtures') fixtures(...rest);
else if (mode === 'verify') check(...rest);
else throw Error('Fixture-only entry point');

