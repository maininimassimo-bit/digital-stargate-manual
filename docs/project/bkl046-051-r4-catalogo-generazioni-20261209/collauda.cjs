'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {assemble, canonical} = require('./componi.cjs');
const {verify} = require('../BKL046-051-R4-Mandato-Generazioni-20261209/mandato.cjs');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const encode = value => Buffer.from(canonical(value));
const pair = () => crypto.generateKeyPairSync('ed25519');
const publicOf = key => key.publicKey.export({format: 'der', type: 'spki'});
const sign = (body,key) => encode({body,
    signature: crypto.sign(null, encode(body), key.privateKey).toString('base64')});
const load = name => fs.readFileSync(path.join(__dirname, '..', name));

const commonRaw = load('BKL046-051-F06-Durata-Generazioni-20261209/finali/COMMON-SUBJECT.riallineato.json');
const common = JSON.parse(commonRaw);
const base = JSON.parse(load('BKL046-051-Common-F06-Custody-Rebind-20261209/riscontro-identita.json')).observed;
const arb = pair(), rq = pair(), foreign = pair(), owner = pair();
const trustRaw = encode({protocol: 'DSG_R4_R11_F06_COMMON_TRUST_V1',
    arbPublic: publicOf(arb).toString('base64'), rqPublic: publicOf(rq).toString('base64')});
const shared = {protocol: 'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1', subjectSha256: sha(commonRaw),
    manifestSha256: common.manifestSha256, decision: 'APPROVED'};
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
    trustedF06SubjectSha256: common.f06SubjectSha256, arbRaw, rqRaw, observationRaw,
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
reject('oldF06', () => assemble({...args, trustedF06SubjectSha256: '614c15e7d5e08e5b5b41cfe7f064e5aa61e32356608e989495867fb6f326a925'}),
    /R4_GENERATION_CATALOGUE_F06_SUBJECT/);
reject('oldCommonSubject', () => assemble({...args, trustedCommonSubjectSha256: 'a'.repeat(64)}),
    /R4_GENERATION_CATALOGUE_COMMON_SUBJECT/);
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
