'use strict';

const { createHash } = require('node:crypto');
const OPERATION = 'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const SHA = /^[a-f0-9]{64}$/;
const SID = /^S-1-5-21-(?:[0-9]+-){3}[0-9]+$/;
const NONCE = /^[a-f0-9]{32}$/;
const UUID = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const CLOCK = /^[1-9][0-9]{0,19}$/;

function need(value, reason) {
    if (!value) throw new Error(reason);
}

function canonical(row) {
    if (typeof row === 'bigint') return row.toString();
    if (Array.isArray(row)) return '[' + row.map(canonical).join(',') + ']';
    if (row && typeof row === 'object') {
        return '{' + Object.keys(row).sort().map(key => JSON.stringify(key) + ':' + canonical(row[key])).join(',') + '}';
    }
    return JSON.stringify(row);
}

function exact(value, fields) {
    return value && Object.getPrototypeOf(value) === Object.prototype
        && Object.keys(value).sort().join(',') === fields.slice().sort().join(',');
}

function validHash(value) {
    return typeof value === 'string' && SHA.test(value);
}

function processFacts(row) {
    return Number.isSafeInteger(row?.pid) && row.pid > 0 && row.pid <= 0xffffffff &&
        Number.isSafeInteger(row.session) && row.session > 0 &&
        typeof row.creationFiletime === 'string' && CLOCK.test(row.creationFiletime);
}

function peer(row, session) {
    return exact(row, ['facts', 'imageSha256']) && exact(row.facts, ['pid', 'session', 'creationFiletime', 'exe'])
        && processFacts(row.facts) && row.facts.session === session && validHash(row.imageSha256)
        && typeof row.facts.exe === 'string' && /^[a-z]:[\\/]/i.test(row.facts.exe);
}

function ntfsIdentity(parts) {
    need(Array.isArray(parts) && parts.length === 3 && parts.every(item =>
        typeof item === 'string' && CLOCK.test(item)), 'DECAM_HANDOFF_STORAGE_ID');
    const identity = parts.map(item => BigInt(item));
    need(identity.every(item => item < (1n << 64n)), 'DECAM_HANDOFF_STORAGE_ID');
    return identity;
}

function prepare({ bound, access, acknowledgement, bridge, observer, acquisition, usage,
                   operatorSid, descriptorSha256 }) {
    const { scope: own, grant, guardian_pid, nonce } = bound;
    const { caller, guardian, originalParent } = access;
    need(access.accessMask === 0x101000 && [caller, guardian, originalParent].every(processFacts) &&
        caller.pid === process.pid && acknowledgement.callerPid === caller.pid &&
        acknowledgement.status === 'ORIGINAL_BOUND' && guardian.pid === guardian_pid &&
        guardian.pid === grant.guardianPid && originalParent.pid === own.originalParentPid &&
        originalParent.pid === acknowledgement.pid &&
        originalParent.creationFiletime === own.originalParentFiletime &&
        originalParent.creationFiletime === acknowledgement.creationFiletime &&
        [caller, guardian, originalParent].every(row => row.session === own.session), 'DECAM_HANDOFF_ORIGINAL_PROCESS');
    need(own.operation === OPERATION && grant.operation === OPERATION && grant.milestone === 'BKL-046' &&
        typeof own.reservation === 'string' && UUID.test(own.reservation) && own.reservation === grant.reservation &&
        typeof nonce === 'string' && NONCE.test(nonce) && typeof own.request === 'string' &&
        /^[A-Za-z0-9_-]{1,128}$/.test(own.request) && [descriptorSha256, grant.currentSha256,
            grant.r4ManifestSha256, grant.activeSha256, grant.originalSha256].every(validHash),
    'DECAM_HANDOFF_RESERVATION');
    need(peer(bridge, own.session) && peer(observer, own.session) && new Set([
        bridge.facts.pid, observer.facts.pid, caller.pid, guardian.pid, originalParent.pid,
    ]).size === 5 && BigInt(bridge.facts.creationFiletime) >= BigInt(caller.creationFiletime),
    'DECAM_HANDOFF_PEER');
    need(acquisition?.action === 'ACQUIRE' && validHash(acquisition.claimSha256) &&
        typeof acquisition.sessionNonce === 'string' && NONCE.test(acquisition.sessionNonce) &&
        typeof operatorSid === 'string' && SID.test(operatorSid) &&
        exact(usage, ['enrolled', 'enrolled_id', 'actions', 'actions_id']) &&
        [usage.enrolled, usage.actions].every(value => typeof value === 'string' && /^O:[\\/]/i.test(value)),
    'DECAM_HANDOFF_USAGE');
    const usageExact = { ...usage, enrolled_id: ntfsIdentity(usage.enrolled_id), actions_id: ntfsIdentity(usage.actions_id) };
    const scope = { operation: OPERATION, reservation: own.reservation, session: own.session, slot: 221,
        request: own.request, nonce, descriptorSha256, originalParentPid: own.originalParentPid,
        currentSha256: grant.currentSha256, r4ManifestSha256: grant.r4ManifestSha256 };
    const handoff = { scope, fd3: { scope: own, ack: acknowledgement, grant, guardian_pid },
        callerPid: caller.pid, callerFiletime: caller.creationFiletime, bridge, observer,
        operatorSid, usage: usageExact, acquisitionSha256: acquisition.claimSha256 };
    const raw = Buffer.from(canonical(handoff));
    need(raw.length <= 32768, 'DECAM_HANDOFF_SIZE');
    return { raw, sha256: createHash('sha256').update(raw).digest('hex') };
}

module.exports = { prepare };
