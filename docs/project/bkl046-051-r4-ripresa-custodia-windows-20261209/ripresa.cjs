'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { classify } = require('../BKL046-051-R4-Pubblicazione-Ripresa-20261209/catalogo.cjs');

const policyId = 'HKLM:RegistryIdentity';
const recovery = 'PROTECTED_PREFIX_REQUIRES_REVIEWED_RECOVERY';
const complete = 'COMPLETE_BYTES_REOPEN_REQUIRES_AUTHORITY';
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');

async function resumeNext(catalogue, backend) {
    const { steps, bytes } = catalogue;
    const read = async () => {
        const { observed, custody } = await backend.readHeld();
        return classify(steps, observed, custody);
    };
    const before = await read();
    if (before.state === complete) return before;
    assert.equal(before.state, recovery, 'R4_RESUME_REFUSED');
    const step = steps[before.prefix];
    const verifiedBytes = Buffer.from(bytes.get(step.id));
    assert.equal(sha(verifiedBytes), step.after, 'R4_RESUME_CANDIDATE_PIN');

    async function confirm() {
        // The adapter must verify the reviewed scope and the live lock handle.
        assert.equal(await backend.authorizeHeld(step, before.prefix), true, 'R4_RESUME_AUTHORITY');
        assert.deepEqual(await read(), before, 'R4_RESUME_PREFIX_DRIFT');
    }

    await confirm();
    if (step.id === policyId) await backend.writePolicyHeld(verifiedBytes);
    else {
        const target = backend.destination(step.id);
        const temporary = path.join(path.dirname(target), `.r4-pending-${crypto.randomUUID()}`);
        const fd = fs.openSync(temporary, 'wx+');
        try {
            fs.writeFileSync(fd, verifiedBytes);
            fs.fsyncSync(fd);
            const readback = Buffer.alloc(verifiedBytes.length);
            assert.equal(fs.readSync(fd, readback, 0, readback.length, 0), readback.length,
                'R4_RESUME_STAGE_LENGTH');
            assert.equal(fs.fstatSync(fd).size, readback.length, 'R4_RESUME_STAGE_SIZE');
            assert.equal(sha(readback), step.after, 'R4_RESUME_STAGE_PIN');
        } finally {
            fs.closeSync(fd);
        }
        await confirm();
        // Reopening, cleanup of interrupted stages, and release are separate operations.
        assert.equal(sha(fs.readFileSync(temporary)), step.after, 'R4_RESUME_STAGE_READBACK');
        fs.renameSync(temporary, target);
    }

    const after = await read();
    assert(!after.state.startsWith('REFUSE_') && after.prefix === before.prefix + 1,
        'R4_RESUME_STEP_READBACK');
    return after;
}

module.exports = { resumeNext };
