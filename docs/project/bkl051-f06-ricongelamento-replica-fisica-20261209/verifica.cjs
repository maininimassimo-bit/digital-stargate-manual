'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const [stage, trustPath, pin, oldTrustPath, ledger] = process.argv.slice(2);
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const raw = fs.readFileSync(path.join(stage, 'review-subject.json'));
assert.equal(digest(raw), pin);
const subject = JSON.parse(raw);
const loaderPath = path.join(stage, 'launcher', 'pinned-loader.cjs');
const deployment = path.join(stage, 'launcher', 'deployment-binding.cjs');
for (const name of [loaderPath,deployment]) {
    assert.equal(digest(fs.readFileSync(name)), subject.launcherMembersSha256[path.basename(name)]);
}
const verifier = require(loaderPath);
const directory = path.dirname(loaderPath);
const manifestSha256 = digest(fs.readFileSync(path.join(directory, 'launcher-manifest.json')));
const args = {directory, manifestSha256, bootstrapBinding:subject.bootstrapBinding, expectedSubjectSha256:pin};
verifier.verifyPackage(args);
assert.throws(() => verifier.verifyPackage({...args,expectedSubjectSha256:
    '8d61bcbae62d282d629440fa15996552f1a1968e7718a9a1e9b302d72572fe53'}), /F06_PACKAGE_SUBJECT/);
const bootBytes = fs.readFileSync(path.join(stage,'package','bootstrap-manifest.json'));
assert.equal(digest(bootBytes),subject.bootstrapBinding.bootstrapManifestSha256);
const boot = JSON.parse(bootBytes);
const trust = fs.readFileSync(trustPath);
const authority = fs.readFileSync(path.join(directory, 'authority.cjs'));
const {readBoundPolicy,assertLedger} = require(deployment);
const policy = readBoundPolicy(boot,{trust,verifier:authority,trustSha256:digest(trust),grantLedger:ledger});
assertLedger(policy);
const oldTrust = fs.readFileSync(oldTrustPath);
assert.throws(() => readBoundPolicy(boot,{trust:oldTrust,verifier:authority,
    trustSha256:digest(oldTrust),grantLedger:ledger}), /F06_DEPLOYMENT_POLICY_TRUST/);
console.log(JSON.stringify({nodeSubject:pin, verifiedLauncherMembers:Object.keys(subject.launcherMembersSha256).length,
    ledgerIdentityReadBack:true, oldSubjectRejected:true, oldTrustRejected:true,
    admitted:false,pixInsightStarted:false}));
