"use strict";

const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

const manifestPin = "052d7a2a54a21192ad39914932580b22ee7863e4544b58707e3ee12a4fee548f";
const arms = ["original", "gradientOnly", "gradientAndSources"];
const schema = [
    ["ScaleFactors", "F64Vector", "positive"],
    ["Sigmas", "F64Vector", "nonnegative"],
    ["FWHMx", "F32Vector", "positive"],
    ["FWHMy", "F32Vector", "positive"],
    ["Counts", "I32Vector", "count"],
    ["NormalizationFactor", "Float64", "positive"],
    ["Version", "UInt32", "version"]
];
const geometry = { samples: 8376324, wcs: 1089 };
const settings = ["command", "narrowbandMode", "grayFilterName", "deviceQECurveName",
    "grayFilterTrCurve", "deviceQECurve"];

function need(condition, reason) {
    if (!condition) throw new Error(reason);
}

function sha(bytes) {
    return crypto.createHash("sha256").update(bytes).digest("hex");
}

function hasKeys(object, keys) {
    return object !== null && typeof object === "object" && !Array.isArray(object)
        && Object.keys(object).length === keys.length && keys.every(key => Object.hasOwn(object, key));
}

function decimal(value, constraint) {
    if (typeof value !== "number" || !Number.isFinite(value)) return false;
    if (constraint === "count") return Number.isInteger(value) && value > 0 && value <= 0x7fffffff;
    if (constraint === "version") return Number.isInteger(value) && value > 0 && value <= 0xffffffff;
    return constraint === "positive" ? value > 0 : value >= 0;
}

function readProperties(rows, readback) {
    need(Array.isArray(rows) && rows.length === schema.length, "SPFC_PROPERTIES_LENGTH");
    const values = {};
    for (const [index, [name, type, constraint]] of schema.entries()) {
        const row = rows[index];
        need(Array.isArray(row) && row.length === 3 && row[0] === "PCL:SPFC:" + name && row[1] === type,
            "SPFC_PROPERTY_IDENTITY");
        const value = row[2];
        const vector = type.endsWith("Vector");
        need(vector ? Array.isArray(value) && value.length === 1 : !Array.isArray(value), "SPFC_PROPERTY_SHAPE");
        const item = vector ? value[0] : value;
        need(decimal(item, constraint), "SPFC_PROPERTY_DOMAIN");
        values[name] = type === "F32Vector" && !readback ? Math.fround(item) : item;
        need(decimal(values[name], constraint) && (type !== "F32Vector" || Math.fround(values[name]) === values[name]),
            "SPFC_PROPERTY_PRECISION");
    }
    return values;
}

function checkObservation(row, expectedFitsPin) {
    need(hasKeys(row, ["observation", "fileSha256"]), "SPFC_OBSERVATION_SCHEMA");
    need(typeof row.fileSha256 === "string" && /^[0-9a-f]{64}$/.test(row.fileSha256), "SPFC_PRODUCT_PIN");
    const observation = row.observation;
    need(observation?.executeGlobal === true && observation.isValid === true, "SPFC_PROCESS_NOT_VALID");
    const format = observation.formatReadback;
    need(format?.field === "Orion" && format.inputFitsSha256 === expectedFitsPin
        && format.xisfSha256 === row.fileSha256 && format.pixelValuesEqual === true
        && format.samplesCompared === geometry.samples && format.wcsKeywordSamples === geometry.wcs
        && typeof format.wcsKeywordMaximumArcsec === "number" && Number.isFinite(format.wcsKeywordMaximumArcsec)
        && format.wcsKeywordMaximumArcsec >= 0 && format.wcsKeywordMaximumArcsec <= 1e-6,
        "SPFC_FULL_RASTER_BINDING");
    const endReadback = observation.xisfReadback?.endOrdinal;
    need([observation.startOrdinal, observation.endOrdinal, endReadback].every(Number.isSafeInteger)
        && observation.startOrdinal > 0 && observation.startOrdinal < observation.endOrdinal
        && observation.endOrdinal < endReadback, "SPFC_READBACK_ORDER");
    const config = observation.processSettings;
    need(hasKeys(config, settings) && config.command === "calibrate" && config.narrowbandMode === false
        && config.grayFilterName === "BKL046 DECam r DR1 Instrument Relative v1"
        && config.deviceQECurveName === "Ideal QE curve" && config.grayFilterTrCurve === "" && config.deviceQECurve === "",
        "SPFC_CONFIGURATION");
    const capture = readProperties(observation.properties, false);
    const stored = readProperties(observation.xisfReadback.properties, true);
    need(schema.every(([name]) => Object.is(capture[name], stored[name])), "SPFC_PROPERTY_READBACK_DIFFERS");
    return stored;
}

function verify(manifestBytes, observations) {
    need(sha(manifestBytes) === manifestPin, "SPFC_INPUT_MANIFEST_PIN");
    const manifest = JSON.parse(manifestBytes);
    need(hasKeys(observations, arms), "SPFC_ARM_SET");
    const processed = Object.fromEntries(arms.map(arm => {
        const input = arm === "original" ? manifest.original : manifest.variants[arm];
        return [arm, checkObservation(observations[arm], input.sha256)];
    }));
    need(new Set(arms.map(arm => observations[arm].fileSha256)).size === arms.length, "SPFC_REUSED_PRODUCT");
    const unitKeys = ["ScaleFactors", "NormalizationFactor", "Version"];
    need(arms.every(arm => unitKeys.every(key => Object.is(processed[arm][key], processed.original[key]))),
        "SPFC_SCALE_DIFFERS_BETWEEN_ARMS");
    return {
        sameDeclaredCalibrationScale: true, sourceManifestSha256: manifestPin,
        byArm: Object.fromEntries(arms.map(arm => [arm, {
            calibratedImageSha256: observations[arm].fileSha256,
            properties: processed[arm]
        }])),
        inputProvenanceAttested: false, nativeUnitsAttested: false, scientificClosure: false
    };
}

if (require.main === module) {
    const [archive, input, output] = process.argv.slice(2);
    need(archive && input && output, "EXPECTED_ARCHIVE_INPUT_OUTPUT");
    const manifest = path.join(archive, "BKL046-MARS-DECam-ingressi-differenziali-MGC-20261203", "manifest.json");
    const inputBytes = fs.readFileSync(input);
    need(inputBytes.length <= 1024 * 1024, "SPFC_OBSERVATION_SIZE");
    const result = verify(fs.readFileSync(manifest), JSON.parse(inputBytes));
    fs.writeFileSync(output, JSON.stringify(result, null, 2) + "\n", { flag: "wx" });
}

module.exports = { verify };
