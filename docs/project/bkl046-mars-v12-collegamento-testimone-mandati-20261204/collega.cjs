'use strict';

const assert = require('node:assert/strict');

function createBridge(authorization) {
    const { bytes, hash, verify } = authorization;
    const guarded = new WeakMap();

    function identical(a, b) {
        return bytes(a).equals(bytes(b));
    }

    function prepare(packets, observedWindow, nowMs, attemptId) {
        assert(typeof attemptId === 'string' && /^[a-f0-9]{32}$/.test(attemptId), 'ATTEMPT_ID');
        const ok = verify({ ...packets, mode: 'CLOSE', nowMs });
        const subject = JSON.parse(packets.subjectRaw);
        assert(identical(observedWindow, subject.window), 'OBSERVED_ORIGINAL_WINDOW');
        const binding = {
            host: subject.host,
            reservation: subject.reservation,
            operation: subject.operation,
            subjectSha256: ok.subjectSha256,
            window: subject.window
        };
        const attemptRaw = bytes({ schema: 'BKL046_MARS_V12_CLOSE_ATTEMPT_V1', ...binding, attemptId });
        const token = Object.freeze({});
        guarded.set(token, {
            binding,
            attemptSha256: hash(attemptRaw),
            closeGrantSha256: ok.grantSha256,
            closeExpiresMs: ok.expires,
            used: false
        });
        return { token, attemptRaw, closeGrantSha256: ok.grantSha256, closeExpiresMs: ok.expires };
    }

    function complete(token, heldAttemptRaw, primitiveReceipt) {
        const state = guarded.get(token);
        assert(state && !state.used, 'UNCERTAIN_OR_REUSED_CLOSE_CONTEXT');
        state.used = true;
        assert(Buffer.isBuffer(heldAttemptRaw) && hash(heldAttemptRaw) === state.attemptSha256,
            'DURABLE_ATTEMPT_BYTES_CHANGED');
        const identity = state.binding.window;
        assert(identical(primitiveReceipt, {
            pid: identity.pid,
            creationFiletime: identity.creationFiletime,
            window: identity.hwnd,
            exitCode: 0,
            sameProcessHandle: true,
            closeRequests: 1,
            reservationReleased: false
        }), 'CLOSE_PRIMITIVE_RECEIPT');
        const exitRaw = bytes({
            schema: 'BKL046_MARS_V12_SAME_HANDLE_EXIT_V1',
            ...state.binding,
            attemptSha256: state.attemptSha256,
            sameProcessHandle: true,
            closeRequests: 1,
            exitCode: 0
        });
        return { exitRaw, sameHandleExitSha256: hash(exitRaw) };
    }

    return Object.freeze({ prepare, complete });
}

module.exports = { createBridge };