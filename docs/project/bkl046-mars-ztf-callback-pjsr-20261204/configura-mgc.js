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
