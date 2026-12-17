"use strict";

const {isProxy} = require("node:util").types;

// A passive handoff. The authenticated reviewer and console capture belong to the caller.
function makeConsoleGate(timeoutMs = 60000) {
    if (!Number.isSafeInteger(timeoutMs) || timeoutMs <= 0 || timeoutMs > 60000)
        throw Error("CONSOLE_GATE_TIMEOUT_CONFIG");

    let phase = "NOT_REQUESTED";
    let resolveReview, rejectReview, timer, deadline;
    let evidence = null;

    function waitForReview() {
        if (phase !== "NOT_REQUESTED")
            throw Error("CONSOLE_GATE_CONSUMED");
        deadline = process.hrtime.bigint() + BigInt(timeoutMs) * 1000000n;
        phase = "WAITING_OPERATOR";
        return new Promise((resolve, reject) => {
            resolveReview = resolve;
            rejectReview = reject;
            timer = setTimeout(() => fail(Error("CONSOLE_GATE_TIMEOUT")), timeoutMs);
        });
    }

    function fail(error) {
        if (phase !== "WAITING_OPERATOR") return false;
        clearTimeout(timer);
        phase = "FENCED";
        const reject = rejectReview;
        resolveReview = rejectReview = null;
        reject(error);
        return true;
    }

    function ensureWithinDeadline() {
        if (process.hrtime.bigint() >= deadline)
            throw Error("CONSOLE_GATE_TIMEOUT");
    }

    function snapshotReview(review) {
        if (review === null || typeof review !== "object" || isProxy(review) || Array.isArray(review))
            throw Error("CONSOLE_GATE_REVIEW_INVALID");
        const descriptors = Object.getOwnPropertyDescriptors(review);
        const keys = Reflect.ownKeys(descriptors);
        if (keys.length !== 2 || !keys.includes("accepted") || !keys.includes("consoleSha256"))
            throw Error("CONSOLE_GATE_REVIEW_INVALID");
        const {accepted: a, consoleSha256: s} = descriptors;
        if (!Object.hasOwn(a, "value") || !Object.hasOwn(s, "value") || !a.enumerable || !s.enumerable ||
            typeof a.value !== "boolean" || typeof s.value !== "string" || !/^[a-f0-9]{64}$/.test(s.value))
            throw Error("CONSOLE_GATE_REVIEW_INVALID");
        return Object.freeze({accepted: a.value, consoleSha256: s.value});
    }

    function submitReview(review) {
        if (phase !== "WAITING_OPERATOR") throw Error("CONSOLE_GATE_NOT_WAITING");
        let snapshot;
        try {
            ensureWithinDeadline();
            snapshot = snapshotReview(review);
            ensureWithinDeadline();
        } catch (error) {
            fail(error);
            throw error;
        }
        evidence = snapshot;
        phase = snapshot.accepted ? "ACCEPTED_BY_EXTERNAL_OPERATOR" : "REJECTED_BY_EXTERNAL_OPERATOR";
        clearTimeout(timer);
        const resolve = resolveReview;
        resolveReview = rejectReview = null;
        resolve(snapshot.accepted);
    }

    function status() {
        return {phase, evidence: evidence === null ? null : {...evidence},
            consoleInspectionAuthenticated: false, scientificAcceptance: false};
    }
    return Object.freeze({waitForReview, submitReview, fail, status});
}

module.exports = {makeConsoleGate};