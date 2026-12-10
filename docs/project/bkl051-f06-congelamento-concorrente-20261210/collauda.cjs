'use strict';
const assert = require('node:assert/strict');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {prepareNext, stageFixture, reuseFixture} = require('./congela.cjs');

const root = path.dirname(__dirname);
const trust = fs.readFileSync(path.join(root, 'BKL051-F06-Ricongelamento-Replica-Fisica-20261209', 'trust-fixture.json'));
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function run(parent, marker = 'public concurrency fixture') {
    const attestation = Buffer.from(marker);
    const candidate = {commentId: 777, commit: 'a'.repeat(40), attestationSha256: sha(attestation)};
    const discovered = {protocol: 'DSG_BKL051_F06_ATTESTATION_DISCOVERY_V1', status: 'CANDIDATE_TO_VERIFY', candidate};
    const handoff = {protocol: 'DSG_BKL051_F06_FREEZE_INPUT_V1', receipt: {...candidate,
        status: 'VERIFIED_INPUT_FOR_NEW_FREEZE', verificationOnly: true, reviewOrGrantIssued: false,
        admissionRequested: false, gateWritten: false, operationRef: '05664aa9514d4debb235d72284e00693',
        trustSha256: sha(trust), expiresAtMs: Date.now() + 120000}, publicInputs: {
        attestationBase64: attestation.toString('base64'), trustBase64: trust.toString('base64')}};
    return prepareNext({findAttestation: () => discovered, acquire: () => handoff,
        reuse: input => reuseFixture(input, parent), create: input => stageFixture(input, parent)});
}

function worker(parent) {
    return new Promise((resolve, reject) => {
        cp.execFile(process.execPath, [__filename, parent], {encoding: 'utf8', timeout: 50000, windowsHide: true},
            (error, stdout, stderr) => {
                if (error) return reject(new Error(stderr || error.message));
                try { resolve(JSON.parse(stdout)); } catch (failure) { reject(failure); }
            });
    });
}

async function main() {
    if (process.argv.length === 3) {
        console.log(JSON.stringify(run(process.argv[2])));
        return;
    }
    const parent = fs.mkdtempSync(path.join(os.tmpdir(), 'dsg-f06-freeze-'));
    const outcomes = await Promise.all([worker(parent), worker(parent)]);
    const [prepared] = outcomes.filter(row => row.status === 'STAGED_FOR_REVIEW');
    assert(prepared && outcomes.filter(row => row.staged).length === 1);
    assert(outcomes.some(row => ['ATTESTATION_STAGE_OCCUPIED', 'EXISTING_STAGE_REVERIFIED'].includes(row.status)));
    assert.equal(fs.readdirSync(parent).length, 1);
    const reused = run(parent);
    assert.equal(reused.status, 'EXISTING_STAGE_REVERIFIED');
    assert.deepEqual([prepared.target, prepared.f06SubjectSha256, prepared.commonSubjectSha256],
        [reused.target, reused.f06SubjectSha256, reused.commonSubjectSha256]);
    const marker = JSON.parse(fs.readFileSync(path.join(reused.target, '..', 'STAGED-FOR-REVIEW.json')));
    assert.equal(marker.report.filesVerified, 148);
    const partial = 'interrupted fixture';
    const interrupted = path.join(parent, 'F06-' + sha(Buffer.from(partial)));
    fs.mkdirSync(interrupted);
    fs.writeFileSync(path.join(interrupted, '.staged-for-review.pending'), '{');
    assert.equal(run(parent, partial).status, 'ATTESTATION_STAGE_OCCUPIED');
    assert.equal(fs.readFileSync(path.join(interrupted, '.staged-for-review.pending'), 'utf8'), '{');
    assert(!fs.existsSync(path.join(interrupted, 'pacchetto')));
    const file = path.join(prepared.target, 'COMMON-SUBJECT.review.json');
    fs.appendFileSync(file, '\n');
    assert.throws(() => run(parent), /F06_STAGE_FILE_PIN/);
    console.log(JSON.stringify({processes: 2, stagedPackagesForSameAttestation: 1, filesVerified: 148,
        secondProcessStatus: outcomes.find(row => !row.staged).status, reusedAndReverified: true,
        incompleteStageHeldForInspection: true, alteredStageRefused: true, fixtureOnly: true,
        admissionRequested: false, pixInsightStarted: false, replicaRoot: parent}, null, 2));
}

main().catch(error => { console.error(error.message); process.exitCode = 1; });
