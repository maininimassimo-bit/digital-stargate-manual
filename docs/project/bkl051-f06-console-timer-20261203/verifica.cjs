'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const crypto = require('node:crypto');
const path = require('node:path');
const sha = value => crypto.createHash('sha256').update(value).digest('hex');

function setup(raw) {
    const timers = new Map();
    const module = {exports:{}};
    vm.runInNewContext(raw.toString('utf8'), {
        module, Reflect,
        setTimeout(callback, timeout) {
            assert.equal(timeout, 60000);
            const timer = {};
            timers.set(timer,callback);
            return timer;
        },
        clearTimeout(timer) { timers.delete(timer); },
    });
    const gate = module.exports.makeConsoleGate();
    return {gate,timers};
}

async function verify(raw, expectLeakedTimer) {
    const summary = {};
    for (const [name, accepted] of [['accepted',true],['declined',false]]) {
        const {gate,timers} = setup(raw);
        const waiting = gate.waitForReview();
        assert.equal(timers.size,1);
        gate.submitReview({accepted,consoleSha256:'4'.repeat(64)});
        assert.equal(await waiting,accepted);
        assert.equal(timers.size,0);
        assert.throws(() => gate.submitReview({accepted,consoleSha256:'4'.repeat(64)}),
            /CONSOLE_GATE_NOT_WAITING/);
        summary[name] = {activeTimers:timers.size,accepted};
    }
    for (const name of ['invalidSha','accessor','externalFailure','deadline']) {
        const {gate,timers} = setup(raw);
        const waiting = gate.waitForReview();
        assert.equal(timers.size,1);
        const error = {invalidSha:'CONSOLE_GATE_REVIEW_INVALID',accessor:'CONSOLE_GATE_REVIEW_INVALID',
            externalFailure:'SIGNED_CAPTURE_REJECTED',deadline:'CONSOLE_GATE_TIMEOUT'}[name];
        const expected = new RegExp(error);
        const rejected = assert.rejects(waiting,expected);
        if (name === 'invalidSha')
            assert.throws(() => gate.submitReview({accepted:true,consoleSha256:'x'}),expected);
        if (name === 'accessor') {
            let reads = 0;
            assert.throws(() => gate.submitReview({get accepted() {reads++;return true;},consoleSha256:'4'.repeat(64)}),expected);
            assert.equal(reads,0);
        }
        if (name === 'externalFailure') assert.equal(gate.fail(new Error(error)),true);
        if (name === 'deadline') [...timers.values()][0]();
        await rejected;
        assert.equal(gate.status().phase,'FENCED');
        assert.equal(gate.status().evidence,null);
        assert.equal(gate.fail(new Error('REPLAY')),false);
        assert.throws(() => gate.waitForReview(),/CONSOLE_GATE_CONSUMED/);
        const expectedTimers = expectLeakedTimer && ['invalidSha','accessor'].includes(name) ? 1 : 0;
        assert.equal(timers.size,expectedTimers);
        summary[name] = {activeTimers:timers.size,phase:gate.status().phase};
    }
    return summary;
}

async function main() {
    const [original, revised] = process.argv.slice(2).map(file=>fs.readFileSync(file));
    assert.equal(sha(original),'2662441faa41f4bc6af2f2bde2995c2316d3753c13bac64d6bb34f28ed1fa48e');
    console.log(JSON.stringify({originalSha256:sha(original),candidateSha256:sha(revised),
        original:await verify(original,true),candidate:await verify(revised,false),
        nativeExecutions:0,admissionRequested:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
