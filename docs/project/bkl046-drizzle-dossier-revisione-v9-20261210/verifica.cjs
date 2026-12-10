'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const SUBJECT = 'c611e97fe608e00da6918f66950ba2c3106fb6c70cdaa029a49198dde5acd279';
const ARCHIVE = '63076d57086cf5eccaf832bf180917bd4afe4d9aaff9721f06be6f92130ee8be';
const DESCRIPTOR = 'f1818ed07f7cd2049c0352af944f474e9298c95305167d881757a2787aef8703';
const digest = value => createHash('sha256').update(value).digest('hex');
const hex = /^[a-f0-9]{64}$/;

function stable(file, limit = 65536) {
    assert.equal(fs.realpathSync.native(file), file, 'review input redirected');
    const before = fs.lstatSync(file, {bigint: true});
    const fields = ['dev', 'ino', 'size', 'mtimeNs', 'ctimeNs', 'nlink'];
    const unchanged = row => fields.every(key => row[key] === before[key]);
    assert(before.isFile() && before.nlink === 1n && before.size > 0n && before.size <= BigInt(limit),
        'review input has invalid size or type');
    const handle = fs.openSync(file, 'r');
    try {
        assert(unchanged(fs.fstatSync(handle, {bigint: true})), 'review input changed at open');
        const bytes = fs.readFileSync(handle);
        assert(BigInt(bytes.length) === before.size && unchanged(fs.fstatSync(handle, {bigint: true})) &&
            unchanged(fs.lstatSync(file, {bigint: true})), 'review input changed during read');
        return bytes;
    } finally {
        fs.closeSync(handle);
    }
}

function inspect(candidate, archive, reviewDirectory, trustSha256) {
    assert([candidate, archive, reviewDirectory].every(item => path.isAbsolute(item) && path.normalize(item) === item),
        'exact absolute review paths required');
    assert(hex.test(trustSha256), 'independently attested trust digest required');
    assert.equal(digest(stable(archive, 2 * 1024 * 1024)), ARCHIVE, 'candidate archive differs');
    const raw = stable(path.join(candidate, 'subject.json'));
    assert.equal(digest(raw), SUBJECT, 'candidate subject differs');
    const subject = JSON.parse(raw);
    assert.equal(subject.memberSha256['authority/layout-descriptor.json'], DESCRIPTOR, 'candidate descriptor differs');
    const runtime = path.join(candidate, 'runtime');
    for (const name of ['operatore.cjs', 'autorita.cjs', 'readiness_wire.cjs', 'provider_enrollment.cjs',
        'terminal_control.cjs']) {
        assert.equal(digest(stable(path.join(runtime, name))), subject.memberSha256['runtime/' + name],
            'review verifier differs: ' + name);
    }
    const {packageSubject} = require(path.join(runtime, 'operatore.cjs'));
    const {verifyAuthority} = require(path.join(runtime, 'autorita.cjs'));
    const {fromProtectedPolicy} = require(path.join(runtime, 'readiness_wire.cjs'));
    const {enrolled, runDirectoryFor} = require(path.join(runtime, 'provider_enrollment.cjs'));
    const {createPublicKey} = require('node:crypto');
    assert.equal(fs.realpathSync.native(reviewDirectory), reviewDirectory, 'review directory redirected');
    const read = leaf => stable(path.join(reviewDirectory, leaf));
    const trustRaw = read('trust.json');
    assert.equal(digest(trustRaw), trustSha256, 'attested trust digest differs');
    const providerEnrollmentFile = path.join(reviewDirectory, 'provider-enrollment.json');
    const enrollmentRaw = stable(providerEnrollmentFile);
    const providerEnrollmentSha256 = digest(enrollmentRaw);
    const scope = {subjectSha256: SUBJECT, descriptorSha256: DESCRIPTOR, providerSha256: subject.providerSha256,
        r4ManifestSha256: subject.r4ManifestSha256, trustSha256, providerEnrollmentSha256};
    packageSubject(candidate, scope);
    const approval = verifyAuthority(reviewDirectory, scope);

    // The operator's protected policy must ultimately pin these exact fields.
    // Extract the proposed channel from the authenticated deployment envelope.
    const proposed = JSON.parse(enrollmentRaw).body;
    const deploymentPublicKey = createPublicKey({type: 'spki', format: 'der',
        key: Buffer.from(JSON.parse(trustRaw).DEPLOY, 'base64')});
    const proposedEnrollment = enrolled(enrollmentRaw, {...approval, deploymentPublicKey}, {...scope,
        directory: proposed.directory, runDirectory: proposed.runDirectory});
    const policy = {...scope, reviewDirectory, providerEnrollmentFile,
        console: Object.fromEntries(['subjectSha256', 'sessionNonce', 'ownerPublic', 'peerPublic', 'directory', 'runDirectory']
            .map(key => [key, proposedEnrollment[key]]))};
    const verified = fromProtectedPolicy(policy, approval, stable);
    assert.equal(runDirectoryFor(verified), proposedEnrollment.runDirectory);
    assert.deepEqual(verifyAuthority(reviewDirectory, scope), approval, 'signed review bundle changed');
    assert(stable(providerEnrollmentFile).equals(enrollmentRaw) && read('trust.json').equals(trustRaw),
        'review trust or enrollment changed');
    return {schema: 'BKL046_DRIZZLE_V9_REVIEW_INTAKE_V1', ...scope, archiveSha256: ARCHIVE,
        arbSha256: approval.arbSha256, rqSha256: approval.rqSha256,
        deploymentSha256: approval.deploymentSha256, authorityVerified: true, protectedProfileInstalled: false,
        admissionRequested: false, pixInsightStarted: false};
}

if (require.main === module) {
    try {
        assert(process.env.COMPUTERNAME?.toUpperCase() === 'DSG-SHARED' && process.argv.length === 6,
            'Usage on DSG-Shared: verifica.cjs <candidate dir> <candidate zip> <review dir> <attested trust SHA-256>');
        console.log(JSON.stringify(inspect(...process.argv.slice(2)), null, 2));
    } catch (error) {
        console.error(error.message);
        process.exitCode = 1;
    }
}
module.exports = {inspect, SUBJECT, ARCHIVE, DESCRIPTOR};
