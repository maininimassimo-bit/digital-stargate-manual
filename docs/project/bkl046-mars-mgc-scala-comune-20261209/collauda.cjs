"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { verify } = require("./verifica.cjs");

const [archive, output] = process.argv.slice(2);
const manifestBytes = fs.readFileSync(path.join(archive, "BKL046-MARS-DECam-ingressi-differenziali-MGC-20261203", "manifest.json"));
const manifest = JSON.parse(manifestBytes);
const arms = ["original", "gradientOnly", "gradientAndSources"];
const props = [
    ["PCL:SPFC:ScaleFactors", "F64Vector", [0.125]],
    ["PCL:SPFC:Sigmas", "F64Vector", [0.002]],
    ["PCL:SPFC:FWHMx", "F32Vector", [2.41]],
    ["PCL:SPFC:FWHMy", "F32Vector", [2.56]],
    ["PCL:SPFC:Counts", "I32Vector", [320]],
    ["PCL:SPFC:NormalizationFactor", "Float64", 0.75],
    ["PCL:SPFC:Version", "UInt32", 1]
];

const nominal = Object.fromEntries(arms.map((arm, i) => {
    const input = arm === "original" ? manifest.original : manifest.variants[arm];
    const pin = crypto.createHash("sha256").update("Synthetic pre-MGC product " + arm).digest("hex");
    const stored = structuredClone(props);
    for (const index of [2, 3]) stored[index][2][0] = Math.fround(stored[index][2][0]);
    return [arm, {
        fileSha256: pin,
        observation: {
            executeGlobal: true, isValid: true, startOrdinal: 10*i + 1, endOrdinal: 10*i + 2,
            processSettings: { command: "calibrate", narrowbandMode: false,
                grayFilterName: "BKL046 DECam r DR1 Instrument Relative v1", deviceQECurveName: "Ideal QE curve",
                grayFilterTrCurve: "", deviceQECurve: "" },
            formatReadback: { field: "Orion", inputFitsSha256: input.sha256, xisfSha256: pin, pixelValuesEqual: true,
                samplesCompared: 8376324, wcsKeywordSamples: 1089, wcsKeywordMaximumArcsec: 0 },
            properties: structuredClone(props),
            xisfReadback: { endOrdinal: 10*i + 3, properties: stored }
        }
    }];
}));

function revise(value, index, changed) {
    value.gradientOnly.observation.properties[index][2] = structuredClone(changed);
    value.gradientOnly.observation.xisfReadback.properties[index][2] = structuredClone(changed);
}

const differentCount = structuredClone(nominal);
revise(differentCount, 4, [300]);
for (const fixture of [nominal, differentCount]) {
    const result = verify(manifestBytes, fixture);
    assert.equal(result.sameDeclaredCalibrationScale, true);
    assert.equal(result.nativeUnitsAttested, false);
    assert.equal(result.inputProvenanceAttested, false);
    assert.equal(result.scientificClosure, false);
}

const alterations = [
    ["absentArm", "SPFC_ARM_SET", x => delete x.gradientOnly],
    ["wrongFits", "SPFC_FULL_RASTER_BINDING", x => x.gradientOnly.observation.formatReadback.inputFitsSha256 = manifest.original.sha256],
    ["wrongProductPin", "SPFC_FULL_RASTER_BINDING", x => x.gradientOnly.fileSha256 = "0".repeat(64)],
    ["shortRaster", "SPFC_FULL_RASTER_BINDING", x => x.gradientOnly.observation.formatReadback.samplesCompared -= 1],
    ["shiftedWcs", "SPFC_FULL_RASTER_BINDING", x => x.gradientOnly.observation.formatReadback.wcsKeywordMaximumArcsec = 0.001],
    ["pixelsChanged", "SPFC_FULL_RASTER_BINDING", x => x.gradientOnly.observation.formatReadback.pixelValuesEqual = false],
    ["outOfOrder", "SPFC_READBACK_ORDER", x => x.gradientOnly.observation.xisfReadback.endOrdinal = 1],
    ["alternateFilter", "SPFC_CONFIGURATION", x => x.gradientOnly.observation.processSettings.grayFilterName = "L-Pro"],
    ["readbackScaleDisagrees", "SPFC_PROPERTY_READBACK_DIFFERS",
        x => x.gradientOnly.observation.xisfReadback.properties[0][2] = [0.25]],
    ["readbackFloat32Overflow", "SPFC_PROPERTY_PRECISION", x => revise(x, 2, [1e40])],
    ["changedScaleOnBothReceipts", "SPFC_SCALE_DIFFERS_BETWEEN_ARMS", x => revise(x, 0, [0.25])],
    ["changedNormalization", "SPFC_SCALE_DIFFERS_BETWEEN_ARMS", x => revise(x, 5, 0.8)],
    ["changedCalibrationVersion", "SPFC_SCALE_DIFFERS_BETWEEN_ARMS", x => revise(x, 6, 2)],
    ["reusedFile", "SPFC_REUSED_PRODUCT", x => {
        x.gradientOnly.fileSha256 = x.original.fileSha256;
        x.gradientOnly.observation.formatReadback.xisfSha256 = x.original.fileSha256;
    }]
];
const rejected = {};
for (const [label, expected, mutate] of alterations) {
    const altered = structuredClone(nominal);
    mutate(altered);
    assert.throws(() => verify(manifestBytes, altered), { message: expected });
    rejected[label] = expected;
}
assert.throws(() => verify(Buffer.concat([manifestBytes, Buffer.from(" ")]), nominal), { message: "SPFC_INPUT_MANIFEST_PIN" });
rejected.alteredManifest = "SPFC_INPUT_MANIFEST_PIN";
fs.writeFileSync(output, JSON.stringify({
    accepted: ["sameDeclaredScale", "sameScaleDifferentStarCounts"], rejected,
    nativeExecutions: 0, admissionRequested: false, scientificClosure: false,
    producerType: "synthetic observation schema"
}, null, 2) + "\n", { flag: "wx" });
