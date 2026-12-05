'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const crypto = require('node:crypto');
const { EventEmitter } = require('node:events');
const fs = require('node:fs/promises');
const path = require('node:path');
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const OWNER_PIN = '582b2ee102342daff70b32f2dcc082be2fbe8f71324d8fe3f3cd5cff0c1f66f1';
const ARB_PIN = '332ba387aeebdfe229723a79776fded7692638b5d6a36e2a3b4a37295496a4d0';

function makeHost() {
    function forbidden() { throw Error('NO_COORDINATOR_OR_SPAWN_THROUGH_OWNER'); }
    return { fs: {readFileSync: forbidden}, crypto, cp: {spawn: forbidden}, require: forbidden };
}

function within(promise) {
    return new Promise((resolve,reject) => {
        const timer = setTimeout(() => reject(Error('CLOSE_OBSERVER_TIMEOUT')), 3000);
        promise.then(value => { clearTimeout(timer); resolve(value); },
                     error => { clearTimeout(timer); reject(error); });
    });
}

async function absentExecutable(Owner, role, scratch) {
    const target = path.join(scratch, 'deliberately-absent-witness.exe');
    await assert.rejects(fs.stat(target), { code: 'ENOENT' });
    const child = spawn(target, [], { cwd: scratch, windowsHide: true });
    const owner = new Owner(makeHost(), 'a'.repeat(32));
    let primary;
    try {
        owner.capture(role, child);
    } catch (error) {
        primary = error;
    }
    const original = owner[role];
    assert.equal(primary?.message, 'API_PROBE_COMMON_ORIGINAL_CHILD');
    assert.equal(original.child, child);
    assert.equal(original.captureError, primary);
    assert.equal(owner.firstError, primary);
    const close = await within(original.closePromise);
    assert.equal(original.error?.code, 'ENOENT');
    assert.equal(original.close, close);
    assert.equal(close.signal, null);
    assert.notEqual(close.code, 0);
    assert.ok(owner.secondaryErrors.includes(original.error));
    assert.equal(owner.failed, true);
    assert.throws(() => owner.custody(), /ORIGINAL_ACTOR_OR_FAILED/);
    return { role, case: 'missing-executable', retainedOriginal: true, primaryPreserved: true,
             asyncError: original.error.code, nonzeroCloseObserved: true, holdFence: true };
}

async function validationFailure(Owner, role, field) {
    const child = new EventEmitter();
    child.pid = 415;
    child._handle = {};
    child.stdin = {};
    child.stdout = {};
    child.stderr = {};
    const primary = Error('SYNTHETIC_VALIDATION_GETTER');
    Object.defineProperty(field === 'streamHandle' ? child.stdout : child,
                          field === 'streamHandle' ? '_handle' : field, { get() { throw primary; } });
    const owner = new Owner(makeHost(), 'b'.repeat(32));
    assert.throws(() => owner.capture(role, child), error => error === primary);
    const original = owner[role];
    assert.equal(original.child, child);
    assert.equal(original.captureError, primary);
    assert.equal(owner.firstError, primary);
    const later = Error('SYNTHETIC_ASYNC_CLOSE_ERROR');
    child.emit('error', later);
    child.emit('close', 7, null);
    assert.deepEqual(await within(original.closePromise), {code:7,signal:null});
    assert.equal(original.error, later);
    assert.ok(owner.secondaryErrors.includes(later));
    assert.throws(() => owner.custody(), /ORIGINAL_ACTOR_OR_FAILED/);
    return { role, case: 'throwing-' + field, retainedOriginal: true, primaryPreserved: true,
             asyncErrorCaptured: true, nonzeroCloseObserved: true, holdFence: true };
}

async function main(modulePath, arbPath, scratch, out) {
    assert.equal(sha(await fs.readFile(modulePath)), OWNER_PIN);
    const arbRaw = await fs.readFile(arbPath);
    assert.equal(sha(arbRaw), ARB_PIN);
    const arb = JSON.parse(arbRaw);
    assert.equal(arb.findings.filter(row => row.id === 'ARB-APIOP-R4-001').length,1);
    const { OwnedCommonAdmission } = require(modulePath);
    const cases = [];
    for (const role of ['guardian','parent']) {
        cases.push(await absentExecutable(OwnedCommonAdmission,role,scratch));
        for (const field of ['pid','stdout','streamHandle']) {
            cases.push(await validationFailure(OwnedCommonAdmission,role,field));
        }
    }
    const result = { schema:'BKL051_API_PROBE_R4_FAILED_CHILD_REGRESSION_V1',
                     finding:'ARB-APIOP-R4-001', installedOwnerSha256:OWNER_PIN,
                     originalArbSha256:ARB_PIN, cases, failedSpawnAttempts:2, successfulChildStarts:0,
                     coordinatorInvocations:0, pixInsightStarted:false, scientificClosures:0 };
    await fs.writeFile(out, JSON.stringify(result,null,2)+'\n', {flag:'wx'});
}

main(...process.argv.slice(2)).catch(error => {
    console.error(error);
    process.exitCode = 1;
});
