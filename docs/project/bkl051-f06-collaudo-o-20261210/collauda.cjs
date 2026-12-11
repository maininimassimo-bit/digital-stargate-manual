'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const volume = 'O:/BKL051-F06-Collaudo-20261210';
const path = require('node:path');
const { prepareNext, stageFixture, reuseFixture } = require('./congela.cjs');

const root = path.dirname(__dirname);
const trust = fs.readFileSync(path.join(root, 'BKL051-F06-Ricongelamento-Replica-Fisica-20261209', 'trust-fixture.json'));
const attestation = Buffer.from('public fixture for the automatic F06 handoff');
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const candidate = { commentId: 777, commit: 'a'.repeat(40), attestationSha256: sha(attestation) };
const discovered = { protocol: 'DSG_BKL051_F06_ATTESTATION_DISCOVERY_V1', status: 'CANDIDATE_TO_VERIFY', candidate };
const handoff = { protocol: 'DSG_BKL051_F06_FREEZE_INPUT_V1', receipt: { ...candidate,
    status: 'VERIFIED_INPUT_FOR_NEW_FREEZE', verificationOnly: true, reviewOrGrantIssued: false,
    admissionRequested: false, gateWritten: false, operationRef: '05664aa9514d4debb235d72284e00693',
    trustSha256: sha(trust), expiresAtMs: Date.now() + 120000 },
    publicInputs: { attestationBase64: attestation.toString('base64'), trustBase64: trust.toString('base64') } };

const unused = () => { throw new Error('Unexpected follow-up'); };
assert.equal(prepareNext({ findAttestation: () => ({ ...discovered, status: 'WAITING_FOR_OWNER_F06_MARKER' }),
    acquire: unused, reuse: unused, create: unused }).staged, false);
assert.throws(() => prepareNext({ findAttestation: () => discovered,
    acquire: () => ({ ...handoff, receipt: { ...handoff.receipt, commit: 'b'.repeat(40) } }),
    reuse: unused, create: unused }), /F06_HANDOFF_CHANGED_AFTER_DISCOVERY/);
fs.mkdirSync(volume,{recursive:true});
const parent = fs.mkdtempSync(path.join(volume, 'dsg-f06-'));
let writes = 0;
const steps = { findAttestation: () => discovered,
    acquire: id => { assert.equal(id, 777); return handoff; },
    reuse: input => reuseFixture(input, parent),
    create: input => { writes++; return stageFixture(input, parent); } };
const staged = prepareNext(steps);
assert.equal(staged.status, 'STAGED_FOR_REVIEW');
const reused = prepareNext(steps);
assert.equal(reused.status, 'EXISTING_STAGE_REVERIFIED');
assert.deepEqual([staged.target, staged.f06SubjectSha256, staged.commonSubjectSha256],
    [reused.target, reused.f06SubjectSha256, reused.commonSubjectSha256]);
assert.equal(writes, 1);
const marker = JSON.parse(fs.readFileSync(path.join(staged.target, '..', 'STAGED-FOR-REVIEW.json'), 'utf8'));
assert.equal(marker.report.filesVerified, 148);
assert.equal(marker.report.m51Budget, 240);
const incomplete = fs.mkdtempSync(path.join(volume, 'dsg-f06-incomplete-'));
fs.mkdirSync(path.join(incomplete, 'F06-' + candidate.attestationSha256));
assert.throws(() => prepareNext({...steps, reuse: input => reuseFixture(input, incomplete)}),
    /F06_STAGE_INCOMPLETE_OR_IN_PROGRESS/);
const artifact = path.join(staged.target, 'COMMON-SUBJECT.review.json');
fs.appendFileSync(artifact, '\n');
assert.throws(() => prepareNext(steps), /F06_STAGE_FILE_PIN|Staged file differs/);
assert.equal(writes, 1);
console.log(JSON.stringify({ stagedOnceAndReused: true, preparedFilesVerified: marker.report.filesVerified,
    missingAttestationNoAction: true, changedCommitRejectedBeforeWrites: true, tamperedExistingStageRejected: true,
    interruptedStageDidNotDuplicate: true, m51Budget: marker.report.m51Budget,
    fixtureOnly: true, ntfsVolume: 'O:', admissionRequested: false, pixInsightStarted: false }));
