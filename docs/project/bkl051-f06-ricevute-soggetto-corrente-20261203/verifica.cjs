'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

const [runtime, rq, arb, olderArb] = process.argv.slice(2);
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const canonical = value => Array.isArray(value) ? '[' + value.map(canonical).join(',') + ']' :
    value === null || typeof value !== 'object' ? JSON.stringify(value) :
    '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
function read(file, expected) {
    const bytes = fs.readFileSync(file);
    if (expected !== undefined) assert.equal(sha(bytes), expected, path.basename(file));
    return bytes;
}
function denial(fn, reason) {
    assert.throws(fn, error => error.message === reason);
    return reason;
}

const manifestSha = 'cc6db923860b1c5e2b4d8cde19b29f25b0092ecfbaa51fa18618d271df91542e';
const members = JSON.parse(read(path.join(runtime, 'launcher-manifest.json'), manifestSha));
const bootSha = '328e5051702ebab71bca25341017008495d7774d177528f00181e72c1f787dab';
const boot = JSON.parse(read(path.join(runtime, 'pacchetto-collaudo-v2', 'bootstrap-manifest.json'), bootSha));
const sources = JSON.parse(read(boot.sourcesManifestPath, boot.sourcesManifestSha256));
const rows = sources.modules.filter(row => row.name === boot.entryModule);
assert.equal(rows.length, 1);
assert.equal(rows[0].path, 'tools/scientific_transients/_calibration_pair_operator_entry.py');
const source = read(path.join(sources.root, rows[0].path), rows[0].sha256).toString('ascii');
const policy = JSON.parse(Buffer.from(source.match(/^LAUNCHER_POLICY_HEX = "([a-f0-9]+)"$/m)[1], 'hex'));
read(boot.pythonExecutable, boot.pythonExecutableSha256);
read(boot.loaderPath, boot.loaderSha256);
read(path.join(path.dirname(boot.loaderPath), 'bootstrap.py'), boot.bootstrapSha256);

const binding = {
    bootstrapManifestSha256: bootSha, bootstrapEntrySha256: boot.entrySha256,
    bootstrapSourceSha256: boot.bootstrapSha256, loaderSha256: boot.loaderSha256,
    sourcesManifestSha256: boot.sourcesManifestSha256, expectedPythonVersion: boot.pythonVersion,
    pythonExecutable: boot.pythonExecutable.replaceAll('\\', '/'),
    pythonExecutableSha256: boot.pythonExecutableSha256
};
const subject = sha(canonical({protocol:'DSG_BKL051_F06_REVIEW_SUBJECT_V2',
    bootstrapBinding:binding, launcherMembersSha256:members}));
const loaderPath = path.join(runtime, 'pinned-loader.cjs');
const authorityPath = path.join(runtime, 'authority.cjs');
read(loaderPath, members['pinned-loader.cjs']);
read(authorityPath, members['authority.cjs']);
const localRequire = require('node:module').createRequire(loaderPath);
const {verifyPackage} = localRequire(loaderPath);
const {signed} = localRequire(authorityPath);
const inputs = {directory:runtime, manifestSha256:manifestSha, bootstrapBinding:binding};
const verified = verifyPackage({...inputs, expectedSubjectSha256:subject});

const rqPin = 'd9190a1e12ea73e2164e6c6ae875d4a77063bcdaafe9a2d14ad4376a7a1bc89d';
const rqBytes = read(rq, rqPin);
const review = JSON.parse(rqBytes);
assert.equal(review.scope,'BKL051_F06_V10_TECHNICAL_FIXTURE_QUALITY_REVIEW');
assert.equal(review.signedReceipt,false);
assert.equal(review.productionQualified,false);
assert.notEqual(review.fixtureSubjectSha256, subject);
const rqBindingDenial = denial(() => verifyPackage({...inputs, expectedSubjectSha256:review.fixtureSubjectSha256}),
                               'F06_PACKAGE_SUBJECT');
const {publicKey} = crypto.generateKeyPairSync('ed25519');
const rqReceiptDenial = denial(() => signed(rqBytes, publicKey), 'F06_AUTHORITY_CANONICAL');
const canonicalRq = Buffer.from(canonical(review));
const rqEnvelopeDenial = denial(() => signed(canonicalRq, publicKey), 'F06_AUTHORITY_FIELDS');

const arbPin = '147b3d5b5dc82941c1fca4a821433907ae854fba2147962d999f76acd46c2e62';
const olderPin = 'd85de883e8a138570a8b2dbe9f7aff94e62d8bc1c8b818a089cbfbbfec9f2cb5';
assert.match(read(arb, arbPin).toString('utf8'), /Respinta per l'uso operativo/);
assert.match(read(olderArb, olderPin).toString('utf8'), /rilievi bloccanti/);

console.log(JSON.stringify({
    schema:'BKL051_F06_EXISTING_REVIEW_SUBJECT_READBACK_V1',
    actualLauncherManifestSha256:manifestSha, fixtureBootstrapSha256:bootSha,
    currentFixtureSubjectSha256:verified.subjectSha256, currentLauncherModulesVerified:verified.moduleCount,
    currentFixtureTrustPin:policy.trustSha256, policyModuleSha256:rows[0].sha256, technicalRqSubjectSha256:review.fixtureSubjectSha256,
    technicalRqSha256:rqPin, rqBindingDenial, rqReceiptDenial, rqEnvelopeDenial,
    earlierArbDenialsSha256:[arbPin,olderPin], productionApprovalEstablished:false,
    admissionRequested:false,pixInsightStarted:false
}, null, 2));