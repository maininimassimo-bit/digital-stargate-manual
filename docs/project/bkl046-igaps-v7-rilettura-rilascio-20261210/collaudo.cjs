'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const crypto = require('node:crypto');
const {compileFunction} = require('node:vm');
const {releaseOriginal} = require('./release_guard.cjs');

const OLD = 'O:\\BKL046-IGAPS-candidata-revisione-v6\\build-a\\release_guard.cjs';
const OLD_PIN = '25a6bd027fbddc8652f4c10b7185df6ad4a5477a927d4f3d9680bcd83e7d689c';
const grant = {
    operation: 'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001',
    reservation: '649cace1-3343-4c89-8867-56af16c5a219',
    witness: {
        guardianPid: 12, operatorPid: 21,
        originalParent: {pid: 31, creationFiletime: '134420010000000000'},
        activeSha256: 'a'.repeat(64), originalSha256: 'b'.repeat(64),
    },
};
const receipt = {operation: grant.operation, reservation: grant.reservation,
    parentExitCode: 0, releaseSha256: 'c'.repeat(64), generation: 'd'.repeat(64)};
const dropped = new Error('test acknowledgement lost');
const missing = new Error('test durable record missing');
const accepted = () => ({status: 'LEASE_RELEASED'});

function fixture(release, read, options = {}) {
    const calls = {release: 0, read: 0};
    const owned = {
        child: {exitCode: options.exitCode ?? 0, signalCode: null},
        identity: {...grant.witness.originalParent, callerPid: options.callerPid ?? 21},
        async release() {
            calls.release++;
            return release();
        },
    };
    async function readback(expected) {
        calls.read++;
        assert.deepEqual(expected, {operation: grant.operation, reservation: grant.reservation,
            guardianPid: 12, parentPid: 31, operatorPid: 21, parentCreationFiletime: '134420010000000000',
            acquiredSha256: 'a'.repeat(64), originalSha256: 'b'.repeat(64)});
        return read();
    }
    return {owned, readback, calls};
}

function oldRelease() {
    const raw = fs.readFileSync(OLD);
    assert.equal(crypto.createHash('sha256').update(raw).digest('hex'), OLD_PIN);
    const slot = {exports: {}};
    compileFunction(raw.toString('utf8'), ['require', 'module'], {filename: OLD})(require, slot);
    return slot.exports.releaseOriginal;
}

async function main() {
    const lose = () => { throw dropped; };
    const old = fixture(lose, () => receipt);
    await assert.rejects(oldRelease()(old.owned, grant, old.readback), {code: 'IGAPS_RELEASE_UNVERIFIED'});
    assert.deepEqual(old.calls, {release: 1, read: 0});

    const direct = fixture(accepted, () => receipt);
    const absentAck = fixture(lose, () => receipt);
    const invalidAck = fixture(() => ({status: 'OTHER'}), () => receipt);
    for (const [test, ack] of [[direct, true], [absentAck, false], [invalidAck, false]]) {
        assert.deepEqual(await releaseOriginal(test.owned, grant, test.readback),
            {...receipt, acknowledgementVerified: ack});
        assert.deepEqual(test.calls, {release: 1, read: 1});
    }

    const uncertain = fixture(lose, () => { throw missing; });
    await assert.rejects(releaseOriginal(uncertain.owned, grant, uncertain.readback), error =>
        error.code === 'IGAPS_RELEASE_UNVERIFIED' &&
        error.cause instanceof AggregateError && error.cause.errors[0] === dropped &&
        error.cause.errors[1] === missing);
    const wrongReceipt = fixture(accepted, () => ({...receipt, reservation: 'other'}));
    await assert.rejects(releaseOriginal(wrongReceipt.owned, grant, wrongReceipt.readback),
        {code: 'IGAPS_RELEASE_UNVERIFIED'});
    for (const test of [uncertain, wrongReceipt]) assert.deepEqual(test.calls, {release: 1, read: 1});

    for (const [option, code] of [[{exitCode: 2}, /IGAPS_LAUNCH_ORIGINAL_EXIT/],
        [{callerPid: 22}, /IGAPS_RELEASE_ADMISSION_IDENTITY/]]) {
        const test = fixture(accepted, () => receipt, option);
        await assert.rejects(releaseOriginal(test.owned, grant, test.readback), code);
        assert.deepEqual(test.calls, {release: 0, read: 0});
    }
    console.log(JSON.stringify({schema: 'BKL046_IGAPS_RELEASE_RECOVERY_FIXTURE_V1',
        oldLostAckReadbackCalls: 0, conclusiveCases: 3, rejectedCases: 4, explicitReleaseRetries: 0,
        realCoordinatorTouched: false, nativeExecutions: 0, scientificClosures: 0}, null, 2));
}

main().catch(error => { console.error(error); process.exitCode = 1; });
