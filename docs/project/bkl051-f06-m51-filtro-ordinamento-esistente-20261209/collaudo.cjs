'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const [root] = process.argv.slice(2);
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function pinned(file, expected) {
    const raw = fs.readFileSync(file);
    assert.equal(sha(raw), expected, file);
    return raw;
}
const nativePins = {
    'native_dark_statistics.js': '0603e624bac28deb5b597bda01ebb5d37d2ccb001d575dc4dec4dfc62a433357',
    'native_calibration_pair_statistics.jsh': '137b63c99242010e7f4eb02d64e94a111484f1f3fdd48396d18a9f67ec628bf2',
    'native_calibration_uint16_frame.jsh': 'd1d6a8e4560f3e62dca48621014ed8df58c3c411c3dd50f291d0dcabf4ee84a6',
    'native_calibration_pair_adapter.jsh': '1bf00a42b7de8bcdc73870356c019b492ab0d27dfa0357676642ce5af4be4c6f',
    'native_dark_image_io.jsh': 'cba6f7b6631273db160663e11c73fa8cd07f17e62882912f401aa5b46541a3ad',
};
const code = Object.entries(nativePins).map(([leaf, pin]) => pinned(path.join(root, 'native', leaf), pin).toString('utf8'));
const { DSGCalibrationUInt16Frame, DSGCalibrationPairNativeAdapter, DSGDarkImageIO } = vm.compileFunction(
    code.join('\n') + '\nreturn { DSGCalibrationUInt16Frame, DSGCalibrationPairNativeAdapter, DSGDarkImageIO };', [])();
const ordered = JSON.parse(pinned(path.join(__dirname, '..', 'BKL051-F06-M51-Oracolo-Ordinato-20261209', 'riscontro.json'),
    '456d2c7dc6a59b9a8b7cb418b69f9a289d0c1d733d19b4c3b2cfac369fcb7bd1'));
const reference = JSON.parse(pinned(path.join(__dirname, '..', 'BKL051-F06-M51-Oracolo-Intero-20261209', 'riscontro.json'),
    'bb0cdf2155e0965fa83c8fe8c36f7fda0c2fbe487d2b24a13a956cf8137d650d'));
const facts = leaf => JSON.parse(pinned(path.join(root, 'material', leaf), reference.sourcePins[leaf]));
const custody = new Map(facts('custody.json').copies.map(row => [row.inputRef, row]));
const envelope = new Map(facts('calibration-envelope.json').rows.map(row => [row.inputRef, row.envelope]));
const [width, height] = ordered.geometry;
const regions = reference.pairs[0].regions.slice(1).map(row => row.region);
const guard = () => {};

function frame(ref, expectedPayload) {
    const stored = custody.get(ref), header = envelope.get(ref);
    assert.equal(path.normalize(path.dirname(stored.path)).toLowerCase(), path.normalize(path.join(root, 'inputs')).toLowerCase());
    const raw = pinned(stored.path, stored.sha256);
    assert.equal(raw.length, stored.byteLength);
    assert.equal(sha(raw.subarray(0, header.headerByteLength)), header.headerSha256);
    assert.equal(sha(raw.subarray(header.attachmentOffset)), expectedPayload);
    const values = new Float64Array(width * height);
    for (let i = 0; i < values.length; i++) values[i] = raw.readUInt16LE(header.attachmentOffset + 2 * i) / 65535;
    return { source: { inputRef: ref, path: stored.path, sha256: stored.sha256 }, raw, values };
}

function permute(values) {
    const result = values.slice();
    for (let x = 0; x < 256; x++) {
        result[x] = values[width + x];
        result[width + x] = values[x];
    }
    return result;
}

function readSimulated(frame, values, payloadSha, shouldPass) {
    let rows = 0;
    const receipts = [], owned = [];
    const history = { toSource: () => '[]' };
    const view = { mainView: { initialProcessing: history, processing: history, historyIndex: 0,
        image: { width, height, numberOfNominalChannels: 1, numberOfChannels: 1, isComplex: false,
            getSamples(row, rect, channel) {
                assert.deepEqual([rect.x0, rect.x1, rect.y0, rect.y1, channel], [0, width, rows, rows + 1, 0]);
                row.set(values.subarray(rows * width, (rows + 1) * width));
                rows++;
            } } }, forceClose() {} };
    class Hash {
        static SHA256 = 256;
        hash(bytes) { return { toHex: () => sha(bytes) }; }
    }
    const host = { File: { readFile: leaf => { assert.equal(leaf, frame.source.path); return frame.raw; } },
        ImageWindow: { open: () => [view] }, CryptographicHash: Hash,
        Rect: function Rect(x0, y0, x1, y1) { Object.assign(this, { x0, y0, x1, y1 }); },
        checkCalibrationUInt16Frame: (samples, w, h, geometry, expected, check) =>
            DSGCalibrationUInt16Frame(samples, w, h, geometry, expected, sha, check) };
    const io = new DSGDarkImageIO(host, guard, event => (receipts.push(event), true), owned);
    const read = () => io.readCalibrationFrame(frame.source, width, height, regions, payloadSha);
    if (shouldPass) {
        assert.equal(read().length, width * height);
        assert.equal(receipts.length, 1);
        assert.equal(receipts[0].kind, 'CALIBRATION_XISF_INPUT_READ');
        assert.equal(receipts[0].calibrationMapping.payloadSha256, payloadSha);
        assert.equal(owned.length, 0);
    } else {
        assert.throws(read, { message: 'CALIBRATION_FRAME_PAYLOAD_DIGEST' });
        assert.equal(receipts.length, 0);
        assert.deepEqual(owned, [view]);
    }
    assert.equal(rows, height);
}

let nominal = 0, rejected = 0, pairChecks = 0;
for (const pair of ordered.pairs) {
    const pins = [pair.orderedSha256.left, pair.orderedSha256.right];
    const frames = pair.inputRefs.map((ref, i) => frame(ref, pins[i]));
    const original = frames.map(item => item.values);
    const permuted = original.map(permute);
    for (let i = 0; i < frames.length; ++i) {
        readSimulated(frames[i], original[i], pins[i], true);
        readSimulated(frames[i], permuted[i], pins[i], false);
        nominal++;
        rejected++;
    }
    const adapt = (left, right) => DSGCalibrationPairNativeAdapter(left, right, width, height, regions, ...pins, sha, guard);
    assert.equal(adapt(...original).statistics.regions.length, 10);
    assert.throws(() => adapt(...permuted), { message: 'CALIBRATION_FRAME_PAYLOAD_DIGEST' });
    assert.throws(() => adapt(original[0], permuted[1]), { message: 'CALIBRATION_FRAME_PAYLOAD_DIGEST' });
    pairChecks++;
}
console.log(JSON.stringify({ schema: 'DSG_F06_EXISTING_ORDER_GUARD_OFFLINE_V1', nativePins,
    nominalInputsRetained: nominal, permutedInputsRejectedBeforeRetention: rejected, nominalPairsAccepted: pairChecks,
    jointlyPermutedPairsRejected: pairChecks, rightOnlyPermutedPairsRejected: pairChecks,
    simulatedImageWindowAndHash: true, plansChanged: false, nativeTrial: false, admissionRequested: false }));
