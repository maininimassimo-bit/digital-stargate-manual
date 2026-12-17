/* PJSR capture library for the frozen BackgroundNeutralization cases. */
"use strict";

const MATRIX_PIN = "eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144";
const SCHEMA = "BKL046-BN-captured-pixels-v1";
const MODE_TARGET_BACKGROUND = 0;

function need(condition, message) {
   if (!condition)
      throw new Error(message);
}

function collect(matrix, runtime, matrixSha256) {
   need(matrixSha256 === MATRIX_PIN, "Matrix pin differs");
   need(matrix.schema === "BKL046-BN-threshold-retest-v1" &&
        matrix.mode === "TargetBackground" && matrix.useSeparateReferenceView === true &&
        matrix.useROI === false && matrix.targetBackground === 0.05 &&
        matrix.inputGeometryYX[0] === 8 && matrix.inputGeometryYX[1] === 8,
        "Matrix scope differs");
   need(matrix.targetBuildToVerifyAtRuntime === 1719 && runtime.build() === 1719,
        "Unexpected PixInsight versionBuild");
   const ids = new Set();
   need(matrix.cases.length === 24, "Matrix count differs");
   for (const spec of matrix.cases) {
      need(/^(32|64)-(gray|rgb)-(wide|upper_above|upper_equal|upper_below|lower_below|lower_equal)$/.test(spec.id) &&
           !ids.has(spec.id), "Unexpected or duplicate case ID");
      const [bits, format] = spec.id.split("-");
      need(spec.targetBits === Number(bits) && spec.referenceBits === Number(bits) &&
           spec.referenceConstant.length === (format === "gray" ? 1 : 3) &&
           spec.targetConstantRgb.length === 3 && spec.targetConstantRgb.every(x => x === 0.625) &&
           spec.limits.length === 2 && spec.limits[0] < spec.limits[1] &&
           [...spec.referenceConstant, ...spec.limits].every(x => Number.isFinite(x) && Math.fround(x) === x),
           "Invalid case inputs");
      ids.add(spec.id);
   }

   const capture = {schema:SCHEMA, kind:runtime.kind, matrixSha256, reportedBuild:runtime.build(), rows:[]};
   for (const spec of matrix.cases) {
      let target, reference;
      try {
         target = runtime.create(spec.id,"target",spec.targetBits,spec.targetConstantRgb);
         reference = runtime.create(spec.id,"reference",spec.referenceBits,spec.referenceConstant);
         const targetBefore = runtime.read(target,spec.targetBits,3);
         const referenceBefore = runtime.read(reference,spec.referenceBits,spec.referenceConstant.length);
         const p = runtime.configure(reference,spec.limits,matrix.targetBackground);
         const paramsAfterSet = runtime.parameters(p,reference);
         const row = {id:spec.id,targetBits:spec.targetBits,referenceBits:spec.referenceBits,
                      targetBefore,referenceBefore,paramsAfterSet};
         need(paramsAfterSet.mode === matrix.mode && paramsAfterSet.useROI === false &&
              paramsAfterSet.separateReferenceView === true &&
              paramsAfterSet.limits[0] === spec.limits[0] && paramsAfterSet.limits[1] === spec.limits[1] &&
              [0.05,Math.fround(0.05)].includes(paramsAfterSet.targetBackground),
              "Process parameter readback changed");
         const beforeEquals = (planes, values) => planes.length === values.length &&
            planes.every((channel,i) => channel.length === 64 && channel.every(x => x === values[i]));
         need(beforeEquals(targetBefore,spec.targetConstantRgb) &&
              beforeEquals(referenceBefore,spec.referenceConstant), "Fixture input readback changed");

         try {
            row.processReturned = runtime.execute(p,target) === true;
            if (!row.processReturned)
               row.errorClass = "PROCESS_RETURNED_FALSE";
         } catch (_error) {
            row.processReturned = false;
            row.errorClass = "PROCESS_EXCEPTION";
         }
         if (row.processReturned) {
            row.targetAfter = runtime.read(target,spec.targetBits,3);
            row.reopenedTarget = runtime.saveReopen(target,spec.id,spec.targetBits,3);
         }
         runtime.record(spec.id,row);
         capture.rows.push(row);
      } finally {
         try {
            if (reference !== undefined)
               runtime.close(reference);
         } finally {
            if (target !== undefined)
               runtime.close(target);
         }
      }
   }
   return capture;
}

function pjsrRuntime(output) {
   need(typeof output === "string" && output.length > 3 && File.directoryExists(output),
        "The reviewed parent must create the output directory first");
   const leaf = name => output + "/" + name;
   const safeId = id => "DSG_BN_" + id.replace(/-/g,"_");
   function read(win,bits,channels) {
      need(!!win && !win.isNull && win.bitsPerSample === bits && win.isFloatSample,
           "Sample format differs");
      const img = win.mainView.image;
      need(img.width === 8 && img.height === 8 && img.numberOfChannels === channels, "Image geometry differs");
      const planes = [];
      for (let c = 0; c < channels; ++c) {
         const values = [];
         for (let y = 0; y < 8; ++y)
            for (let x = 0; x < 8; ++x)
               values.push(img.sample(x,y,c));
         planes.push(values);
      }
      return planes;
   }
   return {
      kind:"observed-candidate",
      build:() => CoreApplication.versionBuild,
      create(id,role,bits,values) {
         const identifier = safeId(id) + "_" + role;
         const win = new ImageWindow(8,8,values.length,bits,true,values.length === 3,identifier);
         try {
            need(!win.isNull && win.mainView.id === identifier,"Cannot reserve the fixture view ID");
            const v = win.mainView;
            v.beginProcess();
            try {
               for (let c = 0; c < values.length; ++c)
                  for (let y = 0; y < 8; ++y)
                     for (let x = 0; x < 8; ++x)
                        v.image.setSample(values[c],x,y,c);
            } finally {
               v.endProcess();
            }
            return win;
         } catch (e) {
            if (!win.isNull)
               win.forceClose();
            throw e;
         }
      },
      read,
      configure(reference,limits,targetBackground) {
         const p = new BackgroundNeutralization;
         p.backgroundReferenceViewId = reference.mainView.id;
         p.backgroundLow = limits[0];
         p.backgroundHigh = limits[1];
         p.mode = MODE_TARGET_BACKGROUND;
         p.useROI = false;
         p.targetBackground = targetBackground;
         return p;
      },
      parameters(p,reference) {
         return {mode:p.mode === MODE_TARGET_BACKGROUND ? "TargetBackground" : "OTHER",
                 limits:[p.backgroundLow,p.backgroundHigh],useROI:p.useROI,
                 separateReferenceView:p.backgroundReferenceViewId === reference.mainView.id,
                 targetBackground:p.targetBackground};
      },
      execute(p,target) {
         return p.executeOn(target.mainView,false);
      },
      saveReopen(target,id,bits,channels) {
         const path = leaf(id+".xisf");
         need(!File.exists(path),"XISF already exists");
         need(target.saveAs(path,false,false,true,false),"Unable to save XISF");
         const reopened = ImageWindow.open(path);
         try {
            need(reopened.length === 1,"Unexpected number of XISF images");
            return read(reopened[0],bits,channels);
         } finally {
            for (const win of reopened)
               win.forceClose();
         }
      },
      close:win => win.forceClose(),
      record(id,row) {
         const path = leaf(id+".json");
         need(!File.exists(path),"Case record already exists");
         File.writeTextFile(path,JSON.stringify(row)+"\n");
      }
   };
}

const DsgBnCapture = {collect,pjsrRuntime};
if (typeof module !== "undefined" && module.exports)
   module.exports = DsgBnCapture;
