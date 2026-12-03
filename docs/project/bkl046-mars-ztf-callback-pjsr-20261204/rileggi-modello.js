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
