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