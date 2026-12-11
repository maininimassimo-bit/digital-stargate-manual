'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const crypto = require('node:crypto');
const { prepare } = require('./consegna.cjs');
const usage = JSON.parse(fs.readFileSync(0));
const operation = 'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const reservation = '00000000-0000-4000-8000-000000000033';
const session = 2;
const facts = (pid, clock) => ({ pid, session, creationFiletime: clock });
const caller = facts(process.pid, '134400010000000001');
const guardian = facts(process.pid + 1, '134400010000000002');
const originalParent = facts(process.pid + 2, '134400010000000003');
const peers = pid => ({ facts: { ...facts(pid, '134400010000000004'), exe: 'C:/Fixture/python.exe' },
    imageSha256: 'a'.repeat(64) });
const bound = { scope: { operation, reservation, session, request: 'fixture-orion',
    originalParentPid: originalParent.pid, originalParentFiletime: originalParent.creationFiletime },
    grant: { operation, reservation, milestone: 'BKL-046', guardianPid: guardian.pid, currentSha256: 'b'.repeat(64),
        r4ManifestSha256: 'c'.repeat(64), activeSha256: 'd'.repeat(64), originalSha256: 'e'.repeat(64) },
    guardian_pid: guardian.pid, nonce: 'f'.repeat(32) };
const input = { bound, access: { caller, guardian, originalParent, accessMask: 0x101000 },
    acknowledgement: { status: 'ORIGINAL_BOUND', pid: originalParent.pid,
        callerPid: caller.pid, creationFiletime: originalParent.creationFiletime },
    bridge: peers(process.pid + 3), observer: peers(process.pid + 4), usage,
    acquisition: { action: 'ACQUIRE', claimSha256: '1'.repeat(64), sessionNonce: '2'.repeat(32) },
    operatorSid: 'S-1-5-21-1-2-3-4', descriptorSha256: '3'.repeat(64) };
const result = prepare(input);
assert.equal(result.sha256, crypto.createHash('sha256').update(result.raw).digest('hex'));
assert.throws(() => prepare({ ...input, observer: input.bridge }), /DECAM_HANDOFF_PEER/);
assert.throws(() => prepare({ ...input, acknowledgement: { ...input.acknowledgement, creationFiletime: '1' } }),
    /DECAM_HANDOFF_ORIGINAL_PROCESS/);
assert.throws(() => prepare({ ...input, usage: { ...usage, enrolled_id: usage.enrolled_id.map(Number) } }),
    /DECAM_HANDOFF_STORAGE_ID/);
process.stdout.write(result.raw);
