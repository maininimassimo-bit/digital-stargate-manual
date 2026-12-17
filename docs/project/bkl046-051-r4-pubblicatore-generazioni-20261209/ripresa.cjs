'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const {buildIntent, verify} = require('../BKL046-051-R4-Mandato-Generazioni-20261209/mandato.cjs');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const DONE = 'COMPLETE_BOTH_GENERATIONS_SEALED';

function publisher(inputs, backend) {
    const {steps, bytes} = inputs.catalogue;
    const authorize = verify(inputs);
    const intended = buildIntent(inputs.catalogue, inputs.installerSha256);
    // Keep the approved metadata and byte copies independent of caller mutations.
    const roster = steps.map(step => Object.freeze({...step}));
    assert(roster.every(step => step.before !== step.after), 'R4_PUBLISH_AMBIGUOUS_PHASE');
    const payload = new Map([...bytes].map(([leaf, value]) => [leaf, Buffer.from(value)]));

    async function read() {
        const {live, observed} = await backend.readHeld();
        assert.equal(observed.size, roster.length, 'R4_PUBLISH_OBSERVED_SET');
        for (const field of ['host', 'root', 'state', 'previousChain', 'previousLock', 'nextChain',
            'nextLock', 'selectorId', 'archive']) {
            assert.deepEqual(live[field], intended[field], 'R4_PUBLISH_IDENTITY:' + field);
        }
        assert(live.previousHeld === true && live.nextHeld === true && live.previousReadonly === true &&
            live.nextReadonly === true && live.previousActive === false && live.nextActive === false,
        'R4_PUBLISH_NOT_SEALED');
        let prefix = 0;
        for (const [index, step] of roster.entries()) {
            const observedHash = observed.get(step.id);
            if (observedHash === step.after) {
                assert.equal(index, prefix, 'R4_PUBLISH_ORDER');
                prefix++;
            } else {
                assert.equal(observedHash, step.before, 'R4_PUBLISH_UNKNOWN_BYTES');
            }
        }
        assert.equal(live.prefix, prefix, 'R4_PUBLISH_PREFIX_DRIFT');
        return {live, prefix};
    }

    return async function resumeNext() {
        const first = await read();
        if (first.prefix === roster.length) return {state: DONE, prefix: first.prefix};
        const step = roster[first.prefix];
        const raw = Buffer.from(payload.get(step.id));
        assert.equal(sha(raw), step.after, 'R4_PUBLISH_BYTES');
        const confirm = async () => {
            const next = await read();
            assert.equal(next.prefix, first.prefix, 'R4_PUBLISH_PREFIX_DRIFT');
            assert(authorize({live: next.live, step, prefix: first.prefix}), 'R4_PUBLISH_DENIED');
        };
        await confirm();
        // The adapter must hold both locks throughout, revalidate the same
        // prefix at commit time, and publish the pre-bound selector by handle.
        await backend.writeHeld({step, raw, prefix: first.prefix}, confirm);
        const after = await read();
        assert.equal(after.prefix, first.prefix + 1, 'R4_PUBLISH_READBACK');
        return {state: after.prefix === roster.length ? DONE : 'PUBLISHING_SEALED', prefix: after.prefix};
    };
}

module.exports = {publisher};
