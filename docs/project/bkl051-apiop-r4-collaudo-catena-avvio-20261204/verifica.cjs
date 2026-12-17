'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const { EventEmitter } = require('node:events');
const fs = require('node:fs');
const { PassThrough, Writable } = require('node:stream');
const hostRoot = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const supplement = 'O:/dsg-shared-runtime-v3/calibration-pair-operation-design-20261115-r3/controller';
const ownerPin = '582b2ee102342daff70b32f2dcc082be2fbe8f71324d8fe3f3cd5cff0c1f66f1';
const adapterPin = '2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2';
const binderPin = 'd98d655ee940f163a03e45b417eff6449da60da7cc58027d41f3add8832a5d56';

function model(pid, onWrite = () => {}) {
    const child = new EventEmitter();
    child.pid = pid;
    child._handle = {};
    child.exitCode = null;
    child.signalCode = null;
    child.stdout = new PassThrough();
    child.stderr = new PassThrough();
    child.stdin = new Writable({
        write(bytes, _encoding, done) { onWrite(bytes); done(); },
        final(done) { done(); setImmediate(() => child.finish(0)); },
    });
    child.stdio = [child.stdin, child.stdout, child.stderr, new PassThrough()];
    for (const stream of child.stdio) stream._handle = {};
    child.finish = code => {
        if (child.exitCode !== null) return;
        child.exitCode = code;
        child._handle = null;
        child.stdout.end();
        child.stderr.end();
        child.emit('exit',code,null);
        child.emit('close',code,null);
    };
    return child;
}

function fixture(Owner, scenario) {
    const counters = { modeledGuardians:0, modeledParents:0, guardRequests:0, stateReads:0 };
    const allowed = new Set([
        supplement + '/coordinator-binding.cjs', supplement + '/coordinator-trust.json',
        ...['coordinator.py','original-parent-adapter.cjs','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md']
            .map(file => hostRoot + '/' + file),
    ]);
    const host = {
        fs: {readFileSync(file) {
            if (file.startsWith(hostRoot + '/state/')) counters.stateReads++;
            assert.ok(allowed.has(file), 'Scope restricted to the reviewed code and trust metadata');
            return fs.readFileSync(file);
        }},
        crypto,
        cp: {spawn() {
            counters.modeledGuardians++;
            if (scenario === 'invalid-guardian') {
                const child = new EventEmitter();
                setImmediate(() => {
                    child.emit('error', Error('MODELED_ASYNC_GUARDIAN_ERROR'));
                    child.emit('close', 7, null);
                });
                return child;
            }
            const child = model(991, () => { counters.guardRequests++; });
            setImmediate(() => child.stdout.write(JSON.stringify({
                status:scenario === 'busy' ? 'LEASE_BUSY' : 'LEASE_READY',
            })+'\n'));
            return child;
        }},
        require(name) {
            assert.ok(['node:path','node:vm'].includes(name),name);
            return require(name);
        },
    };
    const owner = new Owner(host,'a'.repeat(32));
    function parent() {
        counters.modeledParents++;
        if (scenario === 'invalid-parent') {
            const child = new EventEmitter();
            setImmediate(() => {
                child.emit('error', Error('MODELED_ASYNC_PARENT_ERROR'));
                child.emit('close',7,null);
            });
            return child;
        }
        const child = model(992);
        setImmediate(() => {
            if(scenario === 'invalid-fd3') child.stdio[3].end('993 134407791390663560\n');
            else child.finish(7);
        });
        return child;
    }
    function onCaptured(child) {
        assert.equal(owner.parent.child,child);
        if (scenario === 'parent-channel-construction') throw Error('MODELED_CHANNEL_CONSTRUCTION_FAILURE');
    }
    return {owner,parent,onCaptured,counters};
}

async function main(modulePath, out) {
    const digest = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
    assert.equal(digest(fs.readFileSync(modulePath)),ownerPin);
    assert.equal(digest(fs.readFileSync(hostRoot+'/original-parent-adapter.cjs')),adapterPin);
    assert.equal(digest(fs.readFileSync(supplement+'/coordinator-binding.cjs')),binderPin);
    const {OwnedCommonAdmission} = require(modulePath);
    const result = [];
    for (const [scenario, expected, parentCount] of [
        ['invalid-guardian','API_PROBE_COMMON_ORIGINAL_CHILD',0],
        ['busy','LEASE_NOT_READY',0],
        ['invalid-parent','API_PROBE_COMMON_ORIGINAL_CHILD',1],
        ['parent-channel-construction','MODELED_CHANNEL_CONSTRUCTION_FAILURE',1],
        ['invalid-fd3','ORIGINAL_IDENTITY_FRAME_INVALID',1],
    ]) {
        const f = fixture(OwnedCommonAdmission,scenario);
        await assert.rejects(() => f.owner.start('DSG_PARENT_IDENTITY_FD3_V2',f.parent,f.onCaptured),
                             error => error.message === expected);
        if(scenario === 'invalid-fd3') f.owner.parent.child.finish(7);
        const guardClose = await f.owner.guardian.closePromise;
        assert.equal(guardClose.code, scenario === 'invalid-guardian' ? 7 : 0);
        if(parentCount) assert.deepEqual(await f.owner.parent.closePromise,{code:7,signal:null});
        assert.equal(f.owner.firstError.message,expected);
        assert.equal(f.owner.failed,true);
        assert.equal(f.owner.reservation,null);
        assert.throws(() => f.owner.custody(),/ORIGINAL_ACTOR_OR_FAILED/);
        await assert.rejects(() => f.owner.release(),error => error === f.owner.firstError);
        await assert.rejects(() => f.owner.start('DSG_PARENT_IDENTITY_FD3_V2',f.parent,f.onCaptured),
                             /ORIGINAL_ACTOR_OR_FAILED/);
        assert.deepEqual(f.counters,{modeledGuardians:1,modeledParents:parentCount,guardRequests:0,stateReads:0});
        result.push({scenario,reason:expected,originalErrorRetained:true,guardCloseObserved:true,
                     parentCloseObserved:Boolean(parentCount),retryAndReleaseRefused:true,...f.counters});
    }
    fs.writeFileSync(out,JSON.stringify({schema:'BKL051_API_PROBE_R4_START_CHAIN_NEGATIVE_FIXTURE_V1',
        ownerPin,binderPin,adapterPin,cases:result,actualProcessStarts:0,canonicalR4StateReads:0,
        coordinatorAdmissionRequested:false,pixInsightStarted:false,scientificClosures:0},null,2)+'\n',{flag:'wx'});
}

main(...process.argv.slice(2)).catch(error => {
    console.error(error);
    process.exitCode = 1;
});
