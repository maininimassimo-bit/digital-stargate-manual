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

