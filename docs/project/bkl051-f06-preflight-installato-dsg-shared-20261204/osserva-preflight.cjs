"use strict";

const assert = require("node:assert/strict");
const cp = require("node:child_process");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const [stage, python, shellSession, count] = process.argv.slice(2);
const PYTHON = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d";
const NODE = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484";
const COORDINATOR = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335";
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");

function pinned(file, expected) {
    const candidate = path.join(stage, "launcher", file);
    const raw = fs.readFileSync(candidate);
    assert.equal(sha(raw), expected);
    return vm.compileFunction(raw.toString("utf8"), ["module", "exports", "require"], {filename:candidate});
}

function load(compile, imports) {
    const module = {exports:{}};
    compile(module, module.exports, id => {
        assert.ok(Object.hasOwn(imports, id), "UNEXPECTED_REQUIRE");
        return imports[id];
    });
    return module.exports;
}

const adapter = load(pinned("coordinator-binding.cjs",
    "23f252b442bb3b9ea5e05795b0f0bd8adedb1e083632b7cfbd6814d368dda625"), {"node:vm":vm});
assert.equal(adapter.verifyInstalled({fs,crypto}).size, 6);
const input = pinned("preflight-runtime.cjs",
    "88d40a163b7751141eff48f2c3dc8bccbe275ea2a7818b5519b1e3884e5b6c4e");
let facts = null;
const observedCp = {
    execFileSync(exe, args, settings) {
        assert.equal(exe, python);
        assert.deepEqual(args.slice(0,4), ["-I","-S","-B","-c"]);
        assert.equal(args.length, 8);
        assert.equal(args[5], "K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py");
        assert.equal(args[6], COORDINATOR);
        assert.equal(args[7], String(process.pid));
        assert.equal(settings.timeout, 15000);
        const data = cp.execFileSync(exe, args, settings);
        const value = JSON.parse(data);
        assert.deepEqual(Object.keys(value).sort(), ["parentPid","pixInsight","session","session0"]);
        assert.equal(value.parentPid, process.pid);
        facts = {parentMatched:true,session:value.session,session0:value.session0,pixInsight:value.pixInsight};
        return data;
    }
};
const {preflight} = load(input, {
    "node:child_process":observedCp, "node:fs":fs, "node:crypto":crypto,
    "./coordinator-binding.cjs":adapter
});

const attempts = [];
for (let index=0; index<Number(count); index++) {
    facts = null;
    let verdict = "PASS";
    try {
        preflight({python,pythonSha256:PYTHON,nodeSha256:NODE,window:{session:Number(shellSession)}});
    } catch (error) {
        if (error.message==="F06_RUN_PROCESS_INVENTORY") {
            verdict = "F06_RUN_PROCESS_INVENTORY";
        } else if (error.stderr) {
            const typed = String(error.stderr).match(/(PARENT_CHANGED|SESSION_ZERO_MISSING|DESKTOP_SESSION_CHANGED|INSUFFICIENT_PROCESS_COVERAGE|PROCESS_INVENTORIES_DIFFER|INVALID_WORKER_RESPONSE)/);
            verdict = typed ? typed[1] : "INVENTORY_SUBPROCESS_FAILED";
        } else {
            throw error;
        }
    }
    attempts.push({verdict,facts});
}
console.log(JSON.stringify({coordinatorPinnedFiles:6,runtimeSession:Number(shellSession),attempts}));
