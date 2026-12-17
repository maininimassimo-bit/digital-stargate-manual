const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const [adapterPath, evaluatorPath, root] = process.argv.slice(2);
const digest = value => crypto.createHash("sha256").update(value).digest("hex");
const adapter = fs.readFileSync(adapterPath, "utf8");
assert.equal(digest(adapter), "377f4be475da77010fe70d4ac3dce167b631653e8d9a474b1b1ca0037a6d1877");
const evaluator = fs.readFileSync(evaluatorPath, "utf8");

function run(fault) {
    let files = 0, closed = 0, images = 0, freed = 0;
    class Bytes {
        constructor(value) { this.raw = Buffer.from(value.buffer, value.byteOffset, value.byteLength); this.length = this.raw.length; }
        toHex() { return this.raw.toString("hex"); }
        utf8ToString() { return this.raw.toString("utf8"); }
        toFloat32Array() {
            return Float32Array.from({ length: this.length / 4 }, (_, i) => this.raw.readFloatLE(i * 4));
        }
    }
    class Hash {
        constructor(mode) { assert.equal(mode, 256); }
        initialize() { this.hash = crypto.createHash("sha256"); }
        update(value) { this.hash.update(value.raw); }
        finalize() { return { toHex: () => this.hash.digest("hex") }; }
    }
    class File {
        openForReading(name) {
            this.name = name;
            this.raw = fs.readFileSync(name);
            this.size = this.raw.length;
            this.position = 0;
            this.isOpen = true;
            ++files;
        }
        read(type, length) {
            assert.equal(type, 15);
            const plane = this.name.endsWith(".f32");
            const limited = plane && fault === "shortPlane" ? length - 1 : length;
            const data = Buffer.from(this.raw.subarray(0, limited));
            if ((plane && fault === "changedPlane") || (!plane && fault === "changedManifest")) data[0] ^= 1;
            this.position += limited;
            return new Bytes(data);
        }
        close() { this.isOpen = false; ++closed; }
    }
    class Image {
        constructor(data, width, height, count) {
            this.data = data; this.width = width; this.height = height;
            this.numberOfChannels = count; this.bitsPerSample = 32; this.isReal = true;
            ++images;
        }
        toFloat32Array(x0, y0, x1, y1, channel) {
            assert.deepEqual([x0, y0, x1, y1, channel], [0, 0, 64, 64, 0]);
            return fault === "shortImage" ? this.data.slice(0, 4095) : this.data;
        }
        free() {
            if (fault === "release") throw Error("MOCK_RELEASE");
            ++freed;
        }
    }
    const retained = { resources: [], failures: [] };
    const storage = {
        beginExclusive() { if (fault === "begin") throw Error("MOCK_BEGIN"); },
        resolveReadOnlyInput(name) { assert.equal(path.basename(name), name); return path.join(root, name); }
    };
    const context = vm.createContext({ ByteArray: Bytes, CryptographicHash: Hash, File, Image, retained, storage });
    vm.runInContext(adapter, context);
    vm.runInContext(evaluator, context);
    const execute = () => vm.runInContext("evaluateG191B2BAperture(createIgapsPjsrAdapter(storage, retained, 15))", context);
    let result = null;
    if (!fault) {
        result = execute();
        assert.equal(result.cases.length, 4);
        assert.equal(files, 13);
        assert.equal(images, 12);
        assert.ok(Math.abs(result.cases[0].ratioMinusOne) < .02);
        assert.ok(result.cases[1].ratioMinusOne < -.55);
    } else {
        const expected = {
            begin: /MOCK_BEGIN/, shortPlane: /INPUT_SHORT_OR_CHANGED/,
            changedPlane: /INPUT_HASH/, changedManifest: /INPUT_HASH/,
            shortImage: /G191_TILE_LENGTH/, release: /MOCK_RELEASE/,
        };
        assert.throws(execute, expected[fault]);
    }
    const retainedImages = fault === "release" ? 1 : 0;
    assert.equal(files, closed);
    assert.equal(images - freed, retainedImages);
    assert.equal(retained.resources.length, retainedImages);
    return { fault: fault || "none", files, images, retainedImages, result };
}

const variants = [null, "begin", "shortPlane", "changedPlane", "changedManifest", "shortImage", "release"];
console.log(JSON.stringify({ emulated: true, nativeExecuted: false, assays: variants.map(run) }));
