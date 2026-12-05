"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const vm = require("node:vm");

const [directory, scenario] = process.argv.slice(2);
const read = file => fs.readFileSync(path.join(directory, file));
const plan = JSON.parse(read("plan.json"));
const rows = JSON.parse(read("frames.json"));
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const windows = new Map();
let calls = 0;

class Rect {
    constructor(x, y, w, h) { this.bounds = [x, y, w, h]; }
}

function addWindow(id, row, field, size) {
    const grid = new Float32Array(size * size);
    let at = 0;
    for (const y of row.y)
        for (const x of row.x)
            grid[y * size + x] = row[field][at++];
    windows.set(id, {
        mainView: {image: {
            width: size, height: size, numberOfChannels: 1,
            getSamples(target, rect, channel) {
                assert.deepEqual(rect.bounds, [0, 0, size, size]);
                assert.equal(channel, 0);
                assert.equal(target.length, grid.length);
                target.set(grid);
            }
        }},
        forceClose() { windows.delete(id); }
    });
}

class DrizzleIntegration {
    static Kernel_Square = 1;
    static Abort = 1;

    executeGlobal() {
        const slot = calls++;
        const operation = plan.operations[slot];
        const row = rows[slot];
        assert.deepEqual(JSON.parse(JSON.stringify(this.inputData)), operation.inputs.map(name => [true,name,""]));
        for (const file of [...operation.inputs,...operation.images])
            assert.equal(sha(fs.readFileSync(file)), plan.assets[file]);
        assert.equal(this.scale, operation.scale);
        assert.equal(this.enableRejection, operation.rejection);
        assert.equal(this.dropShrink, .7);
        assert.equal(this.kernelFunction, DrizzleIntegration.Kernel_Square);
        assert.equal(this.originX, 0);
        assert.equal(this.originY, 0);
        for (const option of ["enableCFA","enableSurfaceSplines","enableLocalDistortion","enableLocalNormalization",
            "enableAdaptiveNormalization","enableImageWeighting","useROI","useLUT","truncateOnOutOfRange","closePreviousImages"])
            assert.equal(this[option], false);
        this.integrationImageId = "int";
        this.weightImageId = "weight";
        addWindow("int", row, "values", 33 * operation.scale);
        if (scenario !== "lastWindowMissing" || slot !== 7)
            addWindow("weight", row, "weights", 33 * operation.scale);
        return scenario !== "lastIntegrationFailed" || slot !== 7;
    }
}

const errors = {
    noReplicaFlag: "WITNESS_REPLICA_ONLY",
    oldBuild: "WITNESS_PLAN",
    existingReceipt: "WITNESS_RECEIPT_EXISTS",
    lastWindowMissing: "WITNESS_WINDOW_COUNT",
    lastIntegrationFailed: "WITNESS_INTEGRATION_FAILED"
};
const sandbox = {
    DSGN11BWitnessReplica: scenario !== "noReplicaFlag",
    CoreApplication: {versionBuild: scenario === "oldBuild" ? 1706 : 1719},
    Rect, DrizzleIntegration,
    ImageWindow: {
        get windows() { return Array.from(windows.values()); },
        windowById(id) { return windows.get(id); }
    },
    File: {
        exists(file) { return fs.existsSync(file); },
        writeTextFile(file, data) {
            assert.equal(file, plan.output);
            fs.writeFileSync(file, data, {flag:"wx"});
        }
    }
};
if (scenario === "existingReceipt") fs.writeFileSync(plan.output, "unchanged", {flag:"wx"});
const run = () => vm.runInNewContext(read("entry.js").toString("ascii"), sandbox, {timeout: 10000});
if (Object.hasOwn(errors, scenario)) {
    assert.throws(run, new RegExp(errors[scenario]));
    assert.equal(windows.size, 0);
    if (scenario === "existingReceipt") assert.equal(fs.readFileSync(plan.output, "utf8"), "unchanged");
    else assert.equal(fs.existsSync(plan.output), false);
    assert.equal(calls, scenario.startsWith("last") ? 8 : 0);
} else {
    run();
    assert.equal(calls, 8);
    assert.equal(windows.size, 0);
}
console.log(JSON.stringify({scenario, calls}));