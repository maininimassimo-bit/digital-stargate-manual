'use strict';

const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {reviewScope, canonical} = require('./componi.cjs');

const freeze = path.join(__dirname, '..', 'BKL051-F06-Congelamento-Generazione-R4-20261209', 'congela.cjs');
const physical = 'O:/BKL051-F06-Pacchetti-Candidati-Generazione-R4';
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const isPin = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);

function readLeaf(file) {
    const stat = fs.lstatSync(file);
    assert(stat.isFile() && stat.nlink === 1 && stat.size > 0 && stat.size <= 1_048_576,
        'R4_REFROZEN_HANDOFF_FILE');
    const raw = fs.readFileSync(file);
    assert.equal(raw.length, stat.size, 'R4_REFROZEN_HANDOFF_FILE_SIZE');
    return raw;
}

function deliver(frozen, storageRoot) {
    assert(frozen.admissionRequested === false && frozen.pixInsightStarted === false,
        'R4_REFROZEN_HANDOFF_STATE');
    if (frozen.status === 'WAITING_FOR_ATTESTATION') {
        return {stage: frozen.status, discoveryStatus: frozen.discoveryStatus, authorizesAction: false};
    }
    assert(['STAGED_FOR_REVIEW', 'EXISTING_STAGE_REVERIFIED'].includes(frozen.status),
        'R4_REFROZEN_HANDOFF_STATE');
    const target = path.resolve(frozen.target);
    const attempt = path.dirname(target);
    assert.equal(path.dirname(attempt).toLowerCase(), path.resolve(storageRoot).toLowerCase(),
        'R4_REFROZEN_HANDOFF_ROOT');
    assert(/^F06-[a-f0-9]{64}$/.test(path.basename(attempt)) && path.basename(target) === 'pacchetto',
        'R4_REFROZEN_HANDOFF_ATTEMPT');
    assert.equal(fs.realpathSync.native(target).toLowerCase(), target.toLowerCase(), 'R4_REFROZEN_HANDOFF_ALIAS');
    const reviewInputs = {
        f06Raw: readLeaf(path.join(target, 'review-subject.json')),
        subjectRaw: readLeaf(path.join(target, 'COMMON-SUBJECT.review.json')),
        trustedF06SubjectSha256: frozen.f06SubjectSha256,
        trustedCommonSubjectSha256: frozen.commonSubjectSha256,
    };
    const {subject} = reviewScope(reviewInputs);
    return {stage: 'READY_FOR_ARB_REVIEW', target, f06SubjectSha256: frozen.f06SubjectSha256,
        signingBody: canonical({protocol: 'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1', role: 'ARB',
            decision: 'APPROVED', subjectSha256: frozen.commonSubjectSha256, manifestSha256: subject.manifestSha256}),
        authorizesAction: false};
}

function main() {
    assert.equal(os.hostname().toUpperCase(), 'DSG-SHARED', 'R4_REFROZEN_HANDOFF_HOST');
    assert.equal(process.argv.length, 2, 'R4_REFROZEN_HANDOFF_ARGS');
    assert.equal(sha(fs.readFileSync(process.execPath)),
        'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484',
        'R4_REFROZEN_HANDOFF_RUNTIME');
    assert.equal(sha(readLeaf(freeze)), '2f97fd70fdbe273ae0be23929815d573dc85ce65694d35288577bdd84208b338',
        'R4_REFROZEN_HANDOFF_FREEZE_PIN');
    const frozen = JSON.parse(execFileSync(process.execPath, [freeze], {encoding: 'utf8', timeout: 240_000}));
    console.log(JSON.stringify(deliver(frozen, physical)));
}

module.exports = {deliver};
if (require.main === module) {
    try { main(); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
