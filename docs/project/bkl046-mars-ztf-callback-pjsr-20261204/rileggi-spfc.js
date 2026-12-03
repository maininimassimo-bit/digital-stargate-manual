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
