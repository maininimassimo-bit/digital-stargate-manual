/* The reviewed caller supplies the pinned stage manifest inside the admitted process. */
function runCoverageBatch(stage, products) {
   function require(condition, message) {
      if (!condition)
         throw new Error(message);
   }

   function setParameter(process, key, value) {
      require(typeof process[key] !== "undefined" && typeof value !== "undefined",
              "Unavailable parameter: " + key);
      process[key] = value;
      require(JSON.stringify(process[key]) === JSON.stringify(value), "Readback differs: " + key);
   }

   function writeFits(window, destination) {
      var writer = new FileFormatInstance(new FileFormat(".fits", false, true));
      require(writer && !writer.isNull && !File.exists(destination), "Cannot create a new FITS");
      try {
         require(writer.create(destination, "non-interactive"), "FITS create failed");
         var options = new ImageDescription;
         options.bitsPerSample = 64;
         options.ieeefpSampleFormat = true;
         require(writer.setOptions(options), "FITS options rejected");
         require(writer.writeImage(window.mainView.image), "FITS write failed");
         require(writer.close(), "FITS close failed");
      } finally {
         if (writer.isOpen)
            writer.close();
      }
      require(File.exists(destination), "FITS output missing");
   }

   var patterns = ["RGGB", "GRBG", "GBRG", "BGGR"];
   var arms = ["distinct", "repeated", "weighted", "matching", "nonmatching"];
   require(stage && stage.schema === "BKL046_CFA_SQUARE_DROP_STAGING_V1", "Unexpected stage schema");
   require(stage.referenceArchiveSha256 === "195cea2c9a9d71601e2f8af49e9a799b4a8a3e5baf0d8609d73df84466aa3e11" &&
           stage.maskArchiveSha256 === "822f4a3fcb57cc2ccff64c6261d8b6e0d424aab3089f58c68c6b7a21e1d50254",
           "Unexpected stage source");
   require(Array.isArray(stage.cases) && stage.cases.length === 20, "Unexpected case count");
   require(typeof products === "string" && products === stage.stageRoot + "/products", "Unbound output directory");
   require(/^[A-Za-z]:\/(?:[A-Za-z0-9._ -]+\/)*[A-Za-z0-9._ -]+$/.test(stage.stageRoot) &&
           stage.stageRoot.split("/").indexOf("..") < 0 && stage.stageRoot.split("/").indexOf(".") < 0,
           "Invalid stage directory");
   var planned = [];
   patterns.forEach(function (pattern) {
      arms.forEach(function (arm) {
         var matching = stage.cases.filter(function (c) { return c.pattern === pattern && c.arm === arm; });
         require(matching.length === 1, "Missing or duplicate series");
         var item = matching[0];
         var out = products + "/" + pattern + "/" + arm;
         require(File.directoryExists(out), "Case output directory absent");
         var destinations = [out + "/rgb.fits", out + "/weights.fits"];
         require(destinations.every(function (path) { return !File.exists(path); }), "Preexisting output");
         require(Array.isArray(item.sidecars) && item.sidecars.length === 16, "Unexpected exposure count");
         var baseArm = arms.indexOf(arm) >= 3 ? "weighted" : arm;
         var inputs = item.sidecars.map(function (relative, index) {
            var frame = ("0" + index).slice(-2);
            var suffix = index === 0 && baseArm !== arm ? "weighted-" + arm : baseArm;
            require(relative === pattern + "/frame-" + frame + "-" + suffix + ".xdrz",
                    "Unexpected sidecar or order");
            require(Object.prototype.hasOwnProperty.call(stage.sha256, relative) &&
                    File.exists(stage.stageRoot + "/" + relative), "Missing staged sidecar");
            return [true, stage.stageRoot + "/" + relative, ""];
         });
         planned.push({pattern: pattern, arm: arm, inputs: inputs, destinations: destinations});
      });
   });

   var completed = [];
   planned.forEach(function (item) {
      var p = new DrizzleIntegration;
      var settings = {
         inputData: item.inputs, onError: DrizzleIntegration.Abort, enableCFA: true,
         cfaPattern: DrizzleIntegration.Auto, scale: 2, dropShrink: 0.50,
         kernelFunction: DrizzleIntegration.Kernel_Square, kernelGridSize: 16, useLUT: false,
         enableRejection: item.arm === "matching" || item.arm === "nonmatching",
         enableImageWeighting: item.arm === "weighted" || item.arm === "matching" || item.arm === "nonmatching",
         originX: 0, originY: 0, useROI: false, noGUIMessages: true, enableLocalDistortion: false,
         enableSurfaceSplines: false, enableLocalNormalization: false, enableAdaptiveNormalization: false,
         truncateOnOutOfRange: false, closePreviousImages: false, showImages: false
      };
      Object.keys(settings).forEach(function (key) { setParameter(p, key, settings[key]); });
      require(typeof p.toSource === "function", "Process parameter export unavailable");
      var source = p.toSource("JavaScript", "control", 0);
      require(typeof source === "string" && source.length > 0, "Empty parameter transcript");
      console.writeln("DSG_CFA_COVERAGE_SETTINGS " + JSON.stringify({
         pattern: item.pattern, arm: item.arm, settings: settings, source: source
      }));
      var before = ImageWindow.windows.map(function (w) { return w.mainView.id; });
      var owned = [];
      try {
         require(p.executeGlobal() === true, "DrizzleIntegration failed");
         var ids = [p.integrationImageId, p.weightImageId];
         require(ids[0] && ids[1] && ids[0] !== ids[1] && ids.every(function (id) {
            return typeof id === "string" && before.indexOf(id) < 0;
         }), "Invalid or preexisting result view");
         ids.forEach(function (id) {
            var window = ImageWindow.windowById(id);
            require(window && !window.isNull && window.mainView.id === id, "Owned result view unavailable");
            owned.push(window);
         });
         owned.forEach(function (window, index) {
            var image = window.mainView.image;
            require(image && image.width === 32 && image.height === 32 && image.numberOfChannels === 3,
                    "Unexpected FITS geometry");
            writeFits(window, item.destinations[index]);
         });
      } finally {
         owned.forEach(function (window) { window.forceClose(); });
      }
      require(ImageWindow.windows.every(function (w) { return ids.indexOf(w.mainView.id) < 0; }),
              "Owned view stayed open");
      var event = {pattern: item.pattern, arm: item.arm, paths: item.destinations,
                   weightMeaning: "UNCLASSIFIED_NATIVE_WEIGHT_WINDOW"};
      console.writeln("DSG_CFA_COVERAGE_EXPORT " + JSON.stringify(event));
      completed.push(event);
   });
   return completed;
}
