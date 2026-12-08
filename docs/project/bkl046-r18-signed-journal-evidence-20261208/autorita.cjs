"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const vm = require("node:vm");
const {spawnSync} = require("node:child_process");

const CODEC_SHA = "41b12ae96d94c8cbfd5cd8cdf090f2ddf1612e43e706ea609b38f9bc70ef059e";
const READER_SHA = "08e2a99bd02fa714674a2213be4d3c40a3c96926c6b942a572d399b7f5e9cd51";
const POLICY = "BKL046_R18_EVIDENCE_POLICY_V1";
const SCOPE = "R18_READ_ONLY_RESUME_RECOVERY";
const STAGE = "BKL046_R18_SIGNED_STAGE_V1";
const RETURN = "BKL046_R18_SIGNED_RETURN_V1";
const SHA256 = /^[a-f0-9]{64}$/;
const HEX128 = /^[a-f0-9]{32}$/;
const GUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const DECIMAL = /^[1-9][0-9]{0,19}$/;
const operationFields = ["bootId", "nonce", "operation", "planSha256", "reservation"];
const sha = value => crypto.createHash("sha256").update(value).digest("hex");

function demand(ok, reason) {
    if (!ok) throw Error("R18_EVIDENCE_" + reason);
}

function fromExact(file, expected) {
    const raw = fs.readFileSync(file);
    demand(sha(raw) === expected, "SOURCE_PIN");
    return raw.toString("utf8");
}

function primitives(path) {
    const code = fromExact(path, CODEC_SHA).split("const TRUST_PROTOCOL = ")[0];
    const compiled = new vm.Script(code + "\n({canonical,decode,fields,key,signed});");
    return compiled.runInNewContext({Buffer, require}, {timeout: 1000});
}

function matches(value, regex) {
    return typeof value === "string" && regex.test(value);
}

function isId(value) {
    return Array.isArray(value) && value.length === 2 &&
        matches(value[0], DECIMAL) && matches(value[1], HEX128) && value[1] !== "0".repeat(32);
}

function createVerifier(codecPath, policyBytes, authorityPin, expected) {
    const c = primitives(codecPath);
    demand(matches(authorityPin, SHA256) && sha(policyBytes) === authorityPin, "POLICY_PIN");
    const policy = c.decode(policyBytes);
    c.fields(policy, ["protocol", "scope", "stagePublic", "returnPublic"]);
    demand(policy.protocol === POLICY && policy.scope === SCOPE &&
        policy.stagePublic !== policy.returnPublic, "POLICY_SCOPE");
    const stageKey = c.key(policy.stagePublic);
    const returnKey = c.key(policy.returnPublic);
    c.fields(expected, operationFields);
    demand(matches(expected.reservation, GUID) && matches(expected.nonce, HEX128) &&
        matches(expected.planSha256, SHA256) && matches(expected.bootId, DECIMAL) &&
        matches(expected.operation, /^[A-Z0-9_-]{1,80}$/), "EXPECTED_SCOPE");
    const expectedBytes = c.canonical(expected);

    function checkScope(body, protocol, role, fields) {
        c.fields(body, ["protocol", "role", "scope", "context", ...fields]);
        demand(body.protocol === protocol && body.role === role && body.scope === SCOPE &&
            c.canonical(body.context) === expectedBytes, "ATTESTATION_SCOPE");
    }
    function checkFilePin(value) {
        c.fields(value, ["id", "sha256"]);
        demand(isId(value.id) && matches(value.sha256, SHA256), "FILE_PIN");
    }

    return function verify(stageBytes, returnBytes) {
        const stage = c.signed(stageBytes, stageKey);
        checkScope(stage, STAGE, "STAGE_AUTHORITY", ["directories", "stage", "intentId", "process"]);
        c.fields(stage.directories, ["journal", "authority"]);
        demand(isId(stage.directories.journal) && isId(stage.directories.authority) &&
            c.canonical(stage.directories.journal) !== c.canonical(stage.directories.authority),
            "DIRECTORY_IDENTITIES");
        checkFilePin(stage.stage);
        c.fields(stage.process, ["pid", "birth", "tid", "lock"]);
        demand(isId(stage.intentId) && isId(stage.process.lock) &&
            [stage.process.pid, stage.process.tid].every(x => Number.isInteger(x) && x > 0 && x <= 0xffffffff) &&
            matches(stage.process.birth, DECIMAL), "PROCESS_IDENTITIES");
        let returnSeal = null;
        if (returnBytes !== null) {
            const receipt = c.signed(returnBytes, returnKey);
            checkScope(receipt, RETURN, "RETURN_AUTHORITY", ["stageSha256", "seal"]);
            demand(receipt.stageSha256 === sha(stageBytes), "STAGE_LINK");
            checkFilePin(receipt.seal);
            returnSeal = receipt.seal;
        }
        // Only these verified fields are sent to the read-only NTFS classifier.
        return Object.freeze({directories: stage.directories, stage: stage.stage,
            intentId: stage.intentId,
            pin: {...stage.process, reservation: stage.context.reservation}, returnSeal});
    };
}

function recover(verify, stage, receipt, runtime, readerPath, journal, authority, observe) {
    const trusted = verify(stage, receipt);
    const reader = fromExact(readerPath, READER_SHA);
    observe?.();
    const run = spawnSync(runtime, ["-I", "-S", "-B", "-c", reader, journal, authority,
        JSON.stringify(trusted)], {encoding: "utf8", windowsHide: true, timeout: 10000, maxBuffer: 16384});
    if (run.error) throw run.error;
    demand(run.status === 0, "READER_EXIT");
    const outcome = JSON.parse(run.stdout);
    assert.deepEqual(Object.keys(outcome).sort(), ["holdReservation", "releaseAllowed", "resumeAllowed", "state"]);
    demand(outcome.holdReservation === true && outcome.releaseAllowed === false &&
        outcome.resumeAllowed === false && typeof outcome.state === "string", "READER_SCOPE");
    return outcome;
}

module.exports = {primitives, createVerifier, recover, sha, POLICY, SCOPE, STAGE, RETURN};
