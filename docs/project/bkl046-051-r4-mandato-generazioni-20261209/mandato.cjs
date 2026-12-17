'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const SHA = /^[a-f0-9]{64}$/;
const ROOT = 'K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1';
const STATE = ROOT + '\\state-v2';
const REGISTRY = 'HKLM:RegistryIdentity';
const SELECTOR = 'GENERATION.json';
const TAIL = [SELECTOR, REGISTRY, 'CURRENT.json'];
const AUTHORITY_PIN = '8e3ea69c8e5c3bdfab29a710f28107d580a7e03f1f6da69d54c25e6d0aae6482';
const authorityPath = path.join(__dirname, '..', 'BKL046-051-R4-Descrittori-Generazioni-20261209',
    'finali', 'pacchetto', 'f06-release-v1', 'authority.cjs');

function authority() {
    const raw = fs.readFileSync(authorityPath);
    assert.equal(sha(raw), AUTHORITY_PIN, 'R4_GENERATION_MANDATE_VERIFIER');
    const module = {exports: {}};
    vm.compileFunction(raw.toString('utf8'), ['require', 'module'], {filename: authorityPath})(name => {
        assert.equal(name, 'node:crypto');
        return crypto;
    }, module);
    return module.exports;
}

function identity(value) {
    return Array.isArray(value) && value.length === 2 &&
        typeof value[0] === 'string' && /^[1-9][0-9]{0,19}$/.test(value[0]) && BigInt(value[0]) < 2n ** 64n &&
        typeof value[1] === 'string' && /^[a-f0-9]{32}$/.test(value[1]) && !/^0+$/.test(value[1]);
}

function buildIntent(catalogue, installerSha256) {
    const {steps, bytes, common} = catalogue;
    assert(SHA.test(installerSha256), 'R4_GENERATION_MANDATE_INSTALLER');
    assert.equal(steps.length, 24, 'R4_GENERATION_MANDATE_PHASE_COUNT');
    assert.equal(new Set(steps.map(step => step.id)).size, steps.length, 'R4_GENERATION_MANDATE_DUPLICATE');
    assert.equal(bytes.size, steps.length, 'R4_GENERATION_MANDATE_CATALOGUE');
    assert.deepEqual(steps.slice(-3).map(step => step.id), TAIL, 'R4_GENERATION_MANDATE_ORDER');
    for (const step of steps) {
        assert((step.before === null || SHA.test(step.before)) && SHA.test(step.after) &&
            Buffer.isBuffer(bytes.get(step.id)) && sha(bytes.get(step.id)) === step.after,
        'R4_GENERATION_MANDATE_BYTES');
    }
    const subjectRaw = bytes.get('COMMON-SUBJECT.json');
    assert.equal(sha(subjectRaw), common.commonSubjectSha256, 'R4_GENERATION_MANDATE_SUBJECT');
    const subject = JSON.parse(subjectRaw);
    const expected = [...Object.keys(subject.fileSha256), 'COMMON-SUBJECT.json', 'COMMON-ARB.json', 'COMMON-RQ.json',
        'MANIFEST-R4.json', ...TAIL];
    assert.deepEqual([...bytes.keys()].sort(), expected.sort(), 'R4_GENERATION_MANDATE_FILE_SET');
    for (const [member, digest] of Object.entries(subject.fileSha256)) {
        assert(/^(?:f06-release-v1\/)?[A-Za-z0-9][A-Za-z0-9_.-]*$/.test(member) &&
            sha(bytes.get(member)) === digest, 'R4_GENERATION_MANDATE_SUBJECT_MEMBER');
    }
    const currentRaw = bytes.get('CURRENT.json');
    const current = JSON.parse(currentRaw);
    const policy = JSON.parse(bytes.get(REGISTRY));
    const marker = JSON.parse(bytes.get(SELECTOR));
    assert.deepEqual(Object.keys(policy).sort(),
        ['next', 'previousChain', 'previousLock', 'protocol', 'selectorId', 'selectorSha256'],
        'R4_GENERATION_MANDATE_POLICY');
    const next = policy.next;
    assert(current.root === ROOT && current.sharedState === STATE && next.statePath === STATE &&
        current.state === 'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS' &&
        policy.protocol === 'DSG_R4_GENERATION_IDENTITY_V1' &&
        next.protocol === 'DSG_R4_REGISTRY_IDENTITY_V1', 'R4_GENERATION_MANDATE_SCOPE');
    assert(sha(currentRaw) === common.currentSha256 && next.currentSha256 === common.currentSha256 &&
        policy.selectorSha256 === sha(bytes.get(SELECTOR)), 'R4_GENERATION_MANDATE_BINDINGS');
    const observer = current.archiveObserver;
    assert.deepEqual(next.stateChain, observer.stateIds, 'R4_GENERATION_MANDATE_CURRENT_CHAIN');
    assert.deepEqual(next.lock, observer.lockId, 'R4_GENERATION_MANDATE_CURRENT_LOCK');
    assert.deepEqual(marker, {old: policy.previousLock, new: next.lock}, 'R4_GENERATION_MANDATE_SELECTOR');
    assert.equal(next.stateChain.length, 4, 'R4_GENERATION_MANDATE_CHAIN_LENGTH');
    assert.equal(policy.previousChain.length, next.stateChain.length, 'R4_GENERATION_MANDATE_CHAIN_LENGTH');
    assert.deepEqual(policy.previousChain.slice(0, -1), next.stateChain.slice(0, -1),
        'R4_GENERATION_MANDATE_CHAIN');
    const objects = [...next.stateChain, policy.previousChain.at(-1), policy.previousLock, next.lock, policy.selectorId];
    assert(objects.every(item => identity(item) && item[0] === next.lock[0]) &&
        new Set(objects.map(item => item[1])).size === objects.length && identity(observer.archiveId),
    'R4_GENERATION_MANDATE_IDENTITIES');
    const arbSha256 = sha(bytes.get('COMMON-ARB.json')), rqSha256 = sha(bytes.get('COMMON-RQ.json'));
    assert(current.reviews['COMMON-ARB.json'].sha256 === arbSha256 &&
        current.reviews['COMMON-RQ.json'].sha256 === rqSha256 &&
        sha(bytes.get('MANIFEST-R4.json')) === current.manifestSha256 &&
        current.manifestSha256 === subject.manifestSha256, 'R4_GENERATION_MANDATE_REVIEW_PINS');
    assert(steps.at(-3).before === null,
        'R4_GENERATION_MANDATE_SELECTOR_PREEXISTS');
    return {protocol: 'DSG_R4_GENERATION_PUBLICATION_INTENT_V1', host: 'DSG-SHARED', root: ROOT, state: STATE,
        previousChain: policy.previousChain, previousLock: policy.previousLock, nextChain: next.stateChain,
        nextLock: next.lock, selectorId: policy.selectorId, archive: observer.archiveId,
        installerSha256, commonSubjectSha256: common.commonSubjectSha256, arbSha256, rqSha256,
        steps: steps.map(({id, before, after}) => [id, before, after])};
}

const intentSha256 = intent => sha(Buffer.from(JSON.stringify(intent), 'utf8'));

function verify({mandateRaw, trustedOwnerSpki, trustedOwnerSha256, catalogue, installerSha256, now = Date.now}) {
    const {key, signed} = authority();
    const publicKey = key(trustedOwnerSpki);
    assert.equal(sha(publicKey.export({type: 'spki', format: 'der'})), trustedOwnerSha256,
        'R4_GENERATION_MANDATE_OWNER');
    const grant = signed(mandateRaw, publicKey);
    assert.deepEqual(Object.keys(grant).sort(), ['action', 'expiresAtMs', 'intentSha256', 'notBeforeMs', 'protocol']);
    assert(grant.protocol === 'DSG_R4_GENERATION_PUBLICATION_MANDATE_V1' &&
        grant.action === 'PUBLISH_WITH_BOTH_GENERATIONS_SEALED', 'R4_GENERATION_MANDATE_ACTION');
    const intent = buildIntent(catalogue, installerSha256);
    assert.equal(grant.intentSha256, intentSha256(intent), 'R4_GENERATION_MANDATE_INTENT');
    function time() {
        const observed = now();
        assert([observed, grant.notBeforeMs, grant.expiresAtMs].every(Number.isSafeInteger) &&
            grant.notBeforeMs <= observed && observed < grant.expiresAtMs, 'R4_GENERATION_MANDATE_WINDOW');
    }
    time();
    return ({live, step, prefix}) => {
        time();
        for (const name of ['host', 'root', 'state', 'previousChain', 'previousLock', 'nextChain',
            'nextLock', 'selectorId', 'archive']) {
            assert.deepEqual(live[name], intent[name], 'R4_GENERATION_MANDATE_LIVE_' + name);
        }
        assert(live.previousHeld === true && live.nextHeld === true && live.previousReadonly === true &&
            live.nextReadonly === true && live.previousActive === false && live.nextActive === false,
        'R4_GENERATION_MANDATE_LIVE_SEALS');
        assert(Number.isInteger(prefix) && prefix >= 0 && prefix < intent.steps.length &&
            prefix === live.prefix, 'R4_GENERATION_MANDATE_PREFIX');
        assert.deepEqual([step.id, step.before, step.after], intent.steps[prefix], 'R4_GENERATION_MANDATE_PHASE');
        return true;
    };
}

module.exports = {buildIntent, intentSha256, verify};
