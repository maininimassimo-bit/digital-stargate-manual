/* Numeric check and custody handoff for a reviewed Orion callback. No automatic entry point. */
"use strict";

const units = "SIGNED_MODEL_IN_ENCODED_SAMPLE_UNITS";

function need(value, code) {
    if (!value) throw new Error(code);
}

function sameFile(wanted, actual) {
    return wanted && actual && wanted.objectId === actual.objectId &&
        wanted.sha256 === actual.sha256 && wanted.byteLength === actual.byteLength;
}

function applyCheckedOrion(scope, objects, ops) {
    need(scope.field === "Orion" && objects.dnPerEncodedUnit === 131072 && objects.dnAtEncodedZero === -1024 &&
        objects.modelUnits === units, "ZTF_APPLICATION_UNIT_OR_FIELD");
    const { baseline, model, working } = objects;
    need(baseline.objectId !== model.objectId && working.objectId !== baseline.objectId &&
        working.objectId !== model.objectId, "ZTF_APPLICATION_ALIAS");
    const width = objects.width, height = objects.height, count = width*height;
    need(Number.isSafeInteger(width) && width > 0 && Number.isSafeInteger(height) && height > 0 &&
        Number.isSafeInteger(count) && count <= 9461760, "ZTF_APPLICATION_GEOMETRY");
    for (const shape of [baseline, model, working])
        need(shape.width === width && shape.height === height, "ZTF_APPLICATION_GEOMETRY");

    function retain() {
        need(ops.assertCurrentAdmission(scope) === true &&
            sameFile(baseline, ops.heldBaseline(scope)) && sameFile(model, ops.heldModel(scope)) &&
            ops.assertOriginalLineage(scope, objects) === true, "ZTF_APPLICATION_CUSTODY");
    }

    // The pinned wrapper uses an upper median. All covered samples are used at this geometry.
    const expected = new Float32Array(count);
    const modelSamples = new Float64Array(count);
    let used = 0;
    retain();
    for (let y = 0; y < height; ++y) {
        const original = ops.readBaselineRow(y), target = ops.readWorkingRow(y);
        const gradient = ops.readModelRow(y), mask = ops.readCoverageRow(y);
        need([original,target,gradient,mask].every(row => row && row.length === width), "ZTF_APPLICATION_ROW_SIZE");
        for (let x = 0; x < width; ++x) {
            const value = original[x], g = gradient[x], covered = mask[x];
            need(Number.isFinite(g) && (covered === 0 || covered === 1), "ZTF_APPLICATION_MODEL_OR_MASK");
            need(Object.is(target[x], value), "ZTF_APPLICATION_COPY_DIFFERS");
            need(covered ? Number.isFinite(value) && value > 0 && value < 1 : Object.is(value, 0),
                "ZTF_APPLICATION_ZERO_SENTINEL");
            if (covered) modelSamples[used++] = g;
        }
    }
    need(used > 0 && used === objects.coveredPixels, "ZTF_APPLICATION_COVERAGE_COUNT");
    const ordered = modelSamples.subarray(0, used).sort();
    const median = ordered[Math.floor(used/2)];
    retain();

    for (let y = 0; y < height; ++y) {
        const original = ops.readBaselineRow(y), gradient = ops.readModelRow(y);
        for (let x = 0; x < width; ++x) {
            if (Object.is(original[x],0)) continue;
            const candidate = original[x]-gradient[x]+median;
            const rounded = Math.fround(candidate);
            need(Number.isFinite(candidate) && rounded > 0 && rounded < 1, "ZTF_APPLICATION_WOULD_CLIP");
            expected[y*width+x] = rounded;
        }
    }
    retain();

    const result = ops.applyOnlyToWorking(scope, working);
    need(Array.isArray(result) && result.length === 1 && result[0] === median, "ZTF_APPLICATION_MEDIAN_DIFFERS");
    retain();
    for (let y = 0; y < height; ++y) {
        const row = ops.readWorkingRow(y);
        need(row && row.length === width, "ZTF_APPLICATION_ROW_SIZE");
        for (let x = 0; x < width; ++x)
            need(Object.is(row[x], expected[y*width+x]), "ZTF_APPLICATION_PIXEL_DIFFERS");
    }
    need(ops.assertWorkingWcs(scope, working) === true, "ZTF_APPLICATION_WCS_DIFFERS");
    retain();
    const staged = ops.saveWorkingCandidate(scope, working);
    need(staged && staged.objectId === working.objectId && /^[a-f0-9]{64}$/.test(staged.sha256) &&
        Number.isSafeInteger(staged.byteLength) && staged.byteLength > 0, "ZTF_APPLICATION_STAGING");
    retain();
    need(ops.verifySavedWorking(scope, staged, expected) === true, "ZTF_APPLICATION_SAVED_READBACK");
    retain();
    const published = ops.publishWorking(scope, staged);
    need(sameFile(staged, published), "ZTF_APPLICATION_PUBLICATION");
    return {artifact:published, source:baseline, medianEncoded:median, comparedPixels:count, coveredPixels:used};
}

if (typeof module !== "undefined" && module.exports)
    module.exports = {applyCheckedOrion};