"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const [root, scenario] = process.argv.slice(2);
const load = name => JSON.parse(fs.readFileSync(path.join(root, name), "utf8"));
const plan = load("plan.json");
const fixture = load("fixtures.json");
const windows = new Map();
const width = 33;
const height = 33;
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
let calls = 0;
let code = fs.readFileSync(path.join(root, "entry.js"), "ascii");
const expect = {
    noReplicaFlag: "REPLICA_ONLY",
    outsideSample: "GRID_ADDRESS",
    wrongOrigin: "SAMPLE_RANGE",
    wrongSize: "WINDOW_GEOMETRY",
    foreignWindow: "FOREIGN_WINDOW",
    sourceEdited: "ASSET_PIN",
    sidecarEdited: "ASSET_PIN",
    sidecarEditedDuring: "ASSET_PIN",
    receiptCollision: "RECEIPT_EXISTS"
};

function substitute(before, after) {
    assert.equal(code.split(before).length, 2);
    code = code.replace(before, after);
}

let mutatedFile;
let originalBytes;
function alter(file) {
    mutatedFile = file;
    originalBytes = fs.readFileSync(file);
    fs.appendFileSync(file, " ");
}

class Rect {
    constructor(x, y, w, h) {
        this.coordinates = [x, y, w, h];
    }
}

function window(id, grid, actualWidth) {
    windows.set(id, {
        mainView: {image: {
            width: actualWidth, height, numberOfChannels: 1,
            getSamples(output, rect, channel) {
                assert.equal(channel, 0);
                assert.deepEqual(rect.coordinates, [0, 0, width, height]);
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
        assert.equal(sha(fs.readFileSync(arm.sidecar)), plan.assets[arm.sidecar]);
        assert.equal(sha(fs.readFileSync(arm.source)), arm.row.sourceSha256);
        assert.equal(this.scale, 1);
        assert.equal(this.dropShrink, .7);
        assert.equal(this.enableRejection, true);
        assert.equal(this.kernelFunction, DrizzleIntegration.Kernel_Square);
        const values = new Float32Array(width * height);
        const weights = new Float32Array(width * height);
        for (const [i, [x, y]] of expected.pixels.entries()) {
            const index = (y - 12) * width + x - 11;
            assert.ok(index >= 0 && index < values.length);
            values[index] = expected.values[i];
            weights[index] = expected.weights[i];
        }
        this.integrationImageId = "image";
        this.weightImageId = "weight";
        window("image", values, scenario === "wrongSize" ? 32 : 33);
        window("weight", weights, 33);
        if (scenario === "sidecarEditedDuring" && calls === 8)
            alter(arm.sidecar);
        return true;
    }
}

class CryptographicHash {
    static SHA256 = 1;
    constructor(kind) { assert.equal(kind, 1); }
    hash(bytes) { return {toHex: () => sha(bytes)}; }
}

const context = {
    DSGOrionOfflineReplica: scenario !== "noReplicaFlag",
    CoreApplication: {versionBuild: 1719},
    CryptographicHash, Rect, DrizzleIntegration,
    File: {
        exists(file) { return fs.existsSync(file); },
        readFile(file) { return fs.readFileSync(file); },
        writeTextFile(file, data) {
            assert.equal(file, plan.output);
            fs.writeFileSync(file, data, {flag: "wx"});
        }
    },
    ImageWindow: {
        get windows() { return Array.from(windows.values()); },
        windowById(id) { return windows.get(id); }
    }
};

try {
    if (scenario === "foreignWindow") windows.set("foreign", {});
    if (scenario === "wrongOrigin")
        substitute('"outputCenterPixel": [\n      16,\n      15', '"outputCenterPixel": [\n      15,\n      16');
    if (scenario === "outsideSample") {
        let landed = false;
        code = code.replace(/("pixels": \[\s*\[\s*)\d+,\s*\d+/, (all, prefix) => {
            landed = true;
            return prefix + "1, 1";
        });
        assert.ok(landed);
    }
    if (scenario === "sourceEdited" || scenario === "sidecarEdited")
        alter(plan.arms[0][scenario === "sourceEdited" ? "source" : "sidecar"]);
    if (scenario === "receiptCollision") fs.writeFileSync(plan.output, "earlier", {flag:"wx"});
    const execute = () => vm.runInNewContext(code, context, {timeout: 10000});
    if (Object.hasOwn(expect, scenario)) {
        assert.throws(execute, new RegExp(expect[scenario]));
        if (scenario === "receiptCollision") {
            assert.equal(fs.readFileSync(plan.output, "utf8"), "earlier");
            fs.rmSync(plan.output);
        }
        assert.equal(fs.existsSync(plan.output), false);
    } else {
        execute();
        assert.equal(calls, 8);
        assert.ok(fs.existsSync(plan.output));
    }
    assert.equal(windows.size, scenario === "foreignWindow" ? 1 : 0);
    console.log(JSON.stringify({scenario,integrations:calls,remainingWindows:windows.size}));
} finally {
    if (mutatedFile) fs.writeFileSync(mutatedFile, originalBytes);
}
