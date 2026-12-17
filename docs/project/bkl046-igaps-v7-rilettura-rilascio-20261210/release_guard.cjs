'use strict';

const assert = require('node:assert/strict');
const hex = /^[a-f0-9]{64}$/;

async function releaseOriginal(owned, grant, readReleased) {
    assert.equal(owned.child.exitCode, 0, 'IGAPS_LAUNCH_ORIGINAL_EXIT');
    assert.equal(owned.child.signalCode, null, 'IGAPS_LAUNCH_ORIGINAL_SIGNAL');
    const witness = grant.witness;
    const expected = {
        operation: grant.operation,
        reservation: grant.reservation,
        guardianPid: witness.guardianPid,
        parentPid: owned.identity.pid,
        operatorPid: owned.identity.callerPid,
        parentCreationFiletime: owned.identity.creationFiletime,
        acquiredSha256: witness.activeSha256,
        originalSha256: witness.originalSha256,
    };
    assert(owned.identity.pid === witness.originalParent.pid &&
        owned.identity.creationFiletime === witness.originalParent.creationFiletime &&
        owned.identity.callerPid === witness.operatorPid, 'IGAPS_RELEASE_ADMISSION_IDENTITY');

    let acknowledgementVerified = false;
    let acknowledgementError;
    try {
        const reply = await owned.release();
        assert.equal(reply.status, 'LEASE_RELEASED', 'IGAPS_RELEASE_ACKNOWLEDGEMENT');
        acknowledgementVerified = true;
    } catch (error) {
        acknowledgementError = error;
    }

    try {
        const receipt = await readReleased(expected);
        assert(receipt.operation === expected.operation && receipt.reservation === expected.reservation &&
            receipt.parentExitCode === 0 && hex.test(receipt.releaseSha256) &&
            hex.test(receipt.generation), 'IGAPS_RELEASE_DURABLE_RECEIPT');
        return {...receipt, acknowledgementVerified};
    } catch (error) {
        const cause = acknowledgementVerified ? error :
            new AggregateError([acknowledgementError, error], 'IGAPS_RELEASE_BOTH_CHANNELS_UNVERIFIED');
        const unresolved = new Error('IGAPS_RELEASE_UNVERIFIED', {cause});
        unresolved.code = 'IGAPS_RELEASE_UNVERIFIED';
        throw unresolved;
    }
}

module.exports = {releaseOriginal};
