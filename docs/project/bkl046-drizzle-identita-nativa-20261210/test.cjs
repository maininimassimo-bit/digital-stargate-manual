'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');
const {bindOriginalInspection} = require('./original_window.cjs');

const foreign = value => vm.runInNewContext('(' + JSON.stringify(value) + ')');
const identity = {pid: 1234, creationFiletime: '134409960000000000', session: 2, thread: 5678, hwnd: 87654};
const context = {reservation: '649cace1-3343-4c89-8867-56af16c5a219',
    childPid: identity.pid, childCreationFiletime: identity.creationFiletime, helperPid: 4321,
    helperCreationFiletime: '134409960000000001', descriptorSha256: 'a'.repeat(64), bindingSha256: 'b'.repeat(64),
    generation: 'c'.repeat(64), helperReadySha256: 'd'.repeat(64), handoffSha256: 'e'.repeat(64)};
const ticket = {hwnd: String(identity.hwnd), identity, context, started: 1000, expires: 2000};
const report = {identity, context, app: 'process:C:/fixture.exe'};

async function main() {
    let sightings = 0;
    const inspect = bindOriginalInspection(request => {
        assert(Object.isFrozen(request) && Object.isFrozen(request.identity) && Object.isFrozen(request.context));
        assert.throws(() => {request.context.generation = 'f'.repeat(64);}, TypeError);
        sightings += 1;
        return foreign(report);
    }, 2);
    const expected = {...identity, hwnd: ticket.hwnd, context, app: report.app};
    assert.deepEqual(await inspect(foreign(ticket)), expected);
    assert.deepEqual(await inspect(ticket), expected);
    assert.equal(sightings, 2);
    assert.notEqual(Object.getPrototypeOf(foreign(report).identity), Object.prototype);
    const alteredIdentity = updates => ({...report, identity: {...identity, ...updates}});
    const alteredContext = updates => ({...report, context: {...context, ...updates}});
    let getterCalled = false;
    const accessor = {...identity};
    Object.defineProperty(accessor, 'thread', {enumerable: true, get() {getterCalled = true; return identity.thread;}});
    const rejected = [
        [alteredIdentity({thread: 6789}), /observed original window differs/],
        [alteredIdentity({hwnd: 56789}), /observed original window differs/],
        [alteredIdentity({session: 3}), /invalid native window identity/],
        [alteredIdentity({pid: 1235}), /invalid native reservation context/],
        [alteredIdentity({creationFiletime: '134409960000000005'}), /invalid native reservation context/],
        [alteredContext({reservation: '649cace1-3343-4c89-8867-56af16c5a220'}), /observed reservation differs/],
        [alteredContext({generation: 'f'.repeat(64)}), /observed reservation differs/],
        [alteredContext({handoffSha256: 'f'.repeat(64)}), /observed reservation differs/],
        [alteredContext({helperPid: identity.pid}), /invalid native reservation context/],
        [alteredContext({helperReadySha256: undefined}), /invalid native reservation context/],
        [{...report, identity: accessor}, /invalid native window identity fields/],
        [{...report, app: 'process:C:/fixture.exe\n'}, /invalid observed application/],
    ];
    for (const [result, reason] of rejected) {
        await assert.rejects(bindOriginalInspection(() => result, 2)(ticket), reason);
    }
    assert(!getterCalled);
    await assert.rejects(inspect({...ticket, hwnd: '12345'}), /signed HWND differs/);
    await assert.rejects(inspect({...ticket, identity: {...identity, session: 3}}), /invalid native window identity/);
    assert.equal(sightings, 2, 'invalid ticket reached independent inspector');
    console.log(JSON.stringify({crossRealmNativeRecordsAccepted: 2, alteredObservationsRejected: rejected.length,
        invalidTicketsRejectedBeforeInspector: 2, immutableCallbackScope: true, accessorNotEvaluated: true,
        admissionRequested: false, pixInsightStarted: false, scientificClosures: 0}));
}
main().catch(error => {console.error(error); process.exitCode = 1;});
