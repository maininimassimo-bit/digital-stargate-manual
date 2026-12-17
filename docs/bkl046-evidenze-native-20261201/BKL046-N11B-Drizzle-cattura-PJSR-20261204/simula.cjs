"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const crypto = require("node:crypto");

const [root, scenario] = process.argv.slice(2);
const load = name => JSON.parse(fs.readFileSync(path.join(root, name), "utf8"));
const plan = load("plan.json");
const fixture = load("fixtures.json");
const windows = new Map();
let calls = 0;

function digest(file) {
    return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
}

class Rect {
    constructor(x, y, width, height) {
        this.coordinates = [x, y, width, height];
    }
}

function window(id, grid, width, height) {
    windows.set(id, {
        mainView: {image: {
            width, height, numberOfChannels: 1,
            getSamples(output, rect, channel) {
                assert.equal(channel, 0);
                assert.deepEqual(rect.coordinates, [0, 0, width, height]);
                assert.equal(output.length, width * height);
                output.set(grid);
            }
        }},
        forceClose() { windows.delete(id); }
    });
}

class DrizzleIntegration {
    static Kernel_Square = 1;
    static Abort = 1;

    executeGlobal() {
        const arm = plan.arms[calls];
        const expected = fixture[calls++];
        assert.deepEqual(JSON.parse(JSON.stringify(this.inputData)), [[true, arm.sidecar, ""]]);
        assert.equal(digest(arm.sidecar), arm.stagedSha256);
        assert.equal(digest(arm.inputImage), arm.row.sourceSha256);
        assert.equal(this.scale, 2);
        assert.equal(this.dropShrink, arm.row.pixfrac);
        assert.equal(this.originX, 0);
        assert.equal(this.originY, 0);
        assert.equal(this.enableRejection, true);
        assert.equal(this.kernelFunction, DrizzleIntegration.Kernel_Square);
        for (const option of ["enableCFA", "enableImageWeighting", "enableSurfaceSplines",
            "enableLocalDistortion", "enableLocalNormalization", "enableAdaptiveNormalization", "useROI",
            "useLUT", "truncateOnOutOfRange", "closePreviousImages"])
            assert.equal(this[option], false);

        const width = 66;
        const height = 66;
        const values = new Float32Array(width * height);
        const weights = new Float32Array(width * height);
        // Synthetic reference anchor at [32,33], independently fixed for the test images.
        for (const [i, [x, y]] of expected.pixels.entries()) {
            const index = (y + 6) * width + x + 5;
            values[index] = expected.values[i];
            weights[index] = expected.weights[i];
        }
        if (scenario === "badSample") {
            const [x, y] = expected.pixels[0];
            values[(y + 6) * width + x + 5] = 0;
        }
        if (scenario === "zeroWeights") weights.fill(0);
        this.integrationImageId = "image";
        this.weightImageId = scenario === "duplicateWindow" ? "image" : "weight";
        window("image", values, scenario === "badGeometry" ? 65 : width, height);
        if (scenario !== "missingWindow") window("weight", weights, width, height);
        return scenario !== "integrationFailed";
    }
}

const errors = {
    noReplicaFlag: "REPLICA_ONLY",
    invalidWitness: "WITNESS_SCOPE",
    wrongOrigin: "SAMPLE_RANGE",
    wrongBuild: "PLAN_SCOPE",
    foreignWindow: "FOREIGN_WINDOW",
    badGeometry: "WINDOW_GEOMETRY",
    duplicateWindow: "WINDOW_IDENTITIES",
    missingWindow: "WINDOWS_MISSING_OR_EXTRA",
    integrationFailed: "INTEGRATION_FAILED",
    zeroWeights: "SAMPLE_RANGE",
    receiptCollision: "RECEIPT_EXISTS"
};
const context = {
    DSGN11BOfflineReplica: scenario !== "noReplicaFlag",
    CoreApplication: {versionBuild: scenario === "wrongBuild" ? 1720 : 1719},
    File: {
        exists(file) { return fs.existsSync(file); },
        writeTextFile(file, data) {
            assert.equal(file, plan.output);
            fs.writeFileSync(file, data, {flag: "wx"});
        }
    },
    ImageWindow: {
        get windows() { return Array.from(windows.values()); },
        windowById(id) { return windows.get(id); }
    },
    Rect, DrizzleIntegration
};
if (scenario === "foreignWindow") windows.set("foreign", {});
let entry = fs.readFileSync(path.join(root, "entry.js"), "ascii");
if (scenario === "invalidWitness") entry = entry.replace('"addressing":"detector"', '"addressing":"reference"');
if (scenario === "wrongOrigin") entry = entry.replace('"outputCenterPixel":[32,33]', '"outputCenterPixel":[33,32]');
if (scenario === "receiptCollision") fs.writeFileSync(plan.output, "earlier", {flag: "wx"});
const run = () => vm.runInNewContext(entry, context, {timeout: 10000});
if (Object.hasOwn(errors, scenario)) {
    assert.throws(run, new RegExp(errors[scenario]));
    assert.equal(windows.size, scenario === "foreignWindow" ? 1 : 0);
    if (scenario === "receiptCollision") assert.equal(fs.readFileSync(plan.output, "ascii"), "earlier");
    else assert.equal(fs.existsSync(plan.output), false);
    if (["invalidWitness", "wrongBuild", "noReplicaFlag", "foreignWindow", "receiptCollision"].includes(scenario))
        assert.equal(calls, 0);
} else {
    run();
    assert.equal(calls, 32);
    assert.equal(windows.size, 0);
}
console.log(JSON.stringify({scenario, calls, remainingWindows: windows.size}));