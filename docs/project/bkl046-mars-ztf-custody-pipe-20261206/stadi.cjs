"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const candidate = require(path.resolve(process.argv[2]));

function exchange(method, args = []) {
    fs.writeSync(1, JSON.stringify({method, args}) + "\n");
    const bytes = [];
    const buffer = Buffer.alloc(1);
    while (true) {
        if (fs.readSync(0, buffer, 0, 1, null) !== 1 || bytes.length >= 16384)
            throw Error("Reply truncated or too large");
        if (buffer[0] === 10) break;
        bytes.push(buffer[0]);
    }
    const reply = JSON.parse(Buffer.from(bytes).toString("utf8"));
    return reply.result;
}

const scope = exchange("scope");
const ops = Object.fromEntries([
    "assertCurrentAdmission", "captureGaia", "runSpfc", "verifyIdentity", "tryMgc",
    "applyModelToCopy", "verifyOrionCustody", "verifyM20Diagnostic",
].map(name => [name, (...args) => exchange(name, args)]));
let outcome;
try {
    const run = candidate.buildStages(scope, ops);
    outcome = {accepted: run()};
    assert.throws(run, {message: "MARS_STAGE_REPLAY"});
} catch (error) {
    outcome = {rejected: error.message};
}
fs.writeSync(1, JSON.stringify({done: outcome}) + "\n");
