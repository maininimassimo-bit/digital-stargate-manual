/* Generated PJSR library. Loading it performs no native operations. */
var MarsZtfComponents = (function() { "use strict";
const gaia = (function() {
const module = {exports:{}};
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

function captureMARSLocalGaia(GaiaClass, coneReport, databasePaths, assertLive) {
    requireGaia(typeof assertLive === "function", "GAIA_ADMISSION_PROBE_REQUIRED");
    function checked(query) {
        requireGaia(assertLive() === true, "GAIA_ADMISSION_LOST");
        const result = query();
        requireGaia(assertLive() === true, "GAIA_ADMISSION_LOST");
        return result;
    }
    const expected = readExpectedPaths(databasePaths);
    const geometry = coneReport.offlineSearchFootprints;
    const cones = geometry.Orion.cones.concat(geometry.M20.cones);
    requireGaia(geometry.Orion.cones.length === 1 && geometry.M20.cones.length === 16 &&
        new Set(cones.map(cone => cone.id)).size === 17, "GAIA_CONE_PLAN_DIFFERS");
    const before = checked(() => captureInfo(GaiaClass, expected));
    const results = cones.map(cone => checked(() => captureCone(GaiaClass, cone)));
    const after = checked(() => captureInfo(GaiaClass, expected));
    return { before, after, magnitudeLow: -2.0, sourceLimit: SOURCE_CAP, cones: results };
}

if (typeof module !== "undefined" && module.exports)
    module.exports = { captureMARSLocalGaia };
return Object.freeze(module.exports);
})();
const orientation = (function() {
const module = {exports:{}};
"use strict";

const transforms = {
    direct: (x,y,w,h) => [x,y],
    flipX: (x,y,w,h) => [w-1-x,y],
    flipY: (x,y,w,h) => [x,h-1-y],
    flipXY: (x,y,w,h) => [w-1-x,h-1-y],
};

function arcseconds(a, d, b, e) {
    const k = Math.PI / 180;
    const h = Math.sin((d-e)*k/2)**2 + Math.cos(d*k)*Math.cos(e*k)*Math.sin((a-b)*k/2)**2;
    return 7200*Math.asin(Math.sqrt(Math.max(0, Math.min(1, h))))/k;
}

function bindZtfViewOrientation(window, reference, policy) {
    const image = window.mainView.image;
    if (image.width !== reference.width || image.height !== reference.height ||
        image.numberOfChannels !== 1 || image.isReal !== true || window.hasAstrometricSolution !== true)
        throw new Error("ZTF_VIEW_GEOMETRY_OR_WCS");
    if (reference.referenceFrame !== "ICRS" || reference.sentinels.length !== 5 ||
        !Object.prototype.hasOwnProperty.call(transforms, policy.transform) || ![0,0.5].includes(policy.pixelCenterOffset) ||
        !Number.isFinite(policy.maxArcsec) || policy.maxArcsec <= 0)
        throw new Error("ZTF_VIEW_UNREVIEWED_CONVENTION");

    const compatible = [];
    for (const [name, transform] of Object.entries(transforms)) {
        const samples = reference.sentinels.map(row => {
            const [x,y] = transform(row[0], row[1], reference.width, reference.height);
            return [x,y,row[2]];
        });
        if (!samples.every(([x,y,value]) => image.sample(x,y,0) === value)) continue;
        for (const offset of [0,0.5]) {
            const distances = samples.map(([x,y], i) => {
                const expected = reference.sentinels[i];
                const point = window.imageToCelestial(x+offset,y+offset);
                return point && Number.isFinite(point.x) && Number.isFinite(point.y) &&
                    point.x >= 0 && point.x < 360 && Math.abs(point.y) <= 90
                    ? arcseconds(point.x,point.y,expected[3],expected[4]) : Infinity;
            });
            const maxArcsec = Math.max(...distances);
            if (maxArcsec <= policy.maxArcsec)
                compatible.push({transform:name,pixelCenterOffset:offset,maxArcsec,samples});
        }
    }
    if (compatible.length !== 1)
        throw new Error("ZTF_VIEW_NONUNIQUE_OR_INCOMPATIBLE");
    const result = compatible[0];
    if (result.transform !== policy.transform || result.pixelCenterOffset !== policy.pixelCenterOffset)
        throw new Error("ZTF_VIEW_CONVENTION_DIFFERS");
    return result;
}

if (typeof module !== "undefined" && module.exports)
    module.exports = {bindZtfViewOrientation};
return Object.freeze(module.exports);
})();
const spfcSettings = (function() {
const module = {exports:{}};
"use strict";

/* Offline candidate. Native execution and provenance checks belong to the admitted parent. */
function configureRedSpfc(process, input, filter, qe) {
   if ([input, filter, qe].some(value => typeof value !== "string" || !value.trim()))
      throw new Error("EXPLICIT_INPUT_FILTER_QE_REQUIRED");
   var values = {
      command: "calibrate", verbosity: 1, inputFilePath: input,
      generateGraphs: false, generateStarMaps: false, generateTextFiles: false,
      deviceQECurveName: qe, deviceQECurve: "", narrowbandMode: false,
      grayFilterName: filter, grayFilterTrCurve: ""
   };
   for (var field of Object.keys(values))
      if (typeof process[field] === "undefined")
         throw new Error("SPFC_PROPERTY_MISSING:" + field);
   for (var field of Object.keys(values))
      process[field] = values[field];
   return process;
}

function monoSpfcProperties(process) {
   if (process.isValid !== true || !Array.isArray(process.channelData) ||
       process.channelData.length !== 1 || !Array.isArray(process.channelData[0]))
      throw new Error("SPFC_MONO_RESULT_INVALID");
   var [factor, sigma, count, fwhmX, fwhmY] = process.channelData[0];
   var normalization = process.outputNormalizationFactor;
   var version = process.outputVersion;
   if (![factor, sigma, fwhmX, fwhmY, normalization].every(Number.isFinite) ||
       factor <= 0 || sigma < 0 || fwhmX <= 0 || fwhmY <= 0 || normalization <= 0 ||
       !Number.isInteger(count) || count < 1 || count > 2147483647 ||
       !Number.isInteger(version) || version < 1 || version > 4294967295)
      throw new Error("SPFC_CALIBRATION_VALUES_INVALID");
   return [
      ["PCL:SPFC:ScaleFactors", "F64Vector", [factor]],
      ["PCL:SPFC:Sigmas", "F64Vector", [sigma]],
      ["PCL:SPFC:FWHMx", "F32Vector", [fwhmX]],
      ["PCL:SPFC:FWHMy", "F32Vector", [fwhmY]],
      ["PCL:SPFC:Counts", "I32Vector", [count]],
      ["PCL:SPFC:NormalizationFactor", "Float64", normalization],
      ["PCL:SPFC:Version", "UInt32", version]
   ];
}

function applyPinnedCalibration(view, properties) {
   var flags = PropertyAttribute.Storable | PropertyAttribute.Permanent;
   for (var [id, type, value] of properties)
      view.setPropertyValue(id, Array.isArray(value) ? value.slice() : value, PropertyType[type], flags);
}

if (typeof module !== "undefined")
   module.exports = { configureRedSpfc, monoSpfcProperties, applyPinnedCalibration };
return Object.freeze(module.exports);
})();
const spfcReadback = (function() {
const module = {exports:{}};
"use strict";

function verifySavedSpfc(path, expected) {
   var expectedNames = ["ScaleFactors", "Sigmas", "FWHMx", "FWHMy",
      "Counts", "NormalizationFactor", "Version"];
   if (!Array.isArray(expected) || expected.length !== expectedNames.length ||
       expected.some(function (row, i) { return !Array.isArray(row) ||
          row.length !== 3 || row[0] !== "PCL:SPFC:" + expectedNames[i]; }))
      throw Error("SPFC_EXPECTED_CONTRACT");
   var format = new FileFormat(".xisf", true, false);
   if (!format.canStoreImageProperties)
      throw Error("SPFC_FILE_PROPERTIES_UNSUPPORTED");
   var file = new FileFormatInstance(format);
   var opened = false;
   try {
      var descriptions = file.open(path, "verbosity 0");
      if (!descriptions)
         throw Error("SPFC_FILE_OPEN");
      opened = true;
      if (descriptions.length !== 1)
         throw Error("SPFC_FILE_IMAGE_COUNT");
      var stored = file.imageProperties;
      return expected.map(function (row) {
         var id = row[0], type = row[1], value = row[2];
         var definitions = stored.filter(function (p) {
            return (Array.isArray(p) ? p[0] : p.id) === id;
         });
         if (definitions.length !== 1)
            throw Error("SPFC_PROPERTY_COUNT:" + id);
         var definition = definitions[0];
         if ((Array.isArray(definition) ? definition[1] : definition.type) !== PropertyType[type])
            throw Error("SPFC_PROPERTY_TYPE:" + id);
         var read = file.readImageProperty(id);
         if (Array.isArray(value)) {
            var wanted = type === "F32Vector" ? Math.fround(value[0]) : value[0];
            if (!read || read.length !== 1 || typeof read[0] !== "number" || read[0] !== wanted)
               throw Error("SPFC_PROPERTY_VALUE:" + id);
            return [id, type, [read[0]]];
         }
         if (typeof read !== "number" || read !== value)
            throw Error("SPFC_PROPERTY_VALUE:" + id);
         return [id, type, read];
      });
   } finally {
      if (opened) file.close();
   }
}

if (typeof module !== "undefined") module.exports = {verifySavedSpfc};
return Object.freeze(module.exports);
})();
const spfc = (function() {
const module = {exports:{}};
const {bindZtfViewOrientation} = orientation;
const {configureRedSpfc,monoSpfcProperties,applyPinnedCalibration} = spfcSettings;
const {verifySavedSpfc} = spfcReadback;
"use strict";

// Callable only inside the admitted child. The parent owns all paths and receipts.
function captureZtfSpfc(plan, hooks) {
   if (plan.grayFilterName !== "BKL046 ZTF r SVO Relative v1" || plan.deviceQECurveName !== "Ideal QE curve")
      throw Error("ZTF_SPFC_PROFILE_DIFFERS");
   var source = plan.inputFits, target = plan.outputXisf;
   if (typeof source !== "string" || !/\.fits$/i.test(source) ||
       typeof target !== "string" || !/\.xisf$/i.test(target) ||
       !File.exists(source) || File.exists(target))
      throw Error("SPFC_CAPTURE_PATH");
   if (!plan.reference || !plan.orientationPolicy || hooks.assertReferencePins(plan) !== true)
      throw Error("ZTF_VIEW_REFERENCE_UNVERIFIED");
   hooks.assertAdmittedInput(plan, source);
   var windows = ImageWindow.open(source, "", "no-normalize non-interactive verbosity 0", true);
   if (!Array.isArray(windows))
      throw Error("SPFC_CAPTURE_FITS_OPEN");

   function verifyPixels(image, samples) {
      if (image.width !== 3072 || image.height !== 3080 || image.numberOfChannels !== 1 ||
          image.numberOfNominalChannels !== 1 || image.isReal !== true)
         throw Error("SPFC_CAPTURE_GEOMETRY");
      for (var point of samples) {
         var [x,y,expected] = point;
         if (point.length !== 3 || !Number.isSafeInteger(x) || !Number.isSafeInteger(y) ||
             x < 0 || y < 0 || x >= image.width || y >= image.height ||
             !Number.isFinite(expected) || image.sample(x,y,0) !== expected)
            throw Error("SPFC_CAPTURE_PIXEL_READBACK");
      }
   }

   function readbackSettings(process, viewId) {
      var values = {
         command: process.command, narrowbandMode: process.narrowbandMode,
         grayFilterName: process.grayFilterName, deviceQECurveName: process.deviceQECurveName,
         grayFilterTrCurve: process.grayFilterTrCurve, deviceQECurve: process.deviceQECurve
      };
      if (values.command !== "calibrate" || values.narrowbandMode !== false ||
          values.grayFilterName !== plan.grayFilterName || values.deviceQECurveName !== plan.deviceQECurveName ||
          values.grayFilterTrCurve !== "" || values.deviceQECurve !== "" || process.inputFilePath !== "" || process.inputViewId !== viewId)
         throw Error("SPFC_CAPTURE_SETTINGS");
      return values;
   }

   try {
      if (windows.length !== 1)
         throw Error("SPFC_CAPTURE_FITS_COUNT");
      var window = windows[0], view = window.mainView;
      var orientation = bindZtfViewOrientation(window, plan.reference, plan.orientationPolicy);
      verifyPixels(view.image, orientation.samples);
      if (view.properties.some(function (name) {return name.indexOf("PCL:SPFC:") === 0;}))
         throw Error("SPFC_CAPTURE_PRECALIBRATED");
      var process = configureRedSpfc(new SpectrophotometricFluxCalibration, source,
                                   plan.grayFilterName, plan.deviceQECurveName);
      if (typeof view.id !== "string" || !view.id || typeof process.inputViewId !== "string")
         throw Error("SPFC_CAPTURE_VIEW_ID");
      process.inputFilePath = "";
      process.inputViewId = view.id;
      readbackSettings(process,view.id);
      hooks.assertAdmittedInput(plan, source);
      if (hooks.assertEffectiveSpectra(plan, process) !== true)
         throw Error("ZTF_SPFC_EFFECTIVE_SPECTRA_UNVERIFIED");
      var startOrdinal = hooks.mark("SPFC_CALIBRATION_START");
      if (process.executeGlobal() !== true || process.isValid !== true)
         throw Error("SPFC_CAPTURE_CALIBRATION");
      var endOrdinal = hooks.mark("SPFC_CALIBRATION_END");
      verifyPixels(view.image, orientation.samples);
      var processSettings = readbackSettings(process,view.id);
      if (hooks.assertEffectiveSpectra(plan, process) !== true)
         throw Error("ZTF_SPFC_EFFECTIVE_SPECTRA_UNVERIFIED");
      var properties = monoSpfcProperties(process);

      view.beginProcess(UndoFlag.NoSwapFile);
      try {
         applyPinnedCalibration(view, properties);
      } finally {
         view.endProcess();
      }
      hooks.assertFreshOutput(plan, target);
      if (File.exists(target) || !window.saveAs(target,false,false,true,true,"non-interactive"))
         throw Error("SPFC_CAPTURE_SAVE");
      var custody = hooks.holdSavedOutput(plan, target);
      try {
         var stored = verifySavedSpfc(target, properties);
         var file = new FileFormatInstance(new FileFormat(".xisf",true,false));
         var opened = false, image = null;
         try {
            var descriptions = file.open(target,"no-normalize non-interactive verbosity 0");
            if (!descriptions)
               throw Error("SPFC_CAPTURE_XISF_OPEN");
            opened = true;
            if (descriptions.length !== 1 || descriptions[0].ieeefpSampleFormat !== true)
               throw Error("SPFC_CAPTURE_XISF_FORMAT");
            image = new Image(1,1,1,ColorSpace.Gray,64,PixelSampleType.Float);
            if (!file.readImage(image))
               throw Error("SPFC_CAPTURE_XISF_READ");
            verifyPixels(image, orientation.samples);
         } finally {
            try { if (image) image.free(); }
            finally { if (opened) file.close(); }
         }
         return hooks.publishSpfcObservation(plan,custody,{
            executeGlobal: true, isValid: true, processSettings: processSettings, orientation: orientation,
            startOrdinal: startOrdinal, endOrdinal: endOrdinal, properties: properties,
            xisfReadback: {endOrdinal: hooks.mark("SPFC_XISF_READBACK"), properties: stored}
         });
      } finally {
         custody.close();
      }
   } finally {
      for (var candidate of windows)
         if (candidate && !candidate.isNull)
            candidate.forceClose();
   }
}

if (typeof module !== "undefined") module.exports = {captureZtfSpfc};
return Object.freeze(module.exports);
})();
const modelSettings = (function() {
const module = {exports:{}};
"use strict";

// Configure a fresh process instance. The admitted parent owns any execution.
function configureReferenceModel(process, inputPath, outputPath, databaseTable, step) {
   var requiredSettings = {
      command: "model", grayMARSFilter: "R", gradientScalePixels: 1024,
      autoScaleFactors: false, enforceFieldLimits: true, allowMARSMosaics: false,
      edgeCorrection: false
   };
   Object.keys(requiredSettings).forEach(function (name) {
      if (!step || step[name] !== requiredSettings[name])
         throw new Error("MGC_DESCRIPTOR_MISMATCH:" + name);
   });

   // The caller must attest OS identities and reserve a new output before execution.
   if (typeof inputPath !== "string" || typeof outputPath !== "string" ||
       !inputPath || !outputPath || inputPath.replace(/\\/g, "/").toLowerCase() ===
         outputPath.replace(/\\/g, "/").toLowerCase())
      throw new Error("MGC_DISTINCT_PATHS_REQUIRED");
   if (!Array.isArray(databaseTable) || databaseTable.length === 0)
      throw new Error("MGC_EXPLICIT_DATABASE_TABLE_REQUIRED");
   var table = JSON.stringify(databaseTable);
   var settings = {
      command: step.command, verbosity: 1, inputFilePath: inputPath,
      outputFilePath: outputPath, gradientScale: step.gradientScalePixels,
      autoScaleFactors: step.autoScaleFactors, enforceFieldLimits: step.enforceFieldLimits,
      allowMARSMosaics: step.allowMARSMosaics, edgeCorrection: step.edgeCorrection,
      useMARSDatabase: true, marsDatabaseFiles: JSON.parse(table),
      grayMARSFilter: step.grayMARSFilter
   };
   Object.keys(settings).forEach(function (name) {
      if (typeof process[name] === "undefined")
         throw new Error("MGC_PROPERTY_MISSING:" + name);
   });
   Object.keys(settings).forEach(function (name) {
      process[name] = settings[name];
   });
   Object.keys(settings).forEach(function (name) {
      var agrees = name === "marsDatabaseFiles"
         ? JSON.stringify(process[name]) === table : process[name] === settings[name];
      if (!agrees)
         throw new Error("MGC_READBACK_MISMATCH:" + name);
   });
   return process;
}

// Use a deliberately neutral result until the signed model is read back
// or independently bound console evidence identifies the specific failure.
function referenceOutcome(executeSucceeded, modelIsValid) {
   return executeSucceeded === true && modelIsValid === true
      ? "MODEL_REQUIRES_READBACK" : "NATIVE_CAUSE_UNPROVEN";
}

if (typeof module !== "undefined")
   module.exports = { configureReferenceModel, referenceOutcome };
return Object.freeze(module.exports);
})();
const modelReadback = (function() {
const module = {exports:{}};
"use strict";

// Call only while the launcher retains and attests the exact XISF file.
function readSignedModel(path, inputGeometry) {
   var width = inputGeometry.width, height = inputGeometry.height;
   if (!Number.isSafeInteger(width) || !Number.isSafeInteger(height) ||
       width < 1 || height < 1 || !Number.isSafeInteger(width * height))
      throw Error("MGC_MODEL_EXPECTED_GEOMETRY");

   var file = new FileFormatInstance(new FileFormat(".xisf", true, false));
   var opened = false;
   var image = null;
   try {
      var descriptions = file.open(path, "no-normalize verbosity 0");
      if (!descriptions)
         throw Error("MGC_MODEL_OPEN");
      opened = true;
      if (descriptions.length !== 1)
         throw Error("MGC_MODEL_IMAGE_COUNT");
      var description = descriptions[0];
      if (description.ieeefpSampleFormat !== true)
         throw Error("MGC_MODEL_REQUIRES_FLOAT");
      image = new Image;
      if (!file.readImage(image))
         throw Error("MGC_MODEL_READ");
      if (image.width !== width || image.height !== height ||
          image.numberOfChannels !== 1 || image.numberOfNominalChannels !== 1 ||
          image.isReal !== true)
         throw Error("MGC_MODEL_GEOMETRY");

      var minimum = Infinity, maximum = -Infinity, negative = 0, positive = 0;
      var rowsPerBatch = Math.max(1, Math.floor(262144 / width));
      for (var y = 0; y < height; y += rowsPerBatch) {
         var end = Math.min(height, y + rowsPerBatch);
         var values = new Float64Array(width * (end - y));
         values.fill(NaN);
         image.getSamples(values, new Rect(0, y, width, end), 0);
         for (var i = 0; i < values.length; ++i) {
            var value = values[i];
            if (!Number.isFinite(value))
               throw Error("MGC_MODEL_NONFINITE");
            minimum = Math.min(minimum, value);
            maximum = Math.max(maximum, value);
            if (value < 0) ++negative;
            if (value > 0) ++positive;
         }
      }
      return { width: width, height: height, minimum: minimum, maximum: maximum,
         negative: negative, positive: positive, zero: width * height - negative - positive };
   } finally {
      try {
         if (image) image.free();
      } finally {
         if (opened) file.close();
      }
   }
}

if (typeof module !== "undefined") module.exports = { readSignedModel };
return Object.freeze(module.exports);
})();
const mgc = (function() {
const module = {exports:{}};
const {configureReferenceModel} = modelSettings;
const {readSignedModel} = modelReadback;
"use strict";

// No top-level execution. Caller owns the admission, console and file custody.
function invokeZtfModel(plan, hooks) {
   var input = plan.inputXisf, output = plan.outputXisf;
   if (typeof input !== "string" || !/\.xisf$/i.test(input) ||
       typeof output !== "string" || !/\.xisf$/i.test(output) ||
       !File.exists(input) || File.exists(output))
      throw Error("MGC_CAPTURE_PATHS");
   hooks.assertAdmittedInput(plan, input);
   if (plan.atlasSha256 !== "ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19" ||
       typeof plan.atlasPath !== "string" || !plan.atlasPath.endsWith("/MARS-DR2-1.0.3-s08.xmars") ||
       JSON.stringify(plan.databaseTable) !== JSON.stringify([[plan.atlasPath]]) ||
       hooks.assertAtlasIdentity(plan, plan.atlasPath) !== true)
      throw Error("ZTF_MGC_ATLAS_UNVERIFIED");
   hooks.assertConsoleExclusive(plan);
   var p = configureReferenceModel(new MultiscaleGradientCorrection,
      input, output, plan.databaseTable, plan.step);
   hooks.assertFreshOutput(plan, output);
   hooks.assertAdmittedInput(plan, input);
   var raw, state, start, end, failed = false;
   console.flush();
   console.beginLog();
   try {
      start = hooks.mark("MGC_START");
      try {
         state = { executeGlobal: p.executeGlobal(), isValid: p.isValid };
      } catch (e) {
         // The native console bytes are the evidence. A thrown message alone has no coverage meaning.
         failed = true;
      }
   } finally {
      try { console.flush(); }
      finally { raw = console.endLog(); }
   }
   end = hooks.mark("MGC_END");
   if (!raw || !Number.isSafeInteger(raw.length) || raw.length < 1 || raw.length > 1048576)
      throw Error("MGC_CAPTURE_CONSOLE_LENGTH");
   var consoleEvidence = hooks.retainConsole(plan, raw);
   if (hooks.assertAtlasIdentity(plan, plan.atlasPath) !== true)
      throw Error("ZTF_MGC_ATLAS_CHANGED");
   hooks.assertAdmittedInput(plan, input);
   var model = null;
   var outcome = "NATIVE_CAUSE_UNPROVEN";
   if (failed || !state || typeof state.executeGlobal !== "boolean" || typeof state.isValid !== "boolean")
      outcome = "NATIVE_CALL_INCOMPLETE";
   else if (state.executeGlobal && state.isValid) {
      if (!File.exists(output))
         throw Error("MGC_CAPTURE_MODEL_MISSING");
      var hold = hooks.holdSavedModel(plan, output);
      try {
         var image = readSignedModel(output,{width:3072,height:3080});
         model = hooks.retainModelEvidence(plan,hold,{
            readWithoutNormalization:true,image:image,endOrdinal:hooks.mark("MGC_MODEL_READBACK")
         });
         outcome = "MODEL_READ_BACK";
      } finally {
         hold.close();
      }
   } else if (File.exists(output)) {
      // A failure accompanied by an output is ambiguous until the launcher inspects it.
      outcome = "UNEXPECTED_OUTPUT_ON_FAILURE";
   }
   return hooks.publishMgcEvidence(plan,{
      scope:plan.scope, startOrdinal:start,endOrdinal:end,
      nativeStatus:state || null, outcome:outcome, console:consoleEvidence,model:model
   });
}

if (typeof module !== "undefined") module.exports = {invokeZtfModel};
return Object.freeze(module.exports);
})();
const treatment = (function() {
const module = {exports:{}};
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
return Object.freeze(module.exports);
})();
const orionReceipt = (function() {
const module = {exports:{}};
"use strict";

function ztfCanonical(value) {
    return JSON.stringify(Object.fromEntries(Object.keys(value).sort().map(key => [key,value[key]])));
}

function bindZtfOrionPublication(binding, endpoints) {
    const scope = Object.freeze({...binding});
    let used = false;
    return function requestPublication(artifacts) {
        if (used) throw new Error("ZTF_ORION_PUBLICATION_REPLAY");
        used = true;
        const hash = /^[a-f0-9]{64}$/;
        for (const role of ["baseline","model","treatment"]) {
            const pin = artifacts[role];
            if (!pin || !hash.test(pin.sha256) || !Number.isSafeInteger(pin.byteLength) ||
                pin.byteLength <= 0 || pin.byteLength > 80*1024*1024)
                throw new Error("ZTF_ORION_ARTIFACT_PIN");
        }
        const treatment = Object.freeze({...artifacts.treatment});
        const claim = ztfCanonical({...scope, schema:"BKL046_ZTF_ORION_TREATMENT_CLAIM_V1",
            baselineSha256:artifacts.baseline.sha256, baselineBytes:artifacts.baseline.byteLength,
            modelSha256:artifacts.model.sha256, modelBytes:artifacts.model.byteLength,
            treatmentSha256:treatment.sha256, treatmentBytes:treatment.byteLength});
        endpoints.send(claim);
        return function accept(proofRaw) {
            if (accept.used) throw new Error("ZTF_ORION_PROOF_REPLAY");
            accept.used = true;
            const proof = JSON.parse(proofRaw);
            const expected = ztfCanonical({...scope, schema:"BKL046_ZTF_ORION_TREATMENT_PROOF_V1",
                claimSha256:endpoints.sha256(claim), treatmentSha256:treatment.sha256,
                treatmentBytes:treatment.byteLength, comparedPixels:9461760, wcsSamples:1089});
            if (proofRaw !== expected || proof.schema !== "BKL046_ZTF_ORION_TREATMENT_PROOF_V1")
                throw new Error("ZTF_ORION_PROOF_DIFFERS");
            return ztfCanonical({...scope, schema:"BKL046_ZTF_ORION_TREATMENT_PROOF_READ_V1",
                proofSha256:endpoints.sha256(proofRaw), treatmentSha256:treatment.sha256});
        };
    };
}

if (typeof module !== "undefined" && module.exports)
    module.exports = {bindZtfOrionPublication};
return Object.freeze(module.exports);
})();
const m20Consent = (function() {
const module = {exports:{}};
"use strict";

function canon(value) {
    return JSON.stringify(Object.fromEntries(Object.keys(value).sort().map(key=>[key,value[key]])));
}

function bindZtfM20Continuation(orionBinding, m20Invocation, orionProofSha256, treatmentSha256, hashAscii) {
    const scope = Object.freeze({...orionBinding, field:"M20", invocation:m20Invocation, sequence:2,
        orionProofSha256, treatmentSha256});
    let started=false, grantHash=null, consumed=false;
    const grant = canon({...scope,schema:"BKL046_ZTF_M20_CONTINUATION_GRANT_V1"});
    return {
        receiveGrant(raw) {
            if (started) throw new Error("ZTF_M20_GRANT_REPLAY");
            started=true;
            if (raw !== grant) throw new Error("ZTF_M20_GRANT_DIFFERS");
            grantHash=hashAscii(raw);
            return canon({...scope,grantSha256:grantHash,schema:"BKL046_ZTF_M20_CONTINUATION_READ_V1"});
        },
        receiveStart(raw) {
            if (consumed || grantHash===null) throw new Error("ZTF_M20_START_ORDER");
            consumed=true;
            if (raw !== canon({...scope,grantSha256:grantHash,schema:"BKL046_ZTF_M20_CONTINUATION_START_V1"}))
                throw new Error("ZTF_M20_START_DIFFERS");
            return true;
        }
    };
}

if (typeof module !== "undefined" && module.exports)
    module.exports={bindZtfM20Continuation};
return Object.freeze(module.exports);
})();
const stages = (function() {
const module = {exports:{}};
/* Candidate stage ordering. The caller supplies qualified R4 custody and native callbacks. */
"use strict";

const MARS_SUBJECT = "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994";
const MARS_ATLAS = "ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19";
const MARS_FILTER = "BKL046 ZTF r SVO Relative v1";
const MARS_QE = "Ideal QE curve";

function need(value, code) {
    if (!value) throw new Error(code);
}

function isPin(pin) {
    return pin && typeof pin.objectId === "string" && pin.objectId.length > 0 &&
        /^[a-f0-9]{64}$/.test(pin.sha256) && Number.isSafeInteger(pin.byteLength) && pin.byteLength > 0;
}

function identical(a, b) {
    return isPin(a) && isPin(b) && a.byteLength === b.byteLength && a.sha256 === b.sha256;
}

function sameReceipt(receipt, scope) {
    return receipt && receipt.request === scope.request && receipt.reservation === scope.reservation &&
        receipt.subjectSha256 === scope.subjectSha256;
}

function buildMarsZtfStages(scope, ops) {
    need(scope.subjectSha256 === MARS_SUBJECT && typeof scope.request === "string" && scope.request &&
        typeof scope.reservation === "string" && scope.reservation, "MARS_SUBJECT_DIFFERS");
    const binding = Object.freeze({subjectSha256: scope.subjectSha256,
        request: scope.request, reservation: scope.reservation});
    let started = false;
    const artifactRoles = new Map();

    function claimArtifact(role, pin) {
        need(isPin(pin), "MARS_ARTIFACT_PIN:" + role);
        const previous = artifactRoles.get(pin.objectId);
        need(previous === undefined, "MARS_ARTIFACT_ALIAS:" + role + ":" + previous);
        artifactRoles.set(pin.objectId, role);
    }

    function admitted() {
        need(ops.assertCurrentAdmission(binding) === true, "MARS_ADMISSION_LOST");
    }

    function step(name, arg) {
        admitted();
        const result = ops[name](binding, arg);
        admitted();
        need(sameReceipt(result, binding), "MARS_RECEIPT_SCOPE_DIFFERS:" + name);
        return result;
    }

    function baseline(field) {
        const spfc = step("runSpfc", {field, filter: MARS_FILTER, qe: MARS_QE});
        need(spfc.field === field && spfc.stage === "POST_SPFC_BEFORE_MGC" &&
            spfc.activeFilter === MARS_FILTER && spfc.activeQe === MARS_QE &&
            spfc.verifiedDnMapping === true && spfc.effectiveResponseVerified === true &&
            isPin(spfc.baseline), "MARS_POST_SPFC_BASELINE_UNVERIFIED");
        claimArtifact(field + ":baseline", spfc.baseline);
        const identity = step("verifyIdentity", {field, pin: spfc.baseline});
        need(identity.field === field && identity.stage === spfc.stage &&
            identical(identity.source, spfc.baseline) && identity.source.objectId === spfc.baseline.objectId &&
            isPin(identity.artifact) && identity.artifact.objectId !== spfc.baseline.objectId &&
            identity.matchesEncoding === true, "MARS_IDENTITY_EXPORT_UNVERIFIED");
        claimArtifact(field + ":identity", identity.artifact);
        return spfc.baseline;
    }

    function tryMgc(field, pin) {
        const result = step("tryMgc", {field, baseline: pin, atlasSha256: MARS_ATLAS, channel: "R"});
        need(result.field === field && result.atlasSha256 === MARS_ATLAS && result.channel === "R" &&
            identical(result.source, pin) && result.source.objectId === pin.objectId && result.attempted === true,
            "MARS_MODEL_ATTEMPT_UNVERIFIED");
        return result;
    }

    return function run() {
        need(!started, "MARS_STAGE_REPLAY");
        started = true;
        const gaia = step("captureGaia", undefined);
        need(gaia.catalogProfileVerified === true && gaia.queryCones === 17 && isPin(gaia.capture),
            "MARS_GAIA_CAPTURE_UNVERIFIED");
        claimArtifact("Gaia:capture", gaia.capture);
        const orion = baseline("Orion");
        const model = tryMgc("Orion", orion);
        need(model.validModel === true && isPin(model.model) && model.model.objectId !== orion.objectId,
            "MARS_ORION_MODEL_UNVERIFIED");
        claimArtifact("Orion:model", model.model);
        const treatment = step("applyModelToCopy", {field: "Orion", baseline: orion, model: model.model});
        need(treatment.field === "Orion" && identical(treatment.source, orion) &&
            treatment.source.objectId === orion.objectId && isPin(treatment.artifact) &&
            treatment.artifact.objectId !== orion.objectId && treatment.artifact.objectId !== model.model.objectId,
            "MARS_ORION_TREATMENT_UNVERIFIED");
        claimArtifact("Orion:treatment", treatment.artifact);
        const hold = step("verifyOrionCustody", {baseline: orion, model: model.model, treatment: treatment.artifact});
        need(hold.field === "Orion" && hold.sameOriginalCustody === true,
            "MARS_ORION_CUSTODY_REQUIRED");
        const m20 = baseline("M20");
        const attempt = tryMgc("M20", m20);
        if (attempt.validModel === true || attempt.model !== undefined && attempt.model !== null)
            claimArtifact("M20:model", attempt.model);
        const diagnostic = step("verifyM20Diagnostic", {baseline: m20, attempt});
        need(diagnostic.field === "M20" && isPin(diagnostic.console) && isPin(diagnostic.after) &&
            diagnostic.after.objectId !== m20.objectId, "MARS_M20_DIAGNOSTIC_UNVERIFIED");
        claimArtifact("M20:console", diagnostic.console);
        claimArtifact("M20:after", diagnostic.after);
        const expected = attempt.validModel === false && attempt.model == null && attempt.treatmentPublished === false &&
            diagnostic.nativeReason === "NO_ATLAS_COVERAGE" && diagnostic.reasonIndependentlyVerified === true &&
            identical(diagnostic.after, m20);
        return {subjectSha256: binding.subjectSha256, orion: "EVIDENCE_COLLECTED_REVIEW_PENDING",
            m20: expected ? "NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING" :
                "INCONCLUSIVE_OR_UNEXPECTED_RETAIN_EVIDENCE", scientificClosures: 0};
    };
}

if (typeof module !== "undefined" && module.exports)
    module.exports = {buildMarsZtfStages};
return Object.freeze(module.exports);
})();
function openZtfLocalPipe(endpoint) {
   var prefix = "\\\\.\\pipe\\BKL046-MARS-PIPE-";
   if (typeof endpoint !== "string" || !endpoint.startsWith(prefix) || !/^[0-9a-f]{32}$/.test(endpoint.slice(prefix.length)))
      throw Error("ZTF_PIPE_SCOPE");
   var file=new File();
   file.openForReadWrite(endpoint);
   function readExact(size) {
      var bytes=file.read(DataType_ByteArray,size);
      if (!bytes || bytes.length!==size)
         throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_SHORT_READ");
      var text=bytes.toString();
      if (text.length!==size || !/^[\x20-\x7e]+$/.test(text))
         throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_ASCII");
      return text;
   }
   return {
      receiveAcceptance:function() {
         var prefix=readExact(4);
         if (!/^[0-9a-f]{4}$/.test(prefix))
            throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_LENGTH");
         var size=parseInt(prefix,16);
         if (size<1 || size>2048)
            throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_LENGTH");
         return readExact(size);
      },
      send:function(frame) {
         if (!/^[\x20-\x7e]{1,2048}$/.test(frame)) throw Error("DECAM_PJSR_PIPE_FRAME");
         file.write(ByteArray.stringToUTF8(frame));
         file.flush();
      },
      close:function(){file.close();}
   };
}

return Object.freeze({
captureGaia: gaia.captureMARSLocalGaia,
bindOrientation: orientation.bindZtfViewOrientation,
captureSpfc: spfc.captureZtfSpfc,
invokeModel: mgc.invokeZtfModel,
applyOrion: treatment.applyCheckedOrion,
bindOrionPublication: orionReceipt.bindZtfOrionPublication,
bindM20Continuation: m20Consent.bindZtfM20Continuation,
buildStages: stages.buildMarsZtfStages,
openLocalPipe: openZtfLocalPipe
});
})();
if (typeof module !== "undefined" && module.exports) module.exports = MarsZtfComponents;

/* One terminal exchange over the admitted Orion/M20 pipe. */
function bindM20Terminal(scope, startSha256, sha256, channel, assertLive) {
    const claimSchema = "BKL046_ZTF_M20_TERMINAL_CLAIM_V2";
    const receiptSchema = "BKL046_ZTF_M20_TERMINAL_RECEIPT_V2";
    const hex = /^[a-f0-9]{64}$/;
    const fields = ["operation","request","reservation","session","invocation","field","nonce","descriptorSha256"];
    function require(ok, code) { if (!ok) throw Error(code); }
    function wire(value) {
        if (typeof value !== "object" || value === null) return JSON.stringify(value);
        return "{"+Object.keys(value).sort().map(key=>JSON.stringify(key)+":"+wire(value[key])).join(",")+"}";
    }
    const identity = {};
    fields.forEach(key=>{ identity[key]=scope[key]; });
    require(identity.field==="M20" && hex.test(startSha256) && hex.test(identity.descriptorSha256)
        && /^[a-f0-9]{32}$/.test(identity.nonce) && Number.isSafeInteger(identity.session) &&
        identity.session>0 && fields.filter(key=>key!=="session").every(key=>
            typeof identity[key]==="string" && /^[\x21-\x7e]{1,128}$/.test(identity[key])),
        "M20_TERMINAL_JS_SCOPE");
    identity.continuationStartSha256=startSha256;
    const flags=["attempted","modelValid","unexpectedModelFile","treatmentPublished"];
    const bounds={before:80*1024**2,after:80*1024**2,console:8*1024**2};
    const outcomes=["NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW","INCONCLUSIVE_MISSING_ATTEMPT",
        "UNEXPECTED_REFERENCE_CHANGE","UNEXPECTED_TREATMENT_PUBLICATION","UNEXPECTED_MODEL_OUTCOME",
        "INCONCLUSIVE_MISSING_MODEL_OR_PUBLICATION_STATE","INCONCLUSIVE_MISSING_DIAGNOSTIC",
        "INCONCLUSIVE_FAILURE_REASON"];
    let claimPin=null, collected=false, used=false;
    function live() { require(assertLive()===true,"M20_TERMINAL_JS_LIVE"); }
    function submit(observed) {
        require(!used,"M20_TERMINAL_JS_REPLAY");
        used=true;
        live();
        const claim={...identity,schema:claimSchema,artifacts:{},
            startOrdinal:observed.startOrdinal,endOrdinal:observed.endOrdinal};
        require(Number.isSafeInteger(claim.startOrdinal) && Number.isSafeInteger(claim.endOrdinal)
            && 1<=claim.startOrdinal && claim.startOrdinal<claim.endOrdinal,"M20_TERMINAL_JS_ORDINALS");
        for (const key of flags) {
            require(typeof observed[key]==="boolean","M20_TERMINAL_JS_STATE");
            claim[key]=observed[key];
        }
        for (const role of Object.keys(bounds)) {
            const pin=observed.artifacts[role];
            require(pin && Number.isSafeInteger(pin.byteLength) && pin.byteLength>0
                && pin.byteLength<=bounds[role] && typeof pin.sha256==="string" && hex.test(pin.sha256)
                && typeof pin.objectId==="string" && /^ntfs:[0-9a-f]{16}:[0-9a-f]{32}$/.test(pin.objectId),
                "M20_TERMINAL_JS_ARTIFACT");
            claim.artifacts[role]={byteLength:pin.byteLength,sha256:pin.sha256,objectId:pin.objectId};
        }
        require(new Set(Object.values(claim.artifacts).map(pin=>pin.objectId)).size===3,
            "M20_TERMINAL_JS_ALIAS");
        const raw=wire(claim);
        claimPin=sha256(raw);
        require(hex.test(claimPin) && /^[\x20-\x7e]{1,2048}$/.test(raw),"M20_TERMINAL_JS_FRAME");
        channel.send(raw);
    }
    function accept(raw) {
        require(claimPin!==null&&!collected,"M20_TERMINAL_JS_RECEIPT_ORDER");
        collected=true;
        live();
        const value=JSON.parse(raw);
        require(outcomes.includes(value.outcome) &&
            raw===wire({...identity,schema:receiptSchema,claimSha256:claimPin,outcome:value.outcome}),
            "M20_TERMINAL_JS_RECEIPT_DIFFERS");
        const receiptSha256=sha256(raw);
        require(hex.test(receiptSha256),"M20_TERMINAL_JS_RECEIPT_HASH");
        live();
        channel.send(wire({...identity,schema:"BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V2",receiptSha256}));
        return value.outcome;
    }
    return Object.freeze({submit,accept});
}
if(typeof module!=="undefined"&&module.exports)module.exports={bindM20Terminal};

/* Connects the PJSR components to a qualified parent without launching PixInsight. */
"use strict";

const SCIENCE_FAMILY = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC";
const INPUT_PINS = Object.freeze({
    Orion: "1c35d7126f8d6ea9f283d238ceaf8c21752c74e228a72498a619a33af0dc72ee",
    M20: "895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79"
});

function ztfRequire(value, code) {
    if (!value) throw new Error(code);
}

function bindZtfPjsrAttempt(plan, library, parent) {
    const scope = Object.freeze({...plan.scope});
    const digest = /^[a-f0-9]{64}$/;
    ztfRequire(scope.operation === SCIENCE_FAMILY && digest.test(scope.subjectSha256) &&
        digest.test(plan.launchDescriptorSha256) && /^[a-f0-9]{32}$/.test(plan.nonce) &&
        /^[0-9a-f]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(scope.reservation) &&
        typeof scope.request === "string" && /^[\x21-\x7e]{1,128}$/.test(scope.request) &&
        Number.isSafeInteger(scope.session) && scope.session>0 &&
        ["Orion","M20"].every(field => {
            const next = plan.fields[field];
            return next && /^[\x21-\x7e]{1,128}$/.test(next.invocation) && next.spfc &&
                next.spfc.inputFitsSha256 === INPUT_PINS[field] && next.spfc.reference &&
                next.spfc.reference.input.sha256 === INPUT_PINS[field];
        }) && plan.fields.Orion.invocation !== plan.fields.M20.invocation,
        "ZTF_PJSR_LAUNCH_BINDING");
    const fields = Object.freeze({
        Orion: Object.freeze({...plan.fields.Orion,spfc:Object.freeze({...plan.fields.Orion.spfc})}),
        M20: Object.freeze({...plan.fields.M20,spfc:Object.freeze({...plan.fields.M20.spfc})})
    });
    const orion = Object.freeze({
        descriptorSha256:plan.launchDescriptorSha256,nonce:plan.nonce,operation:scope.operation,
        request:scope.request,reservation:scope.reservation,session:scope.session,
        field:"Orion",invocation:fields.Orion.invocation
    });
    const gaiaPlan = plan.gaiaCones;
    const gaiaFiles = Object.freeze(Array.from(plan.gaiaDatabasePaths));
    const endpoint = plan.endpoint;
    let used = false, channel = null, consent = null;
    const hashAscii=raw=>parent.hashAscii(raw);

    function live(field) {
        ztfRequire(parent.assertCurrentAdmission(scope) === true,"ZTF_PJSR_ADMISSION_LOST");
        if (field === "M20") {
            ztfRequire(consent !== null && parent.assertM20Continuation(scope,consent) === true,
                "ZTF_PJSR_M20_CONTINUATION_LOST");
        }
    }

    function finish(field, progress) {
        live(field);
        return progress;
    }

    function close() {
        if (channel === null) return;
        const assigned = channel;
        channel = null;
        assigned.close();
    }

    return function execute() {
        ztfRequire(!used,"ZTF_PJSR_ATTEMPT_REPLAY");
        used=true;
        live(null);
        ztfRequire(parent.assertPinnedInputs(scope,plan) === true,"ZTF_PJSR_INPUTS_UNVERIFIED");
        const ops = {
            assertCurrentAdmission(proposed) {
                return proposed.subjectSha256===scope.subjectSha256 &&
                    proposed.request===scope.request && proposed.reservation===scope.reservation &&
                    parent.assertCurrentAdmission(scope)===true;
            },
            captureGaia() {
                live(null);
                const result=library.captureGaia(parent.gaiaClass(),gaiaPlan,gaiaFiles,()=>{
                    live(null);
                    return true;
                });
                live(null);
                return finish(null,parent.attestGaia(scope,result));
            },
            runSpfc(_,arg) {
                const {field,filter,qe}=arg;
                live(field);
                const descriptor=fields[field].spfc;
                ztfRequire(descriptor.grayFilterName===filter && descriptor.deviceQECurveName===qe,
                    "ZTF_PJSR_EFFECTIVE_PROFILE_REQUEST_DIFFERS");
                const capture=library.captureSpfc(descriptor,parent.spfcHooks(scope,field,descriptor));
                live(field);
                return finish(field,parent.attestSpfc(scope,field,capture));
            },
            verifyIdentity(_,arg) {
                live(arg.field);
                return finish(arg.field,parent.attestIdentityExport(scope,arg));
            },
            tryMgc(_,arg) {
                const field=arg.field;
                live(field);
                const item=parent.modelDescriptor(scope,arg);
                ztfRequire(item && item.atlasSha256===arg.atlasSha256 && item.step.grayMARSFilter===arg.channel &&
                    parent.assertModelReference(scope,arg,item)===true, "ZTF_PJSR_MODEL_REFERENCE_DIFFERS");
                const capture=library.invokeModel(item,parent.mgcHooks(scope,field,item));
                live(field);
                return finish(field,parent.attestModelAttempt(scope,arg,capture));
            },
            applyModelToCopy(_,arg) {
                live("Orion");
                const assembled=parent.orionWorkingCopy(scope,arg);
                const product=library.applyOrion({...scope,field:"Orion"},assembled.objects,assembled.hooks);
                live("Orion");
                return finish("Orion",parent.attestTreatment(scope,arg,product));
            },
            verifyOrionCustody(_,artifacts) {
                live("Orion");
                ztfRequire(parent.assertOrionReadyForPublication(scope,artifacts)===true,
                    "ZTF_PJSR_ORION_NOT_IN_CUSTODY");
                channel=library.openLocalPipe(endpoint);
                const waitProof=library.bindOrionPublication(orion,
                    {send:raw=>channel.send(raw),sha256:hashAscii})(artifacts);
                const proof=channel.receiveAcceptance();
                live("Orion");
                channel.send(waitProof(proof));
                const continuation=library.bindM20Continuation(orion,fields.M20.invocation,hashAscii(proof),
                    artifacts.treatment.sha256,hashAscii);
                const read=channel.receiveAcceptance();
                live("Orion");
                channel.send(continuation.receiveGrant(read));
                const start=channel.receiveAcceptance();
                live("Orion");
                ztfRequire(continuation.receiveStart(start)===true,"ZTF_PJSR_M20_START_UNVERIFIED");
                consent=Object.freeze({invocation:fields.M20.invocation,startSha256:hashAscii(start)});
                live("M20");
                return finish("M20",parent.attestOrion(scope,artifacts,consent));
            },
            verifyM20Diagnostic(_,arg) {
                live("M20");
                const capture=parent.collectM20(scope,arg,consent);
                live("M20");
                const {claim,console:consolePin,after}=capture;
                const samePin=(first,second)=>first && second && first.sha256===second.sha256 &&
                    first.byteLength===second.byteLength && first.objectId===second.objectId;
                ztfRequire(samePin(claim.artifacts.before,arg.baseline) &&
                    samePin(claim.artifacts.after,after) && samePin(claim.artifacts.console,consolePin) &&
                    claim.attempted===arg.attempt.attempted &&
                    claim.modelValid===arg.attempt.validModel &&
                    claim.treatmentPublished===arg.attempt.treatmentPublished,
                    "ZTF_PJSR_M20_CAPTURE_DIFFERS");
                const terminal=bindM20Terminal({...orion,field:"M20",invocation:fields.M20.invocation},
                    consent.startSha256,hashAscii,channel,()=>{live("M20");return true;});
                terminal.submit(claim);
                live("M20");
                const outcome=terminal.accept(channel.receiveAcceptance());
                const qualified=outcome==="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW";
                return finish("M20",{...scope,field:"M20",console:consolePin,after,outcome,
                    nativeReason:qualified?"NO_ATLAS_COVERAGE":null,reasonIndependentlyVerified:qualified});
            }
        };
        try {
            const result=library.buildStages(scope,ops)();
            live("M20");
            close();
            return result;
        } catch (originalError) {
            try { close(); } catch (_) { /* Preserve the original stage failure. */ }
            throw originalError;
        }
    };
}

if (typeof module !== "undefined" && module.exports)
    module.exports = {bindZtfPjsrAttempt};