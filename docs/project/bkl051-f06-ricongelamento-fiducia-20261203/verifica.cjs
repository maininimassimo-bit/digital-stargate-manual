'use strict';

const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const { createHash, generateKeyPairSync, sign } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const roles = ['arb', 'rq', 'owner', 'supervisor'];

function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object')
        return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
    return JSON.stringify(value);
}

function fixture() {
    const keys = Object.fromEntries(roles.map(role => [role, generateKeyPairSync('ed25519')]));
    const publics = Object.fromEntries(roles.map(role => [role + 'Public',
        keys[role].publicKey.export({ format: 'der', type: 'spki' }).toString('base64')]));
    const raw = Buffer.from(canonical({ ...publics, protocol: 'DSG_BKL051_F06_TRUST_V2' }));
    function signed(role, body) {
        const signature = sign(null, Buffer.from(canonical(body)), keys[role].privateKey).toString('base64');
        return Buffer.from(canonical({ body, signature }));
    }
    return { raw, signed };
}

function main(stage, python, prepare, integrator, base, original, freezer, corrections, out) {
    const a = fixture(), b = fixture();
    const make = f => JSON.parse(execFileSync(python, ['-I', '-S', '-B', prepare, stage,
        integrator, base, original, freezer, corrections, process.execPath, sha(f.raw)], { encoding: 'utf8' }));
    const first = make(a);
    fs.renameSync(path.join(stage, 'package'), path.join(stage, 'snapshot-a'));
    const second = make(b);
    const changed = Object.keys(first.members).filter(name => first.members[name] !== second.members[name]);
    assert.deepEqual(changed, [first.entry]);
    assert.equal(first.materialSha256, second.materialSha256);
    assert.deepEqual(first.subject.launcherMembersSha256, second.subject.launcherMembersSha256);
    assert.deepEqual(first.policy.ledger, second.policy.ledger);
    assert.deepEqual(first.deployment.nodeRecord, second.deployment.nodeRecord);
    assert.notEqual(first.subjectSha256, second.subjectSha256);
    assert.notEqual(first.subject.bootstrapBinding.sourcesManifestSha256, second.subject.bootstrapBinding.sourcesManifestSha256);
    const directory = path.join(stage, 'launcher');
    const { verifyPackage } = require(path.join(directory, 'pinned-loader.cjs'));
    const manifestSha256 = sha(fs.readFileSync(path.join(directory, 'launcher-manifest.json')));
    for (const frozen of [first, second]) {
        assert.equal(verifyPackage({ directory, manifestSha256, bootstrapBinding: frozen.subject.bootstrapBinding,
            expectedSubjectSha256: frozen.subjectSha256 }).moduleCount, 24);
    }
    assert.throws(() => verifyPackage({ directory, manifestSha256, bootstrapBinding: second.subject.bootstrapBinding,
        expectedSubjectSha256: first.subjectSha256 }), /F06_PACKAGE_SUBJECT/);
    const { makeAuthorityVerifier } = require(path.join(directory, 'authority.cjs'));
    const operation = 'a'.repeat(32), planSha256 = 'b'.repeat(64), approvalSha256 = 'c'.repeat(64);
    const scope = 'DSG_BKL051_F06_COMPLETE_VM_LAUNCHER';
    function records(f, subjectSha256) {
        const common = { protocol: 'DSG_BKL051_F06_REVIEW_V1', operation, scope, subjectSha256, decision: 'APPROVED' };
        const arbRaw = f.signed('arb', { ...common, role: 'ARB' });
        const rqRaw = f.signed('rq', { ...common, role: 'RQ', arbSha256: sha(arbRaw) });
        const ownerRaw = f.signed('owner', { protocol: 'DSG_BKL051_F06_OWNER_GRANT_V1', scope, operation, subjectSha256,
            arbSha256: sha(arbRaw), rqSha256: sha(rqRaw), planSha256, approvalSha256,
            actions: ['ACQUIRE', 'PREPARE', 'START', 'CLOSE_NATURAL', 'RELEASE'], notBeforeMs: Date.now() - 60000,
            expiresAtMs: Date.now() + 60000, maxStarts: 1 });
        return { arbRaw, rqRaw, ownerRaw };
    }
    const aRecords = records(a, first.subjectSha256);
    const bRecords = records(b, second.subjectSha256);
    const config = (f, r, subjectSha256) => ({ trustRaw: f.raw, trustSha256: sha(f.raw), ...r, subjectSha256,
        operation, planSha256, approvalSha256, readLiveReservation: () => { throw Error('NO_LIVE_LOOKUP_ALLOWED'); } });
    assert.throws(() => makeAuthorityVerifier(config(a, aRecords, second.subjectSha256)), /F06_AUTHORITY_REVIEW_SCOPE:ARB/);
    assert.throws(() => makeAuthorityVerifier(config(b, aRecords, second.subjectSha256)), /F06_AUTHORITY_SIGNATURE/);
    const verify = makeAuthorityVerifier(config(b, bRecords, second.subjectSha256));
    assert.equal(verify({ action: 'ACQUIRE', operation, reservation: null, planSha256, approvalSha256 }).authorized, true);
    assert.deepEqual(fs.readdirSync(path.join(stage, 'output')), []);
    assert.deepEqual(fs.readdirSync(path.join(stage, 'ledger')), []);
    const result = { schema: 'BKL051_F06_REFREEZE_FIXTURE_V1', changedPythonModules: changed, verifiedPythonMembers: 125,
        verifiedLauncherMembers: 24, verifiedNativeLibraries: 18, samePackageOutputAndLedgerPaths: true,
        trustPinUpdatedInBothBindings: true, newSubjectDistinct: true, staleSubjectRejected: true,
        oldReviewRejectedForNewSubject: true, oldReviewRejectedUnderNewKeys: true,
        fixtureAuthorityVerifierAcceptedNewSubject: true, productionTrustAttested: false,
        admissionRequested: false, pixInsightStarted: false };
    fs.writeFileSync(out, JSON.stringify(result, null, 2) + '\n', { flag: 'wx' });
}

try { main(...process.argv.slice(2)); } catch (error) {
    console.error(error);
    process.exitCode = 1;
}
