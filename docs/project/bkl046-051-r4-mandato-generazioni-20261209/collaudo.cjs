'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const mandate = require('./mandato.cjs');

const source = path.join(__dirname, '..', 'BKL046-051-R4-Descrittori-Generazioni-20261209', 'finali');
const commonVerifier = require(path.join(source, 'pacchetto', 'binding-comune.cjs'));
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object') {
        return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
    }
    return JSON.stringify(value);
}
const encode = value => Buffer.from(canonical(value));
const load = name => fs.readFileSync(path.join(source, name));
const pin = (number, volume = '101') => [volume, number.toString(16).padStart(32, '0')];
const publicBytes = pair => pair.publicKey.export({type: 'spki', format: 'der'});
const pair = () => crypto.generateKeyPairSync('ed25519');
const sign = (body, identity) => encode({body,
    signature: crypto.sign(null, encode(body), identity.privateKey).toString('base64')});

const subjectRaw = load('COMMON-SUBJECT.proposto.json');
const subject = JSON.parse(subjectRaw);
const subjectSha = sha(subjectRaw);
const arb = pair(), rq = pair(), owner = pair(), foreign = pair();
const review = {protocol: 'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1', subjectSha256: subjectSha,
    manifestSha256: subject.manifestSha256, decision: 'APPROVED'};
const arbRaw = sign({...review, role: 'ARB'}, arb);
const rqRaw = sign({...review, role: 'RQ', arbSha256: sha(arbRaw)}, rq);
const reviews = Object.fromEntries([['COMMON-ARB.json', arbRaw], ['COMMON-RQ.json', rqRaw]]
    .map(([name, raw]) => [name, {path: subject.root + '\\' + name, sha256: sha(raw), result: 'APPROVED'}]));
const current = {...JSON.parse(load('CURRENT.proposto.json')),
    state: 'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS', reviews,
    archiveObserver: {protocol: 'DSG_R4_ARCHIVE_OBSERVER_V1',
        stateIds: [1, 2, 3, 5].map(number => pin(number)), lockId: pin(7), archiveId: pin(1, '202')}};
const currentRaw = encode(current);
const bytes = new Map(Object.keys(subject.fileSha256).map(name => [name, load('pacchetto/' + name)]));
for (const [name, raw] of [['CURRENT.json', currentRaw], ['COMMON-SUBJECT.json', subjectRaw],
    ['COMMON-ARB.json', arbRaw], ['COMMON-RQ.json', rqRaw], ['MANIFEST-R4.json', load('MANIFEST-R4.proposto.json')]]) {
    bytes.set(name, raw);
}
const commonOptions = {read: name => bytes.get(name),
    trustedSubjectSha256: subjectSha, trustedCurrentSha256: sha(currentRaw),
    expectedF06SubjectSha256: subject.f06SubjectSha256, expectedRoot: subject.root,
    trustRaw: encode({protocol: 'DSG_R4_R11_F06_COMMON_TRUST_V1', arbPublic: publicBytes(arb).toString('base64'),
        rqPublic: publicBytes(rq).toString('base64')})};
const verified = commonVerifier.verify({...commonOptions, trustedTrustSha256: sha(commonOptions.trustRaw)});
const common = {commonSubjectSha256: verified.subjectSha256, currentSha256: verified.currentSha256};
const marker = encode({old: pin(6), new: pin(7)});
const machinePolicy = {protocol: 'DSG_R4_GENERATION_IDENTITY_V1',
    next: {protocol: 'DSG_R4_REGISTRY_IDENTITY_V1', statePath: current.sharedState,
        stateChain: current.archiveObserver.stateIds, lock: pin(7), currentSha256: common.currentSha256},
    previousChain: [1, 2, 3, 4].map(number => pin(number)), previousLock: pin(6),
    selectorId: pin(8), selectorSha256: sha(marker)};
bytes.set('GENERATION.json', marker);
bytes.set('HKLM:RegistryIdentity', encode(machinePolicy));
const steps = [...bytes.keys()].filter(name => name !== 'CURRENT.json').concat('CURRENT.json')
    .map(id => ({id, before: null, after: sha(bytes.get(id))}));
const catalogue = {bytes, steps, common};
const installerSha256 = 'a'.repeat(64); // Fixture only, no production installer.
const intent = mandate.buildIntent(catalogue, installerSha256);
const grant = {protocol: 'DSG_R4_GENERATION_PUBLICATION_MANDATE_V1', action: 'PUBLISH_WITH_BOTH_GENERATIONS_SEALED',
    intentSha256: mandate.intentSha256(intent), notBeforeMs: 1000, expiresAtMs: 2000};
let clock = 1500;
const inputs = {mandateRaw: sign(grant, owner), trustedOwnerSpki: publicBytes(owner).toString('base64'),
    trustedOwnerSha256: sha(publicBytes(owner)), catalogue, installerSha256, now: () => clock};
const authorizes = mandate.verify(inputs);
const live = {...intent, previousHeld: true, nextHeld: true, previousReadonly: true, nextReadonly: true,
    previousActive: false, nextActive: false, prefix: 0};
steps.forEach((step, prefix) => assert(authorizes({live: {...live, prefix}, step, prefix})));
const rejects = [];
function reject(label, fn, reason) {
    assert.throws(fn, reason);
    rejects.push(label);
}
reject('foreignOwner', () => mandate.verify({...inputs, mandateRaw: sign(grant, foreign)}), /F06_AUTHORITY_SIGNATURE/);
reject('activateNewGeneration', () => mandate.verify({...inputs, mandateRaw: sign({...grant, action: 'ACTIVATE'}, owner)}),
    /R4_GENERATION_MANDATE_ACTION/);
reject('wrongInstaller', () => mandate.verify({...inputs, installerSha256: 'b'.repeat(64)}),
    /R4_GENERATION_MANDATE_INTENT/);
reject('movedSelector', () => mandate.verify({...inputs, catalogue: {...catalogue,
    steps: [...steps.slice(0, -3), steps.at(-2), steps.at(-3), steps.at(-1)]}}), /R4_GENERATION_MANDATE_ORDER/);
const step = steps[0];
function changed(id, raw) {
    return {...catalogue, bytes: new Map(bytes).set(id, raw),
        steps: steps.map(row => row.id === id ? {...row, after: sha(raw)} : row)};
}
reject('aliasedSelector', () => mandate.buildIntent(changed('HKLM:RegistryIdentity',
    encode({...machinePolicy, selectorId: pin(7)})), installerSha256), /R4_GENERATION_MANDATE_IDENTITIES/);
reject('selectorDigest', () => mandate.buildIntent(changed('GENERATION.json', encode({old: pin(5), new: pin(7)})),
    installerSha256), /R4_GENERATION_MANDATE_BINDINGS/);
for (const [key, value] of [['previousLock', pin(9)], ['nextLock', pin(9)], ['selectorId', pin(9)], ['archive', pin(9)]]) {
    reject(key, () => authorizes({live: {...live, [key]: value}, step, prefix: 0}),
        new RegExp('R4_GENERATION_MANDATE_LIVE_' + key));
}
for (const [key, value] of [['previousActive', true], ['nextActive', true], ['previousReadonly', false],
    ['nextReadonly', false], ['previousHeld', false], ['nextHeld', false]]) {
    reject(key, () => authorizes({live: {...live, [key]: value}, step, prefix: 0}), /R4_GENERATION_MANDATE_LIVE_SEALS/);
}
reject('observedPrefixChanged', () => authorizes({live: {...live, prefix: 1}, step, prefix: 0}),
    /R4_GENERATION_MANDATE_PREFIX/);
clock = 2000;
reject('expiredDuringPublication', () => authorizes({live, step, prefix: 0}), /R4_GENERATION_MANDATE_WINDOW/);

console.log(JSON.stringify({fixtureOnly: true, boundPhases: steps.length, rejected: rejects,
    productionAuthorityIssued: false, canonicalWritten: false, admissionRequested: false, pixInsightStarted: false}));
