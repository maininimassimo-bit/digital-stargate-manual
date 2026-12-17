'use strict';
const assert = require('node:assert/strict');

const hex = /^[a-f0-9]{64}$/;
const uuid = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const filetime = /^[1-9][0-9]{14,19}$/;
const uint32 = value => Number.isInteger(value) && value > 0 && value <= 0xffffffff;
const hashes = ['descriptorSha256', 'bindingSha256', 'generation', 'helperReadySha256', 'handoffSha256'];

function dataRecord(value, fields, label) {
    assert(value !== null && typeof value === 'object' && !Array.isArray(value), label);
    const descriptors = Object.getOwnPropertyDescriptors(value);
    assert.equal(Reflect.ownKeys(descriptors).length, fields.length, label);
    return Object.fromEntries(fields.map(key => {
        assert(Object.hasOwn(descriptors, key) && Object.hasOwn(descriptors[key], 'value') &&
            descriptors[key].enumerable, label);
        return [key, descriptors[key].value];
    }));
}

function windowIdentity(value, session) {
    const window = dataRecord(value, ['pid', 'creationFiletime', 'session', 'thread', 'hwnd'],
        'invalid native window identity fields');
    assert(uint32(window.pid) && uint32(window.thread) && uint32(session) && window.session === session &&
        typeof window.creationFiletime === 'string' && filetime.test(window.creationFiletime) &&
        Number.isSafeInteger(window.hwnd) && window.hwnd > 0, 'invalid native window identity');
    return window;
}

function reservationContext(value, original) {
    const context = dataRecord(value, ['reservation', 'childPid', 'childCreationFiletime',
        'helperPid', 'helperCreationFiletime', ...hashes], 'invalid native reservation fields');
    assert(typeof context.reservation === 'string' && uuid.test(context.reservation) &&
        context.childPid === original.pid && context.childCreationFiletime === original.creationFiletime &&
        uint32(context.helperPid) && context.helperPid !== original.pid &&
        typeof context.helperCreationFiletime === 'string' && filetime.test(context.helperCreationFiletime) &&
        hashes.every(key => typeof context[key] === 'string' && hex.test(context[key])),
    'invalid native reservation context');
    return context;
}

function bindOriginalInspection(inspectOriginal, session) {
    assert.equal(typeof inspectOriginal, 'function');
    assert(uint32(session), 'invalid signed Windows session');
    return async function inspectBoundOriginal(ticket) {
        const request = dataRecord(ticket, ['hwnd', 'identity', 'context', 'started', 'expires'],
            'invalid signed console request fields');
        const expected = Object.freeze(windowIdentity(request.identity, session));
        const scope = Object.freeze(reservationContext(request.context, expected));
        assert.equal(request.hwnd, String(expected.hwnd), 'signed HWND differs from signed identity');
        const observationRequest = Object.freeze({...request, identity: expected, context: scope});
        const record = dataRecord(await inspectOriginal(observationRequest), ['identity', 'context', 'app'],
            'invalid independent window observation');
        const observed = windowIdentity(record.identity, session);
        const context = reservationContext(record.context, observed);
        assert.deepEqual(observed, expected, 'observed original window differs from signed identity');
        assert.deepEqual(context, scope, 'observed reservation differs from signed context');
        assert(typeof record.app === 'string' && record.app.length > 0 && record.app.length <= 512 &&
            record.app === record.app.trim() && !/[\u0000-\u001f]/.test(record.app), 'invalid observed application');
        return {...observed, hwnd: String(observed.hwnd), context, app: record.app};
    };
}

module.exports = {bindOriginalInspection};
