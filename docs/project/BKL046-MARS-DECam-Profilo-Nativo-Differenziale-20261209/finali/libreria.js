"use strict";

// Read the usable Gaia service from the same PixInsight instance as SPFC.
function createDecamGaiaGuard(catalogPaths, NativeGaia) {
   var pathPattern=/^(?:[a-z]:\/|\/\/[^/]+\/[^/]+\/)[^:*?"<>|\x00-\x1f]+$/i;
   function normalize(path) {
      if (typeof path!=="string")
         throw Error("DECAM_GAIA_PATH");
      path=path.replace(/\\/g,"/");
      var parts=path.slice(path.startsWith("//")?2:0).split("/");
      if (!pathPattern.test(path) || parts.some(function(part){return !part || part==="." || part===".." || /[ .]$/.test(part);}))
         throw Error("DECAM_GAIA_PATH");
      return path.toLowerCase();
   }
   function roster(paths) {
      if (!Array.isArray(paths) || (paths.length!==4 && paths.length!==20))
         throw Error("DECAM_GAIA_ROSTER");
      var ordered=paths.map(normalize).sort();
      if (new Set(ordered).size!==ordered.length)
         throw Error("DECAM_GAIA_DUPLICATE");
      return ordered;
   }
   var expected=roster(catalogPaths);
   if (typeof NativeGaia!=="function" || !Number.isInteger(NativeGaia.DataRelease_3_SP))
      throw Error("DECAM_GAIA_UNAVAILABLE");
   return function assertDecamGaia() {
      var server=new NativeGaia;
      server.command="get-info";
      server.dataRelease=NativeGaia.DataRelease_3_SP;
      server.verbosity=0;
      if (server.executeGlobal()!==true || server.isValid!==true || server.databaseHasMeanSpectrumData!==true)
         throw Error("DECAM_GAIA_SPECTRA_UNAVAILABLE");
      var paths=server.databaseFilePaths;
      if (Array.isArray(paths) && paths.every(function(row){return Array.isArray(row) && row.length===1;}))
         paths=paths.map(function(row){return row[0];});
      var actual=roster(paths);
      if (actual.length!==expected.length || expected.some(function(path,i){return path!==actual[i];}))
         throw Error("DECAM_GAIA_WRONG_ROSTER");
   };
}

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

"use strict";

// Callable only inside the admitted child. The parent owns all paths and receipts.
function captureDecamSpfc(plan, hooks) {
   var source = plan.inputFits, target = plan.outputXisf;
   if (typeof source !== "string" || !/\.fits$/i.test(source) ||
       typeof target !== "string" || !/\.xisf$/i.test(target) ||
       !File.exists(source) || File.exists(target))
      throw Error("SPFC_CAPTURE_PATH");
   if (!Array.isArray(plan.samples) || plan.samples.length !== 5 ||
       new Set(plan.samples.map(function (row) { return row.slice(0, 2).join(":"); })).size !== 5)
      throw Error("SPFC_CAPTURE_SENTINELS");
   hooks.assertAdmittedInput(plan, source);
   var windows = ImageWindow.open(source, "", "no-normalize up-bottom non-interactive verbosity 0", true);
   if (!Array.isArray(windows))
      throw Error("SPFC_CAPTURE_FITS_OPEN");

   function verifyPixels(image) {
      if (image.width !== 2046 || image.height !== 4094 || image.numberOfChannels !== 1 ||
          image.numberOfNominalChannels !== 1 || image.isReal !== true)
         throw Error("SPFC_CAPTURE_GEOMETRY");
      for (var point of plan.samples) {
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
      verifyPixels(view.image);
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
      var startOrdinal = hooks.mark("SPFC_CALIBRATION_START");
      if (process.executeGlobal() !== true || process.isValid !== true)
         throw Error("SPFC_CAPTURE_CALIBRATION");
      var endOrdinal = hooks.mark("SPFC_CALIBRATION_END");
      verifyPixels(view.image);
      var processSettings = readbackSettings(process,view.id);
      var properties = monoSpfcProperties(process);

      view.beginProcess(UndoFlag.NoSwapFile);
      try {
         applyPinnedCalibration(view, properties);
      } finally {
         view.endProcess();
      }
      hooks.assertFreshOutput(plan, target);
      if (File.exists(target) || !window.saveAs(target,false,false,true,true,"non-interactive properties fits-keywords no-compress-data"))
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
            verifyPixels(image);
         } finally {
            try { if (image) image.free(); }
            finally { if (opened) file.close(); }
         }
         var formatProof = hooks.verifyFullProduct(plan,custody);
         if (!formatProof || formatProof.field !== plan.field ||
             formatProof.inputFitsSha256 !== plan.inputFitsSha256 ||
             !/^[0-9a-f]{64}$/.test(custody.sha256) || formatProof.xisfSha256 !== custody.sha256 ||
             formatProof.samplesCompared !== 2046 * 4094 || formatProof.pixelValuesEqual !== true ||
             formatProof.wcsKeywordSamples !== 1089 || !Number.isFinite(formatProof.wcsKeywordMaximumArcsec) ||
             formatProof.wcsKeywordMaximumArcsec < 0 || formatProof.wcsKeywordMaximumArcsec > 1e-6)
            throw Error("SPFC_CAPTURE_FULL_PRODUCT");
         return hooks.publishSpfcObservation(plan,custody,{
            formatReadback: formatProof,
            executeGlobal: true, isValid: true, processSettings: processSettings,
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

if (typeof module !== "undefined") module.exports = {captureDecamSpfc};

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

"use strict";

// No top-level execution. Caller owns the admission, console and file custody.
function invokeDecamModel(plan, hooks) {
   var input = plan.inputXisf, output = plan.outputXisf;
   if (typeof input !== "string" || !/\.xisf$/i.test(input) ||
       typeof output !== "string" || !/\.xisf$/i.test(output) ||
       !File.exists(input) || File.exists(output))
      throw Error("MGC_CAPTURE_PATHS");
   hooks.assertAdmittedInput(plan, input);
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
         var image = readSignedModel(output,{width:2046,height:4094});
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

if (typeof module !== "undefined") module.exports = {invokeDecamModel};

"use strict";

const DECamDigest=/^[0-9a-f]{64}$/;
function decamCheck(value,error) {
   if (!value) throw Error(error);
}
function decamOrdinal(value) {
   return Number.isSafeInteger(value) && value>=0;
}
function decamSamePin(a,b) {
   return !!a && !!b && a.sha256===b.sha256 && a.byteLength===b.byteLength;
}

function sealDecamCalibration(scope, binding, spfc, files) {
   decamCheck(spfc.executeGlobal===true && spfc.isValid===true &&
              decamOrdinal(spfc.startOrdinal) && decamOrdinal(spfc.endOrdinal) &&
              decamOrdinal(spfc.xisfReadback.endOrdinal) &&
              spfc.startOrdinal<spfc.endOrdinal && spfc.endOrdinal<spfc.xisfReadback.endOrdinal,
              "DECAM_EVIDENCE_SPFC_STATUS");
   decamCheck(["inputSha256","settingsSha256","catalogSha256","pixInsightSha256","configuredGaiaSha256"]
              .every(function(key){return typeof binding[key]==="string" && DECamDigest.test(binding[key]);}) &&
              ["baselineCatalogSha256","readbackCatalogSha256"].every(function(key){
                 return typeof binding.filterExports[key]==="string" && DECamDigest.test(binding.filterExports[key]);
              }),"DECAM_EVIDENCE_SCOPE_PIN");
   var proof=spfc.formatReadback;
   decamCheck(proof.field===scope.field && proof.inputFitsSha256===binding.inputSha256 &&
              typeof proof.xisfSha256==="string" && DECamDigest.test(proof.xisfSha256),
              "DECAM_EVIDENCE_FORMAT_PIN");
   var output=files.pinOutput("calibratedImage",proof.xisfSha256);
   var calibratedScope=Object.freeze(Object.assign({},scope,{
      inputSha256:binding.inputSha256,settingsSha256:binding.settingsSha256,
      catalogSha256:binding.catalogSha256,pixInsightSha256:binding.pixInsightSha256,
      calibratedImageSha256:output.sha256
   }));
   var receipt={
      scope:calibratedScope,executeGlobal:true,isValid:true,startOrdinal:spfc.startOrdinal,
      endOrdinal:spfc.endOrdinal,processSettings:spfc.processSettings,properties:spfc.properties,
      filterExports:binding.filterExports,configuredGaiaSha256:binding.configuredGaiaSha256,
      xisfReadback:{scope:calibratedScope,endOrdinal:spfc.xisfReadback.endOrdinal,
                    sha256:output.sha256,properties:spfc.xisfReadback.properties}
   };
   var receiptPin=files.writeCalibration(receipt);
   return Object.freeze({path:files.path("calibratedImage"),xisfSha256:output.sha256,
             formatReadback:proof,scope:calibratedScope,receiptPin:receiptPin,outputPin:output,
             readbackOrdinal:spfc.xisfReadback.endOrdinal});
}

function sealDecamMgcEvidence(scope, ready, mgc, files, time) {
   decamCheck(mgc.scope && Object.keys(scope).every(function(key){return mgc.scope[key]===scope[key];}),
              "DECAM_EVIDENCE_MGC_SCOPE");
   decamCheck(mgc.nativeStatus && typeof mgc.nativeStatus.executeGlobal==="boolean" &&
              typeof mgc.nativeStatus.isValid==="boolean" && decamOrdinal(mgc.startOrdinal) &&
              decamOrdinal(mgc.endOrdinal) && ready.readbackOrdinal<mgc.startOrdinal && mgc.startOrdinal<mgc.endOrdinal,
              "DECAM_EVIDENCE_MGC_STATUS");
   var valid=mgc.nativeStatus.executeGlobal && mgc.nativeStatus.isValid;
   var model=mgc.outcome==="MODEL_READ_BACK";
   decamCheck((model && valid && mgc.model && mgc.model.readWithoutNormalization===true &&
               decamOrdinal(mgc.model.endOrdinal) && mgc.endOrdinal<mgc.model.endOrdinal) ||
              (!model && !valid && mgc.model===null && mgc.outcome==="NATIVE_CAUSE_UNPROVEN"),
              "DECAM_EVIDENCE_MGC_OUTCOME");
   var start=Date.parse(time.startUtc), end=Date.parse(time.endUtc);
   decamCheck(typeof time.startUtc==="string" && typeof time.endUtc==="string" &&
              /Z$/.test(time.startUtc) && /Z$/.test(time.endUtc) &&
              Number.isFinite(start) && Number.isFinite(end) && start<=end,"DECAM_EVIDENCE_TIME");
   var artifacts=files.pins(model);
   decamCheck(decamSamePin(ready.receiptPin,artifacts.calibration) &&
              decamSamePin(ready.outputPin,artifacts.calibratedImage) &&
              decamSamePin(mgc.console,artifacts.console) &&
              (!model || decamSamePin(mgc.model.pin,artifacts.model)),
              "DECAM_EVIDENCE_ARTIFACT_BINDING");
   var finalScope=Object.freeze(Object.assign({},ready.scope,{spfcReceiptSha256:artifacts.calibration.sha256}));
   var record={scope:finalScope,startOrdinal:mgc.startOrdinal,endOrdinal:mgc.endOrdinal,
               executeGlobal:mgc.nativeStatus.executeGlobal,isValid:mgc.nativeStatus.isValid,
               consoleSha256:artifacts.console.sha256,terminalDiagnostic:null};
   if (model) record.modelSha256=artifacts.model.sha256;
   var readback=model?{scope:finalScope,modelSha256:artifacts.model.sha256,
                       readWithoutNormalization:true,endOrdinal:mgc.model.endOrdinal}:null;
   return {artifacts:artifacts,evidence:{record:record,modelReadback:readback,startUtc:time.startUtc,endUtc:time.endUtc,
           nativeOutcome:mgc.outcome,formatReadback:ready.formatReadback}};
}

if (typeof module!=="undefined") module.exports={sealDecamCalibration,sealDecamMgcEvidence};

"use strict";

function createDecamStageFiles(directory, stage, assertLive, io) {
   var definitions=Object.freeze({
      calibration:["calibration.json",32768,true],
      calibratedImage:["calibrated.xisf",80*1024*1024,false],
      console:["console.txt",1024*1024,true],
      model:["model.xisf",80*1024*1024,false]
   });
   if (typeof directory!=="string" ||
       !/^O:\/(?:[^/\\:*?"<>|]+\/)*[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\/$/.test(directory) ||
       directory.split("/").some(function(part){return part==="." || part==="..";}) ||
       ![1,2,3].includes(stage) || typeof assertLive!=="function")
      throw Error("DECAM_STAGE_FILES_SCOPE");
   var recorded=new Map(), attempted=new Set();
   function guard() {
      if (assertLive()!==true) throw Error("DECAM_STAGE_FILES_ADMISSION");
   }
   function definition(name) {
      if (!Object.prototype.hasOwnProperty.call(definitions,name))
         throw Error("DECAM_STAGE_FILES_NAME");
      return definitions[name];
   }
   function path(name) {
      return directory+"stage-"+stage+"-"+definition(name)[0];
   }
   function inspect(target,limit) {
      guard();
      var size=io.size(target);
      if (!Number.isSafeInteger(size) || size<1 || size>limit)
         throw Error("DECAM_STAGE_FILES_LENGTH");
      var bytes=io.read(target);
      if (!bytes || bytes.length!==size || io.size(target)!==size)
         throw Error("DECAM_STAGE_FILES_SHORT_READ");
      var pin=io.hashBytes(bytes);
      if (typeof pin!=="string" || !/^[0-9a-f]{64}$/.test(pin))
         throw Error("DECAM_STAGE_FILES_HASH");
      guard();
      return Object.freeze({byteLength:size,sha256:pin});
   }
   function start(name) {
      guard();
      if (attempted.has(name)) throw Error("DECAM_STAGE_FILES_REPLAY");
      attempted.add(name);
   }
   function writeSmall(name,data) {
      var spec=definition(name), target=path(name), temp=target+".writing";
      if (!spec[2] || !data || !Number.isSafeInteger(data.length) || data.length<1 || data.length>spec[1])
         throw Error("DECAM_STAGE_FILES_WRITE");
      start(name);
      if (io.exists(target) || io.exists(temp)) throw Error("DECAM_STAGE_FILES_COLLISION");
      var pin=io.hashBytes(data);
      io.write(temp,data);
      if (inspect(temp,spec[1]).sha256!==pin || io.exists(target))
         throw Error("DECAM_STAGE_FILES_PUBLICATION");
      io.move(temp,target);
      var result=inspect(target,spec[1]);
      if (result.sha256!==pin || result.byteLength!==data.length)
         throw Error("DECAM_STAGE_FILES_PUBLICATION");
      recorded.set(name,result);
      return result;
   }
   function pinOutput(name,expected) {
      var spec=definition(name);
      if (spec[2]) throw Error("DECAM_STAGE_FILES_OUTPUT_TYPE");
      start(name);
      var result=inspect(path(name),spec[1]);
      if (expected!==undefined && result.sha256!==expected)
         throw Error("DECAM_STAGE_FILES_OUTPUT_HASH");
      recorded.set(name,result);
      return result;
   }
   function pins(requireModel) {
      guard();
      if (!recorded.has("calibration") || !recorded.has("calibratedImage") || !recorded.has("console") ||
          typeof requireModel!=="boolean" || recorded.has("model")!==requireModel)
         throw Error("DECAM_STAGE_FILES_INCOMPLETE");
      return Object.freeze(Object.fromEntries(recorded));
   }
   function writeCalibration(receipt) {
      var bytes=io.utf8(JSON.stringify(receipt,function(key,value){
         if (typeof value==="number" && !Number.isFinite(value))
            throw Error("DECAM_STAGE_FILES_NONFINITE");
         return value;
      }));
      return writeSmall("calibration",bytes);
   }
   return {path:path,writeCalibration:writeCalibration,
          writeConsole:function(bytes){return writeSmall("console",bytes);},pinOutput:pinOutput,pins:pins};
}

function decamPjsrFileIO() {
   return {
      exists:function(path){return File.exists(path);},
      size:function(path){return new FileInfo(path).size;},
      read:function(path){return File.readFile(path);},
      hashBytes:function(bytes){return new CryptographicHash(CryptographicHash.SHA256).hash(bytes).toHex();},
      utf8:function(text){return ByteArray.stringToUTF8(text);},
      write:function(path,bytes){
         var file=new File();
         file.createForWriting(path);
         try {file.write(bytes);file.flush();}
         finally {file.close();}
      },
      move:function(source,target){File.move(source,target);}
   };
}

if (typeof module!=="undefined") module.exports={createDecamStageFiles,decamPjsrFileIO};

"use strict";

// The admitted launcher supplies the request, custody and publication operations.
var differentialPins = Object.freeze({
   original: "bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1",
   gradientOnly: "65c94c5a8f71b30212690ead890711f3a855b4ebf50f17d0881d8ca6bd3bf1d6",
   gradientAndSources: "4a0aa48062c14600c7b28e4e2d32fb546f303b3779a32b7434b5d8d3f6d4a208"
});
var differentialArms = Object.freeze(["original", "gradientOnly", "gradientAndSources"]);

function decamSha(value) {
   return typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
}

function asciiJson(value) {
   return JSON.stringify(value).replace(/[\u007f-\uffff]/g, function(character) {
      return "\\u" + ("000" + character.charCodeAt(0).toString(16)).slice(-4);
   });
}

function orderedRecord(value) {
   var result = {};
   Object.keys(value).sort().forEach(function(key) { result[key] = value[key]; });
   return result;
}

function differentialFrame(run, slot, sequence, calibratedSha256, replySha256) {
   if (slot.field !== "Orion" || differentialArms[sequence-1] !== slot.arm ||
       !decamSha(calibratedSha256) || !decamSha(replySha256))
      throw Error("DECAM_DIFFERENTIAL_FRAME");
   return asciiJson(orderedRecord(Object.assign({}, run, {
      schema: "BKL046_DECAM_DIFFERENTIAL_OUTPUT_FRAME_V1",
      field: slot.field, arm: slot.arm, invocation: slot.invocation, sequence: sequence,
      inputFitsSha256: differentialPins[slot.arm], calibratedSha256: calibratedSha256,
      replySha256: replySha256
   })));
}

function createDifferentialProducer(plan, operations) {
   var run = Object.freeze({
      operation: plan.scope.operation, request: plan.scope.request, reservation: plan.scope.reservation,
      session: plan.scope.session, descriptorSha256: plan.descriptorSha256, nonce: plan.nonce
   });
   function token(value) { return typeof value === "string" && /^[A-Za-z0-9._:-]{1,200}$/.test(value); }
   if (![run.operation, run.request, run.reservation].every(token) ||
       !Number.isSafeInteger(run.session) || run.session < 1 ||
       !decamSha(run.descriptorSha256) || typeof run.nonce !== "string" || !/^[0-9a-f]{32}$/.test(run.nonce) ||
       Object.keys(plan.stages).sort().join(",") !== differentialArms.slice().sort().join(","))
      throw Error("DECAM_DIFFERENTIAL_PLAN");
   var stages = differentialArms.map(function(arm) {
      var cfg = JSON.parse(JSON.stringify(plan.stages[arm]));
      if (!token(cfg.invocation) || cfg.spfc.field !== "Orion" || cfg.spfc.arm !== arm ||
          cfg.spfc.inputFitsSha256 !== differentialPins[arm] || cfg.spfc.outputXisf !== cfg.mgc.inputXisf ||
          [cfg.spfc.inputFits, cfg.spfc.outputXisf, cfg.mgc.outputXisf].some(function(item) {
             return typeof item !== "string" || !item;
          }))
         throw Error("DECAM_DIFFERENTIAL_STAGE");
      cfg.scope = Object.freeze(orderedRecord({
         arm: arm, field: "Orion", invocation: cfg.invocation, operation: run.operation,
         request: run.request, reservation: run.reservation, session: run.session
      }));
      return cfg;
   });
   var outputs = [].concat.apply([], stages.map(function(row) { return [row.spfc.outputXisf, row.mgc.outputXisf]; }));
   var pathKey = function(value) { return value.replace(/\\/g, "/").toLowerCase(); };
   if (new Set(stages.map(function(row) { return row.invocation; })).size !== stages.length ||
       new Set(outputs.map(pathKey)).size !== outputs.length ||
       stages.some(function(row) { return outputs.map(pathKey).indexOf(pathKey(row.spfc.inputFits)) !== -1; }))
      throw Error("DECAM_DIFFERENTIAL_PLAN_OUTPUTS");
   var assertGaia = createDecamGaiaGuard(plan.gaiaPaths.slice(), typeof Gaia === "undefined" ? null : Gaia);
   var index = 0, fenced = false, previous = null;

   function advance() {
      if (fenced || index >= stages.length)
         throw Error("DECAM_DIFFERENTIAL_CONSUMED");
      fenced = true;
      var stage = stages[index], scope = stage.scope, sequence = index+1;
      if (index !== 0) {
         if (previous === null || previous.outcome !== "MODEL_READ_BACK")
            throw Error("DECAM_DIFFERENTIAL_MODEL_REQUIRED");
         var expected = Object.freeze(Object.assign({}, run, {
            arm: previous.arm, sequence: sequence-1, replySha256: previous.replySha256,
            nextArm: scope.arm, nextSequence: sequence, decision: "MODEL_REVIEWED"
         }));
         var acceptance = operations.readAcceptance(expected);
         if (!acceptance || asciiJson(orderedRecord(acceptance)) !== asciiJson(orderedRecord(expected)) ||
             operations.verifyAcceptance(acceptance, expected) !== true)
            throw Error("DECAM_DIFFERENTIAL_PARENT_ACCEPTANCE");
      }

      var wire = operations.readRequest(sequence, 65536);
      var request = asciiJson(orderedRecord({
         descriptorSha256: run.descriptorSha256, nonce: run.nonce, schema: "BKL046_DECAM_DIFFERENTIAL_REQUEST_V1",
         scope: scope, sequence: sequence
      }));
      if (!wire || wire.text !== request || !decamSha(wire.sha256) || operations.hashAscii(request) !== wire.sha256)
         throw Error("DECAM_DIFFERENTIAL_REQUEST");
      function live() {
         if (operations.verifyRequest(scope, sequence, wire.sha256) !== true)
            throw Error("DECAM_DIFFERENTIAL_ADMISSION");
      }
      live();
      assertGaia();
      live();
      var capture = captureDecamSpfc(stage.spfc, operations.spfcHooks(scope, sequence));
      assertGaia();
      var ready = operations.holdCalibration(scope, sequence, capture);
      live();
      var proof = ready && ready.formatReadback;
      if (!proof || ready.path !== stage.mgc.inputXisf || !decamSha(ready.xisfSha256) ||
          proof.field !== scope.field || proof.arm !== scope.arm ||
          proof.inputFitsSha256 !== differentialPins[scope.arm] || proof.xisfSha256 !== ready.xisfSha256 ||
          proof.samplesCompared !== 8376324 || proof.wcsKeywordSamples !== 1089 || proof.pixelValuesEqual !== true)
         throw Error("DECAM_DIFFERENTIAL_SPFC_CUSTODY");
      var mgc = invokeDecamModel(Object.assign({}, stage.mgc, {scope: scope}), operations.mgcHooks(scope, sequence, ready));
      live();
      var frozen = operations.freezeEvidence(scope, sequence, ready, mgc);
      var evidence = frozen.evidence, artifacts = frozen.artifacts;
      function sameScope(other) {
         return other && Object.keys(scope).every(function(key) { return other[key] === scope[key]; });
      }
      if (!sameScope(evidence.record.scope) || !sameScope(mgc.scope) ||
          evidence.record.scope.calibratedImageSha256 !== ready.xisfSha256 ||
          artifacts.calibratedImage.sha256 !== ready.xisfSha256 ||
          artifacts.calibration.sha256 !== evidence.record.scope.spfcReceiptSha256 ||
          artifacts.console.sha256 !== evidence.record.consoleSha256 ||
          evidence.nativeOutcome !== mgc.outcome || evidence.record.startOrdinal !== mgc.startOrdinal ||
          evidence.record.endOrdinal !== mgc.endOrdinal || !evidence.formatReadback ||
          evidence.formatReadback.arm !== scope.arm || evidence.formatReadback.xisfSha256 !== ready.xisfSha256 ||
          (mgc.outcome === "MODEL_READ_BACK" && (!artifacts.model || !evidence.modelReadback ||
           evidence.modelReadback.readWithoutNormalization !== true ||
           !Number.isSafeInteger(evidence.modelReadback.endOrdinal) || evidence.modelReadback.endOrdinal <= mgc.endOrdinal ||
           artifacts.model.sha256 !== evidence.modelReadback.modelSha256)))
         throw Error("DECAM_DIFFERENTIAL_EVIDENCE");

      var reply = asciiJson({
         schema: "BKL046_DECAM_DIFFERENTIAL_REPLY_V1", scope: scope, nonce: run.nonce,
         descriptorSha256: run.descriptorSha256, sequence: sequence, requestSha256: wire.sha256,
         artifacts: artifacts, evidence: evidence
      });
      var replySha = operations.hashAscii(reply);
      if (!decamSha(replySha) || reply.length < 1 || reply.length > 65536)
         throw Error("DECAM_DIFFERENTIAL_REPLY");
      live();
      var ack = operations.publishReply(sequence, reply, replySha);
      if (!ack || ack.sequence !== sequence || ack.arm !== scope.arm || ack.replySha256 !== replySha ||
          operations.verifyPublication(reply, ack) !== true)
         throw Error("DECAM_DIFFERENTIAL_PUBLICATION_UNCERTAIN");
      live();
      if (operations.sendFrame(differentialFrame(run, scope, sequence, ready.xisfSha256, replySha)) !== true)
         throw Error("DECAM_DIFFERENTIAL_SEND_UNCERTAIN");
      previous = {arm: scope.arm, outcome: mgc.outcome, replySha256: replySha};
      ++index;
      fenced = false;
      return mgc.outcome;
   }
   return {advance: advance};
}

if (typeof module !== "undefined") module.exports = {createDifferentialProducer, differentialFrame, differentialPins};

"use strict";

// The original Win32 pipe and the live-admission guard are supplied by the launcher.
function bindDifferentialPipe(plan, wire, hashAscii, assertLive, frameFor, inputPins) {
   var arms = ["original", "gradientOnly", "gradientAndSources"];
   var hex = /^[0-9a-f]{64}$/;
   var run = Object.freeze(Object.assign({}, plan.scope, {nonce: plan.nonce, descriptorSha256: plan.descriptorSha256}));
   var invocations = arms.map(function(arm) { return plan.stages[arm].invocation; });
   var pins = Object.freeze(Object.assign({}, inputPins));
   var sequence = 1, phase = "spfc", productPin = null, pending = null, prior = null, accepted = null;
   function need(value, reason) { if (!value) throw Error(reason); }
   function canonical(record) {
      return JSON.stringify(Object.fromEntries(Object.keys(record).sort().map(function(key) { return [key, record[key]]; })));
   }
   function scope() {
      return {operation: run.operation, reservation: run.reservation, request: run.request, session: run.session,
              field: "Orion", arm: arms[sequence-1], invocation: invocations[sequence-1]};
   }
   function sameScope(wanted, actual) {
      return actual && Object.keys(wanted).every(function(key) { return wanted[key] === actual[key]; });
   }
   function live() {
      need(assertLive(scope(), sequence) === true, "DECAM_DIFFERENTIAL_PIPE_ADMISSION");
   }
   function send(text) {
      live();
      wire.send(text);
   }
   function receive() {
      live();
      var raw = wire.receiveAcceptance();
      live();
      need(typeof raw === "string" && /^[\x20-\x7e]{1,2048}$/.test(raw), "DECAM_DIFFERENTIAL_PIPE_ACK");
      return raw;
   }
   function verifySpfc(slot, n, product, custody, size) {
      var wanted = scope();
      need(phase === "spfc" && n === sequence && sameScope(wanted, slot) && product.arm === wanted.arm &&
           product.field === "Orion" && product.inputFitsSha256 === pins[wanted.arm] &&
           custody && typeof custody.sha256 === "string" && hex.test(custody.sha256) &&
           Number.isSafeInteger(size) && size > 0 && size <= 80*1024*1024, "DECAM_DIFFERENTIAL_PIPE_SPFC_SCOPE");
      phase = "fenced";
      var claim = canonical(Object.assign({}, run, wanted, {
         schema: "BKL046_DECAM_DIFFERENTIAL_SPFC_REQUEST_V1", sequence: sequence,
         byteLength: size, xisfSha256: custody.sha256
      }));
      send(claim);
      var packet = JSON.parse(receive());
      var proof = packet.proof;
      need(Object.keys(packet).sort().join(",") === "claimSha256,proof,schema" &&
           packet.schema === "BKL046_DECAM_DIFFERENTIAL_SPFC_PROOF_V1" && packet.claimSha256 === hashAscii(claim) &&
           proof && proof.arm === wanted.arm && proof.field === wanted.field && proof.xisfSha256 === custody.sha256 &&
           proof.inputFitsSha256 === pins[wanted.arm] && proof.samplesCompared === 8376324 &&
           proof.pixelValuesEqual === true && proof.wcsKeywordSamples === 1089 &&
           Number.isFinite(proof.wcsKeywordMaximumArcsec) && proof.wcsKeywordMaximumArcsec >= 0 &&
           proof.wcsKeywordMaximumArcsec <= 1e-6, "DECAM_DIFFERENTIAL_PIPE_SPFC_PROOF");
      productPin = custody.sha256;
      phase = "publication";
      return Object.freeze(proof);
   }
   function publishReply(n, text, replySha) {
      var wanted = scope();
      need(phase === "publication" && n === sequence && typeof text === "string" &&
           /^[\x20-\x7e]{1,65536}$/.test(text) && typeof replySha === "string" &&
           hex.test(replySha) && hashAscii(text) === replySha, "DECAM_DIFFERENTIAL_PIPE_PUBLICATION");
      phase = "fenced";
      var reply = JSON.parse(text);
      need(reply.schema === "BKL046_DECAM_DIFFERENTIAL_REPLY_V1" && reply.sequence === sequence &&
           canonical(reply.scope) === canonical(wanted) && reply.nonce === run.nonce &&
           reply.descriptorSha256 === run.descriptorSha256 && typeof reply.requestSha256 === "string" &&
           hex.test(reply.requestSha256) && reply.artifacts.calibratedImage.sha256 === productPin,
           "DECAM_DIFFERENTIAL_PIPE_PUBLICATION_SCOPE");
      send(canonical(Object.assign({}, run, wanted, {
         schema: "BKL046_DECAM_DIFFERENTIAL_REPLY_UPLOAD_V1", sequence: sequence,
         requestSha256: reply.requestSha256, byteLength: text.length, replySha256: replySha
      })));
      for (var start = 0; start < text.length; start += 2048) send(text.slice(start, start+2048));
      var ack = {schema: "BKL046_DECAM_DIFFERENTIAL_REPLY_PUBLISHED_V1", arm: wanted.arm,
                 sequence: sequence, replySha256: replySha};
      need(receive() === canonical(ack), "DECAM_DIFFERENTIAL_PIPE_PUBLICATION_ACK");
      pending = Object.freeze(ack);
      phase = "frame";
      return pending;
   }
   function verifyPublication(text, ack) {
      return phase === "frame" && ack === pending && hashAscii(text) === pending.replySha256;
   }
   function sendFrame(text) {
      need(phase === "frame" && text === frameFor(run, scope(), sequence, productPin, pending.replySha256),
           "DECAM_DIFFERENTIAL_PIPE_OUTPUT_FRAME");
      phase = "fenced";
      prior = pending;
      send(text);
      pending = null;
      productPin = null;
      ++sequence;
      phase = sequence > arms.length ? "complete" : "acceptance";
      return true;
   }
   function readAcceptance(expected) {
      need(phase === "acceptance", "DECAM_DIFFERENTIAL_PIPE_ACCEPTANCE_ORDER");
      phase = "fenced";
      var wanted = Object.assign({}, run, {arm: prior.arm, sequence: sequence-1, replySha256: prior.replySha256,
         nextArm: arms[sequence-1], nextSequence: sequence, decision: "MODEL_REVIEWED"});
      var raw = receive();
      need(raw === canonical(wanted) && raw === canonical(expected), "DECAM_DIFFERENTIAL_PIPE_ACCEPTANCE_BINDING");
      accepted = Object.freeze(JSON.parse(raw));
      phase = "acceptance-read";
      return accepted;
   }
   function verifyAcceptance(packet, expected) {
      if (phase !== "acceptance-read" || packet !== accepted || canonical(packet) !== canonical(expected)) return false;
      phase = "spfc";
      return true;
   }
   return {verifySpfc: verifySpfc, publishReply: publishReply, verifyPublication: verifyPublication,
           sendFrame: sendFrame, readAcceptance: readAcceptance, verifyAcceptance: verifyAcceptance};
}

if (typeof module !== "undefined") module.exports = {bindDifferentialPipe};

function openDecamPjsrPipe(endpoint) {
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

"use strict";

function createDifferentialNativeOperations(plan, environment) {
   var arms=["original","gradientOnly","gradientAndSources"];
   var stages=new Map(), ordinal=0;
   var io=environment.fileIO;
   var admitted=environment.assertAdmitted;
   var clock=environment.utcNow;
   var requestIO=environment.requestIO;
   var seals=environment.receipts;
   function need(value,error) {
      if (!value) throw Error(error);
   }
   function scopeIs(actual,wanted) {
      return actual && Object.keys(wanted).every(function(key){return actual[key]===wanted[key];});
   }
   function guard(state) {
      need(admitted(state.scope,state.sequence)===true,"DECAM_NATIVE_HOOK_ADMISSION");
   }
   function pinsEqual(p,q) {
      return p.sha256===q.sha256 && p.byteLength===q.byteLength;
   }
   function inspect(path,limit) {
      var size=io.size(path);
      need(Number.isSafeInteger(size) && size>0 && size<=limit,"DECAM_NATIVE_HOOK_FILE_SIZE");
      var bytes=io.read(path);
      need(bytes && bytes.length===size && io.size(path)===size,"DECAM_NATIVE_HOOK_FILE_CHANGED");
      return {sha256:io.hashBytes(bytes),byteLength:size};
   }
   function expectOutput(state,kind,path) {
      guard(state);
      need(path===state.files.path(kind),"DECAM_NATIVE_HOOK_OUTPUT_PATH");
   }
   function mark(state,name) {
      guard(state);
      ++ordinal;
      if(name==="MGC_START") state.startUtc=clock();
      if(name==="MGC_END") state.endUtc=clock();
      return ordinal;
   }
   function stateFor(scope,n) {
      var row=stages.get(scope.arm);
      need(row && n===row.sequence && scopeIs(scope,row.scope),"DECAM_NATIVE_HOOK_STAGE");
      guard(row);
      return row;
   }
   arms.forEach(function(arm,index){
      var sequence=index+1, current=plan.stages[arm], inputs=environment.inputs[arm];
      var scope=Object.freeze(Object.assign({},plan.scope,{field:"Orion",arm:arm,invocation:current.invocation}));
      var stageFiles=environment.createStageFiles(environment.directory,sequence,
          function(){return admitted(scope,sequence);},io);
      need(current.spfc.outputXisf===stageFiles.path("calibratedImage") &&
           current.mgc.inputXisf===stageFiles.path("calibratedImage") &&
           current.mgc.outputXisf===stageFiles.path("model") &&
           current.spfc.inputFits===inputs.fits.path &&
           current.spfc.inputFitsSha256===inputs.fits.sha256 && inputs.binding.inputSha256===inputs.fits.sha256,
           "DECAM_NATIVE_HOOK_PLAN_PATH");
      stages.set(arm,{scope:scope,sequence:sequence,plan:current,inputs:inputs,files:stageFiles,
                 ready:null,mgc:null,frozen:false});
   });
   return {
      readRequest:function(n,limit){return requestIO.readRequest(n,limit);},
      hashAscii:function(text){return requestIO.hashAscii(text);},
      verifyRequest:function(scope,n,digest){
         var state=stages.get(scope.arm);
         if (!state || !scopeIs(scope,state.scope) || n!==state.sequence || admitted(state.scope,n)!==true)
            return false;
         return requestIO.readRequest(n,65536).sha256===digest;
      },
      spfcHooks:function(scope,n){
         var state=stateFor(scope,n);
         return {
            assertAdmittedInput:function(p,path){
               guard(state);
               need(path===state.plan.spfc.inputFits && p.inputFitsSha256===state.inputs.fits.sha256 &&
                    pinsEqual(inspect(path,state.inputs.fits.byteLength),state.inputs.fits),
                    "DECAM_NATIVE_HOOK_INPUT_FITS");
               guard(state);
            },
            assertFreshOutput:function(p,path){
               expectOutput(state,"calibratedImage",path);
               need(!io.exists(path),"DECAM_NATIVE_HOOK_OUTPUT_COLLISION");
            },
            holdSavedOutput:function(p,path){
               expectOutput(state,"calibratedImage",path);
               // The parent acquires file custody when verifyFullProduct receives this pin.
               return Object.assign(inspect(path,80*1024*1024),{close:function(){}});
            },
            mark:function(name){return mark(state,name);},
            publishSpfcObservation:function(p,observed,row){
               guard(state);
               need(observed.sha256===row.formatReadback.xisfSha256 &&
                    row.formatReadback.arm===state.scope.arm,"DECAM_NATIVE_HOOK_SPFC_OBSERVATION");
               return row;
            }
         };
      },
      holdCalibration:function(scope,n,spfc){
         var state=stateFor(scope,n);
         need(state.ready===null,"DECAM_NATIVE_HOOK_REPLAY");
         state.ready=seals.sealDecamCalibration(state.scope,state.inputs.binding,spfc,state.files);
         return state.ready;
      },
      mgcHooks:function(scope,n,ready){
         var state=stateFor(scope,n);
         need(state.ready===ready && state.mgc===null,"DECAM_NATIVE_HOOK_MGC_ORDER");
         return {
            assertAdmittedInput:function(p,path){
               guard(state);
               need(path===state.files.path("calibratedImage") &&
                    pinsEqual(inspect(path,ready.outputPin.byteLength),ready.outputPin),"DECAM_NATIVE_HOOK_INPUT_XISF");
               guard(state);
            },
            assertConsoleExclusive:function(){
               guard(state);
               need(environment.assertConsoleExclusive(state.scope,state.sequence)===true,
                    "DECAM_NATIVE_HOOK_CONSOLE_SCOPE");
            },
            assertFreshOutput:function(p,path){
               expectOutput(state,"model",path);
               need(!io.exists(path),"DECAM_NATIVE_HOOK_OUTPUT_COLLISION");
            },
            mark:function(name){return mark(state,name);},
            retainConsole:function(p,raw){
               guard(state);
               return state.files.writeConsole(raw);
            },
            holdSavedModel:function(p,path){
               expectOutput(state,"model",path);
               return Object.assign(inspect(path,80*1024*1024),{close:function(){}});
            },
            retainModelEvidence:function(p,observed,readback){
               guard(state);
               var model=state.files.pinOutput("model",observed.sha256);
               need(pinsEqual(model,observed),"DECAM_NATIVE_HOOK_MODEL_DRIFT");
               return Object.assign({pin:model},readback);
            },
            publishMgcEvidence:function(p,observation){
               guard(state);
               state.mgc=observation;
               return observation;
            }
         };
      },
      freezeEvidence:function(scope,n,ready,mgc){
         var state=stateFor(scope,n);
         need(state.ready===ready && state.mgc===mgc && !state.frozen,"DECAM_NATIVE_HOOK_EVIDENCE_ORDER");
         state.frozen=true;
         return seals.sealDecamMgcEvidence(state.scope,ready,mgc,state.files,
                                            {startUtc:state.startUtc,endUtc:state.endUtc});
      }
   };
}

if (typeof module!=="undefined") module.exports={createDifferentialNativeOperations};

"use strict";

function createDifferentialRuntime(plan, authority, directory, requestWaitMs, io) {
   var r4="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/";
   var current="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/CURRENT.json";
   var arms=["original","gradientOnly","gradientAndSources"];
   var digest=/^[0-9a-f]{64}$/;
   var uuid=/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
   var base=Object.freeze(Object.assign({},plan.scope));
   var fence=Object.freeze(Object.assign({},authority));
   var consoleClaims=new Set();
   function need(value,error) {
      if (!value) throw Error(error);
   }
   function pid(value) {
      return Number.isSafeInteger(value) && value>0;
   }
   need(base.operation==="BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001" &&
        typeof base.reservation==="string" && uuid.test(base.reservation) && pid(base.session) &&
        base.reservation===fence.reservation && base.operation===fence.operation &&
        base.session===fence.session && pid(fence.guardianPid) && pid(fence.parentPid) && pid(fence.callerPid) &&
        new Set([fence.guardianPid,fence.parentPid,fence.callerPid]).size===3 &&
        typeof fence.parentFiletime==="string" && /^[1-9][0-9]{0,19}$/.test(fence.parentFiletime) &&
        typeof fence.activeSha256==="string" && digest.test(fence.activeSha256) &&
        typeof fence.originalSha256==="string" && digest.test(fence.originalSha256) &&
        typeof fence.currentSha256==="string" && digest.test(fence.currentSha256) &&
        typeof plan.descriptorSha256==="string" && digest.test(plan.descriptorSha256) &&
        fence.descriptorSha256===plan.descriptorSha256 &&
        typeof directory==="string" && /^O:\/(?:[^/\\:*?"<>|]+\/)+$/.test(directory) &&
        directory.split("/").slice(-2,-1)[0]===base.reservation &&
        !directory.split("/").some(function(a){return a==="." || a==="..";}) &&
        Number.isSafeInteger(requestWaitMs) && requestWaitMs>0 && requestWaitMs<=30000,
        "DECAM_ENTRY_RUNTIME_SCOPE");
   function readBound(path,max) {
      var size=io.size(path);
      need(Number.isSafeInteger(size) && size>0 && size<=max,"DECAM_ENTRY_RUNTIME_FILE_SIZE");
      var data=io.read(path);
      need(data && data.length===size && io.size(path)===size,"DECAM_ENTRY_RUNTIME_FILE_CHANGED");
      return {text:data.toString(),sha256:io.hashBytes(data)};
   }
   function validateRecords() {
      var prefix=r4+base.reservation;
      need(!io.exists(prefix+"-released.json"),"DECAM_ENTRY_RUNTIME_RELEASED");
      need(readBound(current,65536).sha256===fence.currentSha256,"DECAM_ENTRY_RUNTIME_CURRENT_PIN");
      var active=readBound(r4+"active.json",8192);
      var acquired=readBound(prefix+"-acquired.json",8192);
      var original=readBound(prefix+"-original.json",8192);
      need(active.sha256===fence.activeSha256 && acquired.sha256===active.sha256 &&
           original.sha256===fence.originalSha256,"DECAM_ENTRY_RUNTIME_RECORD_PIN");
      var a=JSON.parse(active.text), o=JSON.parse(original.text);
      // R4 persists FILETIME as a JSON integer that can exceed JavaScript safe precision.
      var filetimes=original.text.match(/"creationFiletime"\s*:\s*[1-9][0-9]{0,19}(?=\s*[,}])/g);
      var exactFiletime=filetimes && filetimes.length===1 ? filetimes[0].split(":")[1].trim():null;
      need(a.protocol==="DSG_PI_SERIAL_V1" && a.milestone==="BKL-046" &&
           a.reservation===base.reservation && a.operation===base.operation &&
           a.coordinatorPid===fence.guardianPid && o.pid===fence.parentPid &&
           exactFiletime===fence.parentFiletime && o.callerPid===fence.callerPid,
           "DECAM_ENTRY_RUNTIME_RECORD_SCOPE");
      need(readBound(r4+"active.json",8192).sha256===active.sha256 &&
           readBound(current,65536).sha256===fence.currentSha256 &&
           !io.exists(prefix+"-released.json"),"DECAM_ENTRY_RUNTIME_RECORD_DRIFT");
      return true;
   }
   function isStage(slot,n) {
      var arm=arms[n-1];
      return slot && arm!==undefined && slot.field==="Orion" && slot.arm===arm &&
         slot.invocation===plan.stages[arm].invocation &&
         Object.keys(base).every(function(key){return slot[key]===base[key];});
   }
   function assertAdmitted(slot,n) {
      return isStage(slot,n) && validateRecords();
   }
   function readRequest(n,limit) {
      need(Number.isSafeInteger(n) && n>=1 && n<=arms.length && limit===65536,"DECAM_ENTRY_RUNTIME_REQUEST_SCOPE");
      var filename=directory+"stage-"+n+"-request.json";
      var deadline=io.now()+requestWaitMs;
      // The parent publishes its request after launching the original process.
      while (true) {
         validateRecords();
         var remaining=deadline-io.now();
         if(remaining<=0) throw Error("DECAM_ENTRY_RUNTIME_REQUEST_DEADLINE");
         if (io.exists(filename)) return readBound(filename,limit);
         io.sleep(Math.min(25,remaining));
      }
   }
   return {assertAdmitted:assertAdmitted,
           assertConsoleExclusive:function(slot,n){
              if (!assertAdmitted(slot,n) || consoleClaims.has(n)) return false;
              consoleClaims.add(n);
              return true;
           },
           requestIO:{readRequest:readRequest,hashAscii:function(text){return io.hashBytes(io.utf8(text));}}};
}

"use strict";

// Only the approved native entry can supply the live coordinator assertion.
function prepareGaiaForDecam(plan, NativeGaia, assertLiveStart) {
   if (!plan || !/^[a-f0-9]{64}$/.test(plan.descriptorSha256) ||
       !Number.isSafeInteger(plan.slot) || plan.slot<2 || plan.slot>256 ||
       typeof assertLiveStart!=="function")
      throw Error("DECAM_GAIA_SETUP_SCOPE");
   var paths=plan.gaiaPaths.slice(), slot=plan.slot, descriptor=plan.descriptorSha256;
   var verify=createDecamGaiaGuard(paths,NativeGaia);
   var attempted=false;
   return function configureGaia() {
      if (attempted) throw Error("DECAM_GAIA_SETUP_REPLAY");
      attempted=true;
      function live() {
         if (assertLiveStart(Object.freeze({slot:slot,descriptorSha256:descriptor}))!==true)
            throw Error("DECAM_GAIA_SETUP_AUTHORITY");
      }
      live();
      var server=new NativeGaia;
      server.command="configure";
      server.dataRelease=NativeGaia.DataRelease_3_SP;
      server.verbosity=0;
      server.databaseFilePaths=paths.map(function(path){return [path];});
      if (server.executeGlobal()!==true) throw Error("DECAM_GAIA_SETUP_FAILED");
      live();
      verify();
      live();
      return Object.freeze({slot:slot,descriptorSha256:descriptor,gaiaReadbackVerified:true});
   };
}

"use strict";

function configureDecamWorkingXspd(plan, io, NativeFilterManager, assertIsolated, authorizeBaseline, approveExports) {
   var fragmentsDigest=/^[0-9a-f]{64}$/;
   var exactUuid=/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
   function need(value,error){if(!value)throw Error(error);}
   need(plan.slot===221 && typeof plan.reservation==="string" && exactUuid.test(plan.reservation) &&
        /^O:\/(?:[^/\\:*?"<>|]+\/)+$/.test(plan.directory) &&
        plan.directory.split("/").slice(-2,-1)[0]===plan.reservation && 
        !plan.directory.split("/").some(function(x){return x==="." || x==="..";}) &&
        typeof plan.fragmentSha256==="string" && fragmentsDigest.test(plan.fragmentSha256) &&
        plan.fragment===plan.directory+"decam-fragment.xspd","DECAM_WORKING_XSPD_SCOPE");
   function guard() {
      need(assertIsolated(plan.slot,plan.reservation)===true,"DECAM_WORKING_XSPD_ISOLATION");
   }
   function hashFile(path) {
      guard();
      var size=io.size(path);
      need(Number.isSafeInteger(size) && size>0 && size<=1024*1024,"DECAM_WORKING_XSPD_SIZE");
      var data=io.read(path);
      need(data && data.length===size && io.size(path)===size,"DECAM_WORKING_XSPD_BYTES");
      var digest=io.hashBytes(data);
      need(typeof digest==="string" && fragmentsDigest.test(digest),"DECAM_WORKING_XSPD_DIGEST");
      guard();
      return Object.freeze({path:path,byteLength:size,sha256:digest});
   }
   function task(action,path) {
      guard();
      var process=new NativeFilterManager();
      process.task=action;
      process.path=path;
      process.noGUIMessages=true;
      need(process.task===action && process.path===path && process.noGUIMessages===true &&
           process.executeGlobal()===true,"DECAM_WORKING_XSPD_TASK");
      guard();
   }
   need(NativeFilterManager && Number.isSafeInteger(NativeFilterManager.Task_ExportXML) &&
        Number.isSafeInteger(NativeFilterManager.Task_MergeXML) &&
        NativeFilterManager.Task_ExportXML!==NativeFilterManager.Task_MergeXML,"DECAM_WORKING_XSPD_API");
   var before=plan.directory+"filters-before.xspd", after=plan.directory+"filters-after.xspd";
   need(!io.exists(before) && !io.exists(after),"DECAM_WORKING_XSPD_COLLISION");
   var fragment=hashFile(plan.fragment);
   need(fragment.sha256===plan.fragmentSha256,"DECAM_WORKING_XSPD_FRAGMENT_PIN");
   task(NativeFilterManager.Task_ExportXML,before);
   var baseline=hashFile(before);
   need(authorizeBaseline(baseline,fragment)===true,"DECAM_WORKING_XSPD_BASELINE");
   need(hashFile(plan.fragment).sha256===fragment.sha256,"DECAM_WORKING_XSPD_FRAGMENT_PIN");
   task(NativeFilterManager.Task_MergeXML,plan.fragment);
   need(!io.exists(after),"DECAM_WORKING_XSPD_COLLISION");
   task(NativeFilterManager.Task_ExportXML,after);
   var readback=hashFile(after);
   need(hashFile(before).sha256===baseline.sha256 && hashFile(plan.fragment).sha256===fragment.sha256,
        "DECAM_WORKING_XSPD_REFERENCE_CHANGED");
   var result=approveExports(baseline,readback,fragment);
   need(result && result.baselineCatalogSha256===baseline.sha256 &&
        result.readbackCatalogSha256===readback.sha256 && result.spectralFragmentSha256===fragment.sha256,
        "DECAM_WORKING_XSPD_READBACK");
   guard();
   return Object.freeze(result);
}
if (typeof module!=="undefined") module.exports={configureDecamWorkingXspd};

"use strict";

function createDecamProfileClient(plan, specification, wire, validate, hashAscii) {
   var base=Object.freeze(Object.assign({},plan.scope,{nonce:plan.nonce,slot:221,
                                                       descriptorSha256:plan.descriptorSha256}));
   var phase=0, baselineSha256=null, exports=null;
   function canonical(value) {
      if (Array.isArray(value)) return "["+value.map(canonical).join(",")+"]";
      if (value && typeof value==="object")
         return "{"+Object.keys(value).sort().map(function(key){
            return JSON.stringify(key)+":"+canonical(value[key]);
         }).join(",")+"}";
      return JSON.stringify(value);
   }
   function ref(value) {
      if (!value || !Number.isSafeInteger(value.byteLength) || value.byteLength<=0 ||
          value.byteLength>1024*1024 || typeof value.sha256!=="string" || !/^[0-9a-f]{64}$/.test(value.sha256))
         throw Error("DECAM_PROFILE_CLIENT_FILE_PIN");
      return {byteLength:value.byteLength,sha256:value.sha256};
   }
   function exchange(expectedPhase,schema,details) {
      if (phase!==expectedPhase || validate()!==true)
         throw Error("DECAM_PROFILE_CLIENT_ORDER");
      phase=-1;
      var frame=canonical(Object.assign({},base,details,{schema:schema}));
      wire.send(frame);
      var raw=wire.receiveAcceptance();
      var reply=JSON.parse(raw);
      if (Object.keys(reply).sort().join(",")!=="proof,requestSha256" ||
          reply.requestSha256!==hashAscii(frame) || raw!==canonical(reply) || validate()!==true)
         throw Error("DECAM_PROFILE_CLIENT_ACK");
      phase=expectedPhase+1;
      return reply.proof;
   }
   return {
      authorizeBaseline:function(before,fragment) {
         var confirmed=exchange(0,"BKL046_DECAM_PROFILE_BEFORE_V1",{
            before:ref(before),fragment:ref(fragment),configuredGaiaSha256:specification.configuredGaiaSha256
         })===true;
         if(confirmed)baselineSha256=before.sha256;
         return confirmed;
      },
      approveExports:function(before,after,fragment){
         if(before.sha256!==baselineSha256 ||
            fragment.sha256!==specification.settings.spectralBinding.spectralFragmentSha256)
            throw Error("DECAM_PROFILE_CLIENT_EXPORT_REFERENCE");
         exports=exchange(1,"BKL046_DECAM_PROFILE_AFTER_V1",{after:ref(after),baselineCatalogSha256:baselineSha256});
         return exports;
      },
      confirmProfile:function(proof){
         if (!exports || proof.settingsSha256!==specification.settingsSha256 ||
             proof.configuredGaiaSha256!==specification.configuredGaiaSha256 ||
             proof.baselineCatalogSha256!==baselineSha256 ||
             proof.readbackCatalogSha256!==exports.readbackCatalogSha256)
            throw Error("DECAM_PROFILE_CLIENT_CONFIRMATION_REFERENCE");
         return exchange(2,"BKL046_DECAM_PROFILE_CONFIRM_V1",{
            settingsSha256:proof.settingsSha256,configuredGaiaSha256:proof.configuredGaiaSha256,
            baselineCatalogSha256:proof.baselineCatalogSha256,readbackCatalogSha256:proof.readbackCatalogSha256
         })===true;
      }
   };
}

"use strict";

function decamProfileCanonical(value) {
   if (Array.isArray(value)) return "["+value.map(decamProfileCanonical).join(",")+"]";
   if (value && typeof value==="object")
      return "{"+Object.keys(value).sort().map(function(key){
         return JSON.stringify(key)+":"+decamProfileCanonical(value[key]);
      }).join(",")+"}";
   return JSON.stringify(value);
}

function prepareDifferentialProfile(plan, inputs, specification, directory, wire, fileIO, live, hashAscii) {
   var approved=specification.settings;
   var authority=Object.freeze({slot:221,reservation:plan.scope.reservation,descriptorSha256:plan.descriptorSha256});
   function need(value, reason) { if (!value) throw Error(reason); }
   function guard() { need(live()===true,"DECAM_DIFFERENTIAL_PROFILE_AUTHORITY"); }
   need(specification.slot===authority.slot && specification.reservation===authority.reservation &&
        specification.descriptorSha256===authority.descriptorSha256 && approved.gaiaDr3Sp.length===4 &&
        plan.gaiaPaths.length===4 && plan.gaiaPaths.every(function(p,i){
           return p.split("/").slice(-1)[0]===approved.gaiaDr3Sp[i].name;
        }) && hashAscii(decamProfileCanonical(approved))===specification.settingsSha256 &&
        hashAscii(decamProfileCanonical(approved.gaiaDr3Sp))===specification.configuredGaiaSha256 &&
        approved.consolePayloadRules.length===0 &&
        differentialArms.every(function(arm){
           var binding=inputs[arm].binding;
           return binding.catalogSha256===undefined && binding.filterExports===undefined &&
                  binding.configuredGaiaSha256===specification.configuredGaiaSha256 &&
                  binding.settingsSha256===specification.settingsSha256;
        }),"DECAM_DIFFERENTIAL_PROFILE_SPECIFICATION");
   guard();
   var channel=createDecamProfileClient(plan,specification,wire,live,hashAscii);
   var gaia=prepareGaiaForDecam({slot:authority.slot,descriptorSha256:authority.descriptorSha256,
                                gaiaPaths:plan.gaiaPaths},Gaia,function(scope){
      guard();
      return scope.slot===authority.slot && scope.descriptorSha256===authority.descriptorSha256;
   })();
   need(gaia.gaiaReadbackVerified===true,"DECAM_DIFFERENTIAL_PROFILE_GAIA");
   guard();
   var spectral=configureDecamWorkingXspd({
      slot:authority.slot,reservation:authority.reservation,directory:directory,
      fragment:directory+"decam-fragment.xspd",fragmentSha256:approved.spectralBinding.spectralFragmentSha256
   },fileIO,FilterManager,function(slot,reservation){
      guard();
      return slot===authority.slot && reservation===authority.reservation;
   },channel.authorizeBaseline,channel.approveExports);
   need(Object.keys(approved.spectralBinding).every(function(key){
           return spectral[key]===approved.spectralBinding[key];
        }),"DECAM_DIFFERENTIAL_PROFILE_SPECTRAL");
   need(channel.confirmProfile({
      settingsSha256:specification.settingsSha256,configuredGaiaSha256:specification.configuredGaiaSha256,
      baselineCatalogSha256:spectral.baselineCatalogSha256,readbackCatalogSha256:spectral.readbackCatalogSha256
   })===true,"DECAM_DIFFERENTIAL_PROFILE_CONFIRMATION");
   guard();
   var exports=Object.freeze({baselineCatalogSha256:spectral.baselineCatalogSha256,
                              readbackCatalogSha256:spectral.readbackCatalogSha256});
   var bound={};
   differentialArms.forEach(function(arm){
      var source=inputs[arm];
      bound[arm]=Object.freeze(Object.assign({},source,{
         binding:Object.freeze(Object.assign({},source.binding,{
            catalogSha256:exports.readbackCatalogSha256,filterExports:exports
         }))
      }));
   });
   return Object.freeze(bound);
}

function runDecamDifferentialEntry(frozen) {
   var fileIO=decamPjsrFileIO();
   var runtime=createDifferentialRuntime(frozen.plan,frozen.authority,frozen.directory,frozen.requestWaitMs,
      Object.assign({},fileIO,{now:function(){return Date.now();},sleep:function(ms){System.msleep(ms);}}));
   var first=Object.assign({},frozen.plan.scope,{field:"Orion",arm:"original",
      invocation:frozen.plan.stages.original.invocation});
   function live(){return runtime.assertAdmitted(first,1);}
   if (typeof frozen.endpoint!=="string" ||
       !/^\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}$/.test(frozen.endpoint))
      throw Error("DECAM_DIFFERENTIAL_PIPE_ENDPOINT");
   if (live()!==true) throw Error("DECAM_DIFFERENTIAL_ENTRY_ADMISSION");
   var wire=openDecamPjsrPipe(frozen.endpoint);
   try {
      var inputs=prepareDifferentialProfile(frozen.plan,frozen.inputs,frozen.profile,frozen.directory,
                                            wire,fileIO,live,runtime.requestIO.hashAscii);
      var operations=createDifferentialNativeOperations(frozen.plan,{
         directory:frozen.directory,inputs:inputs,fileIO:fileIO,
         assertAdmitted:runtime.assertAdmitted,assertConsoleExclusive:runtime.assertConsoleExclusive,
         utcNow:function(){return new Date().toISOString();},requestIO:runtime.requestIO,
         receipts:{sealDecamCalibration:sealDecamCalibration,sealDecamMgcEvidence:sealDecamMgcEvidence},
         createStageFiles:createDecamStageFiles
      });
      var bridge=bindDifferentialPipe(frozen.plan,wire,operations.hashAscii,runtime.assertAdmitted,
                                     differentialFrame,differentialPins);
      var wired=Object.assign({},operations,bridge,{
         spfcHooks:function(slot,n) {
            return Object.assign({},operations.spfcHooks(slot,n),{
               verifyFullProduct:function(product,custody) {
                  return bridge.verifySpfc(slot,n,product,custody,custody.byteLength);
               }
            });
         }
      });
      var producer=createDifferentialProducer(frozen.plan,wired);
      var results=[];
      for (var n=0;n<3;++n) {
         results.push(producer.advance());
         if (results[n]!=="MODEL_READ_BACK") break;
      }
      return results;
   } finally {
      wire.close();
   }
}

if (typeof module!=="undefined") module.exports={createDifferentialRuntime,runDecamDifferentialEntry};
