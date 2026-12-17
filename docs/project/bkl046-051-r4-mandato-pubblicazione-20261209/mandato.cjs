'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const digest = /^[0-9a-f]{64}$/;
const authorityPath = path.join(__dirname, '..', 'BKL046-051-Common-F06-Custody-Rebind-20261209',
    'pacchetto', 'f06-release-v1', 'authority.cjs');
const authorityPin = '8e3ea69c8e5c3bdfab29a710f28107d580a7e03f1f6da69d54c25e6d0aae6482';
const protocol = 'DSG_R4_PROTECTED_PUBLICATION_MANDATE_V1';

function signatureVerifier() {
    const raw = fs.readFileSync(authorityPath);
    assert.equal(sha(raw), authorityPin, 'R4_MANDATE_VERIFIER_PIN');
    const module = { exports: {} };
    vm.compileFunction(raw.toString('utf8'), ['require', 'module'], { filename: authorityPath })(name => {
        assert.equal(name, 'node:crypto');
        return crypto;
    }, module);
    return module.exports;
}

function buildIntent(catalogue, installerSha256) {
    assert.match(installerSha256, digest, 'R4_MANDATE_INSTALLER_PIN');
    const { steps, bytes, common } = catalogue;
    assert.equal(steps.length, 23, 'R4_MANDATE_STEP_COUNT');
    assert.equal(new Set(steps.map(step => step.id)).size, steps.length, 'R4_MANDATE_STEP_DUPLICATE');
    for (const step of steps) {
        assert(step.before === null || digest.test(step.before), 'R4_MANDATE_BASELINE_PIN');
        assert.equal(sha(bytes.get(step.id)), step.after, 'R4_MANDATE_STEP_PIN');
    }
    assert.deepEqual(steps.slice(-2).map(step => step.id), ['HKLM:RegistryIdentity', 'CURRENT.json']);
    const current = JSON.parse(bytes.get('CURRENT.json'));
    const policy = JSON.parse(bytes.get('HKLM:RegistryIdentity'));
    assert.equal(current.root, 'K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1', 'R4_MANDATE_ROOT');
    assert.equal(policy.statePath, current.sharedState, 'R4_MANDATE_STATE');
    assert.equal(steps.at(-1).after, common.currentSha256, 'R4_MANDATE_CURRENT_PIN');
    assert.equal(policy.currentSha256, common.currentSha256, 'R4_MANDATE_POLICY_CURRENT');
    assert.deepEqual(policy.stateChain, current.archiveObserver.stateIds, 'R4_MANDATE_POLICY_CHAIN');
    assert.deepEqual(policy.lock, current.archiveObserver.lockId, 'R4_MANDATE_POLICY_LOCK');
    return {
        protocol: 'DSG_R4_PROTECTED_PUBLICATION_INTENT_V1', host: 'DSG-SHARED',
        root: current.root, state: current.sharedState, stateChain: policy.stateChain,
        lock: policy.lock, archive: current.archiveObserver.archiveId,
        installerSha256, commonSubjectSha256: common.commonSubjectSha256,
        arbSha256: sha(bytes.get('COMMON-ARB.json')), rqSha256: sha(bytes.get('COMMON-RQ.json')),
        steps: steps.map(({ id, before, after }) => [id, before, after]),
    };
}

const intentSha256 = intent => sha(Buffer.from(JSON.stringify(intent), 'utf8'));

function verify({ mandateRaw, trustedOwnerSpki, trustedOwnerSha256, catalogue, installerSha256, now = Date.now }) {
    const { signed, key } = signatureVerifier();
    const identity = key(trustedOwnerSpki);
    assert.match(trustedOwnerSha256, digest, 'R4_MANDATE_OWNER_PIN');
    assert.equal(sha(identity.export({ type: 'spki', format: 'der' })), trustedOwnerSha256, 'R4_MANDATE_OWNER_PIN');
    const grant = signed(mandateRaw, identity);
    assert.deepEqual(Object.keys(grant).sort(), ['action', 'expiresAtMs', 'intentSha256', 'notBeforeMs', 'protocol']);
    assert.equal(grant.protocol, protocol, 'R4_MANDATE_PROTOCOL');
    assert.equal(grant.action, 'PUBLISH_WHILE_PROTECTED', 'R4_MANDATE_ACTION');
    const intent = buildIntent(catalogue, installerSha256);
    assert.equal(grant.intentSha256, intentSha256(intent), 'R4_MANDATE_SCOPE');
    const checkTime = () => {
        const time = now();
        assert([time, grant.notBeforeMs, grant.expiresAtMs].every(Number.isSafeInteger) &&
            grant.notBeforeMs <= time && time < grant.expiresAtMs, 'R4_MANDATE_WINDOW');
    };
    checkTime();
    return function authorize({ live, step, prefix }) {
        checkTime();
        assert.equal(live.host, intent.host, 'R4_MANDATE_LIVE_HOST');
        assert.equal(live.root, intent.root, 'R4_MANDATE_LIVE_ROOT');
        assert.deepEqual(live.stateChain, intent.stateChain, 'R4_MANDATE_LIVE_CHAIN');
        assert.deepEqual(live.lock, intent.lock, 'R4_MANDATE_LIVE_LOCK');
        assert.deepEqual(live.archive, intent.archive, 'R4_MANDATE_LIVE_ARCHIVE');
        assert(live.lockHeld === true && live.lockReadonly === true && live.activeRecord === false,
            'R4_MANDATE_LIVE_PROTECTION');
        assert(Number.isInteger(prefix) && prefix >= 0 && prefix < intent.steps.length, 'R4_MANDATE_PREFIX');
        assert.deepEqual([step.id, step.before, step.after], intent.steps[prefix], 'R4_MANDATE_PHASE');
        return true;
    };
}

module.exports = { buildIntent, intentSha256, verify };
