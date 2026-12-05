/* Draft callable from a reviewed PixInsight script. It has no automatic entry point. */
"use strict";

const EXPECTED_GRID = [336, 2, 343];
const SOURCE_CAP = 50000;
const EXPECTED_DATABASES = [1, 2, 3, 4].map(
    i => "gdr3sp-1.0.0-s-0" + i + ".xpsd"
);

function requireGaia(condition, code) {
    if (!condition) throw new Error(code);
}

function canonicalWindowsPath(value) {
    requireGaia(typeof value === "string" && value.trim() === value, "GAIA_PATH_INVALID");
    const path = value.replace(/\\/g, "/").toLowerCase();
    requireGaia(/^(?:[a-z]:\/|\/\/[^/]+\/[^/]+\/)/.test(path) &&
        !path.startsWith("//?/") && !path.includes("/../") && !path.includes("/./"),
        "GAIA_PATH_NOT_CANONICAL");
    return path;
}

function readExpectedPaths(databasePaths) {
    requireGaia(databasePaths.length === EXPECTED_DATABASES.length, "GAIA_EXPECTED_FILES_MISSING");
    const normalized = Array.from(databasePaths, canonicalWindowsPath).sort();
    const actualNames = normalized.map(path => path.split("/").pop()).sort();
    requireGaia(actualNames.every((name, i) => name === EXPECTED_DATABASES[i]), "GAIA_EXPECTED_FILES_DIFFER");
    return normalized;
}

function captureInfo(GaiaClass, expected) {
    requireGaia(GaiaClass.DataRelease_3_SP === 4, "GAIA_DR3SP_RELEASE_DIFFERS");
    const query = new GaiaClass();
    query.command = "get-info";
    query.dataRelease = GaiaClass.DataRelease_3_SP;
    query.verbosity = 0;
    requireGaia(query.executeGlobal() && query.isValid, "GAIA_DR3SP_NOT_VALID");
    requireGaia(query.databaseHasMeanSpectrumData, "GAIA_NO_SPECTRAL_DATA");
    const paths = Array.from(query.databaseFilePaths, canonicalWindowsPath).sort();
    requireGaia(paths.length === expected.length && paths.every((path, i) => path === expected[i]),
        "GAIA_CONFIGURED_FILES_DIFFER");
    const grid = [query.databaseSpectrumStart, query.databaseSpectrumStep, query.databaseSpectrumCount];
    requireGaia(grid.every((value, i) => value === EXPECTED_GRID[i]), "GAIA_SPECTRAL_GRID_DIFFERS");
    return { paths, grid };
}

function separation(ra1, dec1, ra2, dec2) {
    const deg = Math.PI / 180;
    const dy = Math.sin((dec1 - dec2) * deg / 2);
    const dx = Math.sin((ra1 - ra2) * deg / 2);
    const h = dy * dy + Math.cos(dec1 * deg) * Math.cos(dec2 * deg) * dx * dx;
    return 2 * Math.asin(Math.sqrt(Math.max(0, Math.min(1, h)))) / deg;
}

function spectrumOk(values) {
    if (values == null || values.length !== EXPECTED_GRID[2]) return false;
    let nonzero = false;
    for (let i = 0; i < values.length; ++i) {
        if (!Number.isFinite(values[i])) return false;
        nonzero = nonzero || values[i] !== 0;
    }
    return nonzero;
}

function captureCone(GaiaClass, cone) {
    const query = new GaiaClass();
    query.command = "search";
    query.dataRelease = GaiaClass.DataRelease_3_SP;
    query.verbosity = 0;
    query.centerRA = cone.centerRA;
    query.centerDec = cone.centerDec;
    query.radius = cone.radiusDeg;
    query.magnitudeLow = -2.0;
    query.magnitudeHigh = cone.magnitudeHigh;
    query.sourceLimit = SOURCE_CAP;
    query.requiredFlags = 0;
    query.inclusionFlags = 0;
    query.exclusionFlags = 0;
    query.photonFluxUnits = false;
    query.normalizeSpectrum = false;
    query.generateTextOutput = false;
    query.generateBinaryOutput = false;
    requireGaia(query.executeGlobal(), "GAIA_CONE_EXECUTION_FAILED:" + cone.id);
    const sources = query.sources;
    requireGaia(sources != null && Number.isInteger(sources.length) && sources.length > 0,
        "GAIA_CONE_EMPTY:" + cone.id);
    requireGaia(sources.length < SOURCE_CAP, "GAIA_CONE_AT_SOURCE_CAP:" + cone.id);
    const rows = [];
    let withFiniteSpectrum = 0;
    for (let i = 0; i < sources.length; ++i) {
        const source = sources[i];
        const ra = source[GaiaClass.sources_ra];
        const dec = source[GaiaClass.sources_dec];
        const g = source[GaiaClass.sources_magG];
        requireGaia(Number.isFinite(ra) && ra >= 0 && ra < 360 && Number.isFinite(dec) && Math.abs(dec) <= 90 &&
            separation(ra, dec, cone.centerRA, cone.centerDec) <= cone.radiusDeg + 1e-5 &&
            Number.isFinite(g) && g >= -2.001 && g <= cone.magnitudeHigh + 0.001,
            "GAIA_ROW_OUTSIDE_QUERY:" + cone.id);
        const hasSpectrum = spectrumOk(source[GaiaClass.sources_flux]);
        if (hasSpectrum) ++withFiniteSpectrum;
        rows.push([ra, dec, g, hasSpectrum]);
    }
    requireGaia(withFiniteSpectrum > 0, "GAIA_CONE_NO_USABLE_SPECTRA:" + cone.id);
    return { id: cone.id, sourceCount: rows.length, withFiniteSpectrum, rows };
}

function captureMARSLocalGaia(GaiaClass, coneReport, databasePaths) {
    const expected = readExpectedPaths(databasePaths);
    const geometry = coneReport.offlineSearchFootprints;
    const cones = geometry.Orion.cones.concat(geometry.M20.cones);
    requireGaia(geometry.Orion.cones.length === 1 && geometry.M20.cones.length === 16 &&
        new Set(cones.map(cone => cone.id)).size === 17, "GAIA_CONE_PLAN_DIFFERS");
    const before = captureInfo(GaiaClass, expected);
    const results = cones.map(cone => captureCone(GaiaClass, cone));
    const after = captureInfo(GaiaClass, expected);
    return { before, after, magnitudeLow: -2.0, sourceLimit: SOURCE_CAP, cones: results };
}

if (typeof module !== "undefined" && module.exports)
    module.exports = { captureMARSLocalGaia };