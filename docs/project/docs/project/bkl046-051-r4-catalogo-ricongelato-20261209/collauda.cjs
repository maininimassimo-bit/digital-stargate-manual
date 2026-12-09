'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {assemble, canonical} = require('./componi.cjs');
const {deliver} = require('./consegna.cjs');
const {stageFixture} = require('../BKL051-F06-Congelamento-Generazione-R4-20261209/congela.cjs');
const {verify} = require('../BKL046-051-R4-Mandato-Generazioni-20261209/mandato.cjs');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const encode = value => Buffer.from(canonical(value));
const pair = () => crypto.generateKeyPairSync('ed25519');
const publicOf = key => key.publicKey.export({format: 'der', type: 'spki'});
const sign = (body,key) => encode({body,
    signature: crypto.sign(null, encode(body), key.privateKey).toString('base64')});
const load = name => fs.readFileSync(path.join(__dirname, '..', name));

const stageRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'dsg-f06-catalogue-'));
const operationalTrust = load('BKL051-F06-Ricongelamento-Replica-Fisica-20261209/trust-fixture.json');
const attestation = Buffer.from('public fixture for refreshed R4 catalogue');
const staged = stageFixture({protocol: 'DSG_BKL051_F06_FREEZE_INPUT_V1', receipt: {
    commentId: 777, commit: 'a'.repeat(40), attestationSha256: sha(attestation),
    status: 'VERIFIED_INPUT_FOR_NEW_FREEZE', verificationOnly: true, reviewOrGrantIssued: false,
    admissionRequested: false, gateWritten: false, operationRef: '05664aa9514d4debb235d72284e00693',
    trustSha256: sha(operationalTrust), expiresAtMs: Date.now() + 120_000},
    publicInputs: {attestationBase64: attestation.toString('base64'),
        trustBase64: operationalTrust.toString('base64')}}, stageRoot);
const frozen = {status: 'STAGED_FOR_REVIEW', target: staged.target, f06SubjectSha256: staged.report.f06,
    commonSubjectSha256: staged.report.common, admissionRequested: false, pixInsightStarted: false};
const review = deliver(frozen, stageRoot);
const commonRaw = fs.readFileSync(path.join(staged.target, 'COMMON-SUBJECT.review.json'));
const f06Raw = fs.readFileSync(path.join(staged.target, 'review-subject.json'));
const common = JSON.parse(commonRaw);
const base = JSON.parse(load('BKL046-051-Common-F06-Custody-Rebind-20261209/riscontro-identita.json')).observed;
const arb = pair(), rq = pair(), foreign = pair(), owner = pair();
const trustRaw = encode({protocol: 'DSG_R4_R11_F06_COMMON_TRUST_V1',
    arbPublic: publicOf(arb).toString('base64'), rqPublic: publicOf(rq).toString('base64')});
const shared = {protocol: 'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1', subjectSha256: sha(commonRaw),
    manifestSha256: common.manifestSha256, decision: 'APPROVED'};
assert.equal(review.stage, 'READY_FOR_ARB_REVIEW');
assert.equal(review.signingBody, canonical({...shared, role: 'ARB'}));
const arbRaw = sign({...shared, role: 'ARB'}, arb);
const rqBody = {...shared, role: 'RQ', arbSha256: sha(arbRaw)};
const rqRaw = sign(rqBody, rq);
const fixtureId = digit => [base.lockId[0], digit.repeat(32)];
const nextLock = fixtureId('b');
const observation = {protocol: 'DSG_R4_GENERATION_HELD_OBSERVATION_V1', host: 'DSG-SHARED',
    root: common.root, state: common.root + '\\state-v2',
    previousChain: base.stateIds, previousLock: base.lockId, archive: base.archiveId,
    nextChain: [...base.stateIds.slice(0, -1), fixtureId('a')], nextLock, selectorId: fixtureId('c'),
    selectorSha256: sha(encode({old: base.lockId, new: nextLock})),
    previousHeld: true, previousReadonly: true, previousActive: false,
    nextHeld: true, nextReadonly: true, nextActive: false};
const observationRaw = encode(observation);
const args = {trustRaw, trustedTrustSha256: sha(trustRaw), trustedCommonSubjectSha256: sha(commonRaw),
    trustedF06SubjectSha256: common.f06SubjectSha256, f06Raw, subjectRaw: commonRaw, arbRaw, rqRaw, observationRaw,
    trustedObservationSha256: sha(observationRaw),
    installerSha256: sha(load('BKL046-051-R4-Pubblicatore-Generazioni-20261209/ripresa.cjs'))};
const result = assemble(args);
const second = assemble(args);
assert.deepEqual(result, second);
assert.equal(result.summary.filesVerified, 17);
assert.equal(result.summary.phases, 24);
assert.deepEqual(result.catalogue.steps.slice(-3).map(row => row.id), ['GENERATION.json','HKLM:RegistryIdentity','CURRENT.json']);
assert.equal(result.catalogue.steps.at(-1).before, 'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd');
const signed = sign({protocol: 'DSG_R4_GENERATION_PUBLICATION_MANDATE_V1',
    action: 'PUBLISH_WITH_BOTH_GENERATIONS_SEALED', intentSha256: result.summary.intentSha256,
    notBeforeMs: 1000, expiresAtMs: 2000}, owner);
const authorize = verify({catalogue: result.catalogue, installerSha256: args.installerSha256, mandateRaw: signed,
    trustedOwnerSpki: publicOf(owner).toString('base64'), trustedOwnerSha256: sha(publicOf(owner)), now: () => 1500});
for (const [prefix, step] of result.catalogue.steps.entries()) assert(authorize({live: {...observation, prefix}, step, prefix}));

const rejects = [];
function reject(label, fn, reason) {
    assert.throws(fn, reason);
    rejects.push(label);
}
function changed(fields) {
    const raw = encode({...observation,...fields});
    return {...args, observationRaw: raw, trustedObservationSha256: sha(raw)};
}
const oldF06 = load('BKL046-051-F06-Durata-Generazioni-20261209/finali/review-subject.json');
const oldCommon = load('BKL046-051-F06-Durata-Generazioni-20261209/finali/COMMON-SUBJECT.riallineato.json');
reject('oldStage', () => assemble({...args, f06Raw: oldF06, subjectRaw: oldCommon,
    trustedF06SubjectSha256: sha(oldF06), trustedCommonSubjectSha256: sha(oldCommon)}),
    /R4_REFROZEN_BOOTSTRAP_MANIFESTS/);
reject('oldCommonSubject', () => assemble({...args, trustedCommonSubjectSha256: 'a'.repeat(64)}),
    /R4_GENERATION_CATALOGUE_EXTERNAL_PIN/);
const alteredF06 = JSON.parse(f06Raw);
alteredF06.launcherMembersSha256['operator-sequence.cjs'] = 'a'.repeat(64);
const alteredF06Raw = encode(alteredF06);
reject('changedSequence', () => assemble({...args, f06Raw: alteredF06Raw,
    trustedF06SubjectSha256: sha(alteredF06Raw)}), /R4_REFROZEN_F06_SCOPE/);
const alteredCommon = encode({...common, root: 'C:\\other'});
reject('changedCommonRoot', () => assemble({...args, subjectRaw: alteredCommon,
    trustedCommonSubjectSha256: sha(alteredCommon)}), /R4_REFROZEN_COMMON_SCOPE/);
reject('oldArb', () => assemble({...args, arbRaw: sign({...shared, role: 'ARB', subjectSha256: sha(oldCommon)}, arb)}),
    /R4_COMMON_REVIEW_SCOPE:ARB/);
reject('wrongStageRoot', () => deliver(frozen, os.tmpdir()), /R4_REFROZEN_HANDOFF_ROOT/);
reject('swappedReviewPin', () => deliver({...frozen, commonSubjectSha256: sha(oldCommon)}, stageRoot),
    /R4_GENERATION_CATALOGUE_EXTERNAL_PIN/);
reject('trustPin', () => assemble({...args, trustedTrustSha256: 'a'.repeat(64)}), /R4_GENERATION_CATALOGUE_EXTERNAL_PIN/);
reject('observationPin', () => assemble({...args, trustedObservationSha256: 'a'.repeat(64)}),
    /R4_GENERATION_CATALOGUE_EXTERNAL_PIN/);
reject('foreignPrevious', () => assemble(changed({previousLock: fixtureId('d')})), /R4_GENERATION_CATALOGUE_PREVIOUS_LOCK/);
reject('foreignArchive', () => assemble(changed({archive: fixtureId('d')})), /R4_GENERATION_CATALOGUE_ARCHIVE/);
reject('oldReservationPresent', () => assemble(changed({previousActive: true})), /R4_GENERATION_CATALOGUE_OBSERVATION_SCOPE/);
reject('newUnsealed', () => assemble(changed({nextReadonly: false})), /R4_GENERATION_CATALOGUE_OBSERVATION_SCOPE/);
reject('badSelectorDigest', () => assemble(changed({selectorSha256: 'a'.repeat(64)})), /R4_GENERATION_CATALOGUE_SELECTOR_BYTES/);
reject('sameSelectorAndNextLock', () => assemble(changed({selectorId: nextLock})), /R4_GENERATION_MANDATE_IDENTITIES/);
reject('wrongRq', () => assemble({...args, rqRaw: sign(rqBody, foreign)}), /R4_COMMON_SIGNATURE:RQ/);
reject('missingRq', () => assemble({...args, rqRaw: undefined}), /R4_GENERATION_CATALOGUE_REVIEW_BYTES/);
reject('unlinkedRq', () => assemble({...args, rqRaw: sign({...rqBody, arbSha256: 'a'.repeat(64)}, rq)}),
    /R4_COMMON_REVIEW_SCOPE:RQ/);
console.log(JSON.stringify({fixtureOnly: true, f06SubjectSha256: args.trustedF06SubjectSha256,
    commonSubjectSha256: args.trustedCommonSubjectSha256, deterministicForSameInputs: true,
    commonFilesVerified: 17, mandatePhasesVerified: 24, rejected: rejects,
    productionAuthorityIssued: false, productionWritten: false, admissionRequested: false, pixInsightStarted: false}));
