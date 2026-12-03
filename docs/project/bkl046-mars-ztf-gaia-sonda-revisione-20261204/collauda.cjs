"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const { captureMARSLocalGaia } = require("./sonda-gaia.js");

const bytes = fs.readFileSync(process.argv[2]);
const sha256 = value => crypto.createHash("sha256").update(value).digest("hex");
const planPin = "16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740";
assert.equal(sha256(bytes), planPin);
const plan = JSON.parse(bytes);
const paths = [1, 2, 3, 4].map(i => "U:/fixture/gdr3sp-1.0.0-s-0" + i + ".xpsd");
const footprint = plan.offlineSearchFootprints;
const cones = footprint.Orion.cones.concat(footprint.M20.cones);

function exercise(scenario) {
    const calls = [];
    const fixture = class Gaia {
        executeGlobal() {
            assert.equal(this.dataRelease, 4);
            calls.push(this.command);
            if (this.command === "get-info") {
                this.isValid = scenario !== "invalid";
                this.databaseHasMeanSpectrumData = scenario !== "noData";
                this.databaseFilePaths = [...paths].reverse();
                if (scenario === "otherPath" || (scenario === "changedAfter" && calls.length === 19))
                    this.databaseFilePaths[0] = paths[3].replace("/fixture/", "/other/");
                this.databaseSpectrumStart = 336;
                this.databaseSpectrumStep = 2;
                this.databaseSpectrumCount = scenario === "wrongGrid" ? 344 : 343;
                return true;
            }
            const cone = cones[calls.length - 2];
            assert.equal(this.command, "search");
            assert.equal(this.centerRA, cone.centerRA);
            assert.equal(this.centerDec, cone.centerDec);
            assert.equal(this.radius, cone.radiusDeg);
            assert.equal(this.magnitudeHigh, 19.5);
            assert.equal(this.sourceLimit, 50000);
            assert.equal(this.requiredFlags, 0);
            assert.equal(this.exclusionFlags, 0);
            assert.equal(this.inclusionFlags, 0);
            assert.equal(this.photonFluxUnits, false);
            assert.equal(this.normalizeSpectrum, false);
            assert.equal(this.generateTextOutput, false);
            assert.equal(this.generateBinaryOutput, false);
            const flux = new Float64Array(343).fill(1);
            if (scenario === "spectrumNaN") flux[100] = NaN;
            if (scenario === "spectrumZeros") flux.fill(0);
            const row = [this.centerRA, this.centerDec, 13, flux];
            if (scenario === "outside") row[0] += 10;
            this.sources = [row];
            if (scenario === "empty") this.sources = [];
            if (scenario === "cap") this.sources = { length: this.sourceLimit };
            return scenario !== "searchFailed";
        }
    };
    Object.assign(fixture, { DataRelease_3_SP: 4, sources_ra: 0, sources_dec: 1, sources_magG: 2, sources_flux: 3 });
    return { calls, run: () => captureMARSLocalGaia(fixture, plan, paths) };
}

const pass = exercise("ok");
const result = pass.run();
assert.deepEqual(pass.calls, ["get-info", ...new Array(17).fill("search"), "get-info"]);
assert.deepEqual(result.cones.map(x => x.id), cones.map(x => x.id));
assert.ok(result.cones.every(x => x.sourceCount === 1 && x.withFiniteSpectrum === 1));
assert.deepEqual(result.before, result.after);
const negative = {
    invalid: "GAIA_DR3SP_NOT_VALID", noData: "GAIA_NO_SPECTRAL_DATA", otherPath: "GAIA_CONFIGURED_FILES_DIFFER",
    changedAfter: "GAIA_CONFIGURED_FILES_DIFFER", wrongGrid: "GAIA_SPECTRAL_GRID_DIFFERS",
    searchFailed: "GAIA_CONE_EXECUTION_FAILED", empty: "GAIA_CONE_EMPTY", cap: "GAIA_CONE_AT_SOURCE_CAP",
    outside: "GAIA_ROW_OUTSIDE_QUERY", spectrumNaN: "GAIA_CONE_NO_USABLE_SPECTRA",
    spectrumZeros: "GAIA_CONE_NO_USABLE_SPECTRA",
};
for (const [scenario, code] of Object.entries(negative)) {
    const fixture = exercise(scenario);
    assert.throws(fixture.run, error => error.message === code || error.message.startsWith(code + ":"));
}
const summary = { schema: "BKL046_GAIA_LOCAL_PROBE_FIXTURE_V1", planPin,
    probeSha256: sha256(fs.readFileSync(require.resolve("./sonda-gaia.js"))),
    positiveFixtureCones: result.cones.length, expectedNativeParametersChecked: true,
    negative, xpsdReadByFixture: false, nativeExecutions: 0, admissionRequested: false, scientificClosures: 0 };
process.stdout.write(JSON.stringify(summary, null, 2) + "\n");